import math
from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
from config.supabase_client import supabase

router = APIRouter()

# ── Pydantic Models ──────────────────────────────────────────────────────────

class CreateVolunteerRequest(BaseModel):
    name: str
    phone: Optional[str] = None
    skills: List[str] = []
    lat: float
    lng: float
    language: str = "en"
    status: str = "available"

class CreateTaskRequest(BaseModel):
    title: str
    description: Optional[str] = None
    incident_id: Optional[str] = None
    required_skills: List[str] = []
    priority: int = 3
    lat: Optional[float] = None
    lng: Optional[float] = None

# ── Haversine (km) ───────────────────────────────────────────────────────────

def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlng / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

# ── Volunteer Endpoints ──────────────────────────────────────────────────────

@router.get("/volunteers")
async def list_volunteers(status: Optional[str] = Query(None)):
    """List volunteers, optionally filtered by status."""
    try:
        q = supabase.table("volunteers").select("*, tasks(id,title,status)")
        if status:
            q = q.eq("status", status)
        q = q.order("joined_at", desc=True)
        res = q.execute()
        return res.data or []
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/volunteers")
async def register_volunteer(req: CreateVolunteerRequest):
    """Register a new volunteer."""
    try:
        data = req.dict()
        data["location"] = f"POINT({req.lng} {req.lat})"
        res = supabase.table("volunteers").insert(data).execute()
        if not res.data:
            raise HTTPException(status_code=500, detail="Failed to create volunteer")
        return res.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/volunteers/{volunteer_id}/tasks")
async def get_volunteer_task_history(volunteer_id: str):
    """Task history for a specific volunteer."""
    try:
        res = (
            supabase.table("tasks")
            .select("*, incidents(title, type, severity_score)")
            .eq("assigned_volunteer_id", volunteer_id)
            .order("created_at", desc=True)
            .execute()
        )
        return res.data or []
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Task Endpoints ───────────────────────────────────────────────────────────

@router.get("/tasks")
async def list_tasks(status: Optional[str] = Query(None)):
    """List tasks ordered by priority desc. Optionally filter by status."""
    try:
        q = (
            supabase.table("tasks")
            .select("*, incidents(id,title,type,severity_score,lat,lng), volunteers(id,name,phone,skills,status)")
            .order("priority", desc=True)
            .order("created_at", desc=False)
        )
        if status:
            q = q.eq("status", status)
        res = q.execute()
        return res.data or []
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tasks")
async def create_task(req: CreateTaskRequest):
    """Create a new task, optionally linked to an incident."""
    try:
        data = req.dict()
        if req.lat is not None and req.lng is not None:
            data["location"] = f"POINT({req.lng} {req.lat})"
        res = supabase.table("tasks").insert(data).execute()
        if not res.data:
            raise HTTPException(status_code=500, detail="Failed to create task")
        
        # Log task creation
        supabase.table("agent_logs").insert({
            "agent_name": "Commander",
            "action_text": f"[Commander] New task created: '{req.title}' (priority {req.priority}). Required skills: {', '.join(req.required_skills) or 'any'}.",
            "incident_id": req.incident_id,
        }).execute()
        
        return res.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tasks/{task_id}/assign")
async def auto_assign_task(task_id: str):
    """
    Find the nearest available volunteer with a matching required skill
    using the Haversine formula and assign them to the task.
    """
    try:
        # 1. Fetch the task
        task_res = supabase.table("tasks").select("*").eq("id", task_id).execute()
        if not task_res.data:
            raise HTTPException(status_code=404, detail="Task not found")
        task = task_res.data[0]

        if task["status"] != "open":
            raise HTTPException(status_code=400, detail="Task is not open for assignment")

        required_skills: List[str] = task.get("required_skills") or []
        task_lat = task.get("lat")
        task_lng = task.get("lng")

        # 2. Fetch all available volunteers
        vol_res = (
            supabase.table("volunteers")
            .select("*")
            .eq("status", "available")
            .execute()
        )
        candidates = vol_res.data or []

        if not candidates:
            raise HTTPException(status_code=404, detail="No available volunteers found")

        # 3. Filter by skill match (any overlap), then sort by distance
        def skill_match(v: dict) -> bool:
            if not required_skills:
                return True
            vol_skills: List[str] = v.get("skills") or []
            return any(s in vol_skills for s in required_skills)

        matched = [v for v in candidates if skill_match(v)]
        if not matched:
            # Fall back: use any available volunteer if no skill match
            matched = candidates

        # 4. Sort by Haversine distance to task location
        if task_lat is not None and task_lng is not None:
            matched.sort(
                key=lambda v: haversine(task_lat, task_lng, v["lat"], v["lng"])
            )

        best = matched[0]
        dist_km = (
            round(haversine(task_lat, task_lng, best["lat"], best["lng"]), 1)
            if task_lat is not None else None
        )

        # 5. Assign
        supabase.table("tasks").update({
            "assigned_volunteer_id": best["id"],
            "status": "assigned",
        }).eq("id", task_id).execute()

        supabase.table("volunteers").update({
            "status": "assigned",
            "current_task_id": task_id,
        }).eq("id", best["id"]).execute()

        # 6. Log
        dist_text = f"{dist_km} km from task" if dist_km is not None else "unknown distance"
        supabase.table("agent_logs").insert({
            "agent_name": "Commander",
            "action_text": (
                f"[Commander] AUTO-ASSIGN: Volunteer '{best['name']}' "
                f"({', '.join(best.get('skills') or [])}) → Task '{task['title']}'. "
                f"Nearest match at {dist_text}."
            ),
            "incident_id": task.get("incident_id"),
            "metadata": {
                "volunteer_id": best["id"],
                "task_id": task_id,
                "distance_km": dist_km,
                "skill_match": required_skills,
            },
        }).execute()

        return {
            "task_id": task_id,
            "assigned_volunteer": best,
            "distance_km": dist_km,
            "message": f"Assigned {best['name']} to task '{task['title']}' ({dist_text})",
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tasks/{task_id}/complete")
async def complete_task(task_id: str):
    """Mark a task complete and free the volunteer."""
    try:
        task_res = supabase.table("tasks").select("*").eq("id", task_id).execute()
        if not task_res.data:
            raise HTTPException(status_code=404, detail="Task not found")
        task = task_res.data[0]

        from datetime import datetime, timezone
        supabase.table("tasks").update({
            "status": "complete",
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }).eq("id", task_id).execute()

        vol_id = task.get("assigned_volunteer_id")
        if vol_id:
            supabase.table("volunteers").update({
                "status": "available",
                "current_task_id": None,
            }).eq("id", vol_id).execute()

        supabase.table("agent_logs").insert({
            "agent_name": "Commander",
            "action_text": f"[Commander] Task '{task['title']}' marked COMPLETE. Volunteer freed back to available pool.",
            "incident_id": task.get("incident_id"),
        }).execute()

        return {"task_id": task_id, "status": "complete", "message": "Task completed, volunteer freed."}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
