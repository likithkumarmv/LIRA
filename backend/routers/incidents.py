from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel
from config.supabase_client import supabase
from agents.analyst import analyze_incident

router = APIRouter()

class CreateIncidentRequest(BaseModel):
    type: str
    title: str
    description: str = None
    severity_score: int
    lat: float
    lng: float
    status: str = "active"
    source: str = "manual"

class UpdateStatusRequest(BaseModel):
    status: str

# GET /incidents
@router.get("/")
@router.get("/api/incidents")
async def get_incidents():
    try:
        # Fetch active incidents ordered by severity desc
        res = supabase.table("incidents") \
            .select("*") \
            .eq("status", "active") \
            .order("severity_score", desc=True) \
            .execute()
        return res.data if res.data else []
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# GET /incidents/{id}
@router.get("/{id}")
@router.get("/api/incidents/{id}")
async def get_incident(id: str):
    try:
        # Fetch incident details
        inc_res = supabase.table("incidents").select("*").eq("id", id).execute()
        if not inc_res.data:
            raise HTTPException(status_code=404, detail="Incident not found")
            
        # Fetch associated logs
        logs_res = supabase.table("agent_logs") \
            .select("*") \
            .eq("incident_id", id) \
            .order("timestamp", desc=True) \
            .execute()
            
        incident = inc_res.data[0]
        incident["agent_logs"] = logs_res.data if logs_res.data else []
        return incident
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# POST /incidents
@router.post("/")
@router.post("/api/incidents")
async def create_incident(req: CreateIncidentRequest, background_tasks: BackgroundTasks):
    try:
        data = req.dict()
        # Add PostGIS geography WKT
        data["location"] = f"POINT({req.lng} {req.lat})"
        
        res = supabase.table("incidents").insert(data).execute()
        if not res.data:
            raise HTTPException(status_code=500, detail="Failed to create incident")
            
        new_incident = res.data[0]
        new_incident_id = new_incident["id"]
        
        # Trigger Analyst Agent in background task
        background_tasks.add_task(analyze_incident, new_incident_id)
        
        return new_incident
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# PATCH /incidents/{id}/status
@router.patch("/{id}/status")
@router.patch("/api/incidents/{id}/status")
async def update_status(id: str, req: UpdateStatusRequest):
    if req.status not in ["active", "resolved", "monitoring"]:
        raise HTTPException(status_code=400, detail="Invalid status value")
    try:
        res = supabase.table("incidents") \
            .update({"status": req.status}) \
            .eq("id", id) \
            .execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="Incident not found")
        return res.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# GET /incidents/stats/summary
@router.get("/stats/summary")
@router.get("/api/incidents/stats/summary")
async def get_stats_summary():
    try:
        # Fetch all incidents to compile statistics
        res = supabase.table("incidents").select("*").execute()
        incidents = res.data if res.data else []
        
        total_active = sum(1 for i in incidents if i.get("status") == "active")
        
        avg_severity = 0.0
        if incidents:
            avg_severity = sum(int(i.get("severity_score", 0)) for i in incidents) / len(incidents)
            
        counts_by_type = {}
        for i in incidents:
            t = i.get("type", "other")
            counts_by_type[t] = counts_by_type.get(t, 0) + 1
            
        return {
            "total_active": total_active,
            "avg_severity": round(avg_severity, 2),
            "counts_by_type": counts_by_type
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
