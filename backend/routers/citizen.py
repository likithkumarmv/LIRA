from fastapi import APIRouter, BackgroundTasks, HTTPException
import os
from config.twilio_client import get_twilio_client

# New imports for frontend integration

import os
from config.twilio_client import get_twilio_client
from pydantic import BaseModel
from config.supabase_client import supabase
from agents.analyst import analyze_incident

router = APIRouter()

class CitizenReportRequest(BaseModel):
    text: str
    lat: float
    lng: float
    name: str
    phone: str

# New models for status and feedback
class ReportStatusResponse(BaseModel):
    status: str
    assigned_resources: list[str] | None = None
    last_update: str | None = None
    agent_actions: list[str] | None = None
    estimated_response_time_minutes: int | None = None

class FeedbackRequest(BaseModel):
    was_helpful: bool
    response_rating: int
    comment: str | None = None

# POST /citizen/report
@router.post("/report")
@router.post("/api/citizen/report")
async def report_incident(req: CitizenReportRequest, background_tasks: BackgroundTasks):
    try:
        # Create a matching incident record first to provide a relational link for evaluations
        inc_res = supabase.table("incidents").insert({
            "title": f"Citizen Report: {req.text[:40]}...",
            "type": "other",
            "description": req.text,
            "severity_score": 5,  # Default severity score before analysis
            "lat": req.lat,
            "lng": req.lng,
            "location": f"POINT({req.lng} {req.lat})",
            "status": "active",
            "source": "citizen"
        }).execute()
        
        if not inc_res.data:
            raise HTTPException(status_code=500, detail="Failed to create relational incident record")
            
        incident_id = inc_res.data[0]["id"]
        
        # Save complete citizen report details
        report_res = supabase.table("citizen_reports").insert({
            "text": req.text,
            "lat": req.lat,
            "lng": req.lng,
            "location": f"POINT({req.lng} {req.lat})",
            "reporter_name": req.name,
            "reporter_phone": req.phone,
            "linked_incident_id": incident_id
        }).execute()
        
        if not report_res.data:
            raise HTTPException(status_code=500, detail="Failed to create citizen report")
            
        report_id = report_res.data[0]["id"]
        
        # Dispatch Analyst verification asynchronously
        background_tasks.add_task(analyze_incident, incident_id, req.text, req.lat, req.lng)
        
        return {
            "report_id": report_id,
            "incident_id": incident_id,
            "message": "Report received. Analyst verifying..."
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# GET /citizen/reports
@router.get("/reports")
@router.get("/api/citizen/reports")
async def get_reports():
    try:
        res = supabase.table("citizen_reports") \
            .select("*") \
            .order("created_at", desc=True) \
            .limit(50) \
            .execute()
        return res.data if res.data else []
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# GET report status
@router.get("/report/{report_id}")
async def get_report_status(report_id: str):
    try:
        report = supabase.table("citizen_reports").select("*", "linked_incident_id").eq("id", report_id).single().execute()
        if not report.data:
            raise HTTPException(status_code=404, detail="Report not found")
        incident_id = report.data.get("linked_incident_id")
        incident = supabase.table("incidents").select("status", "assigned_resources", "last_update", "agent_actions", "estimated_response_time").eq("id", incident_id).single().execute()
        resp = ReportStatusResponse(
            status=incident.data.get("status", "UNKNOWN"),
            assigned_resources=incident.data.get("assigned_resources"),
            last_update=incident.data.get("last_update"),
            agent_actions=incident.data.get("agent_actions"),
            estimated_response_time_minutes=incident.data.get("estimated_response_time")
        )
        return resp
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# POST feedback
@router.post("/report/{report_id}/feedback")
async def post_feedback(report_id: str, feedback: FeedbackRequest):
    try:
        # Ensure report exists
        existing = supabase.table("citizen_reports").select("id").eq("id", report_id).single().execute()
        if not existing.data:
            raise HTTPException(status_code=404, detail="Report not found")
        res = supabase.table("citizen_feedback").insert({
            "report_id": report_id,
            "was_helpful": feedback.was_helpful,
            "response_rating": feedback.response_rating,
            "comment": feedback.comment
        }).execute()
        return {"status": "feedback recorded"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# GET SMS status (background task)
@router.get("/status-sms/{phone}")
async def send_status_sms(phone: str, background_tasks: BackgroundTasks):
    try:
        # Find most recent report for this phone
        report = supabase.table("citizen_reports").select("id", "reporter_name", "linked_incident_id").eq("reporter_phone", phone).order("created_at", desc=True).single().execute()
        if not report.data:
            raise HTTPException(status_code=404, detail="No reports for this phone")
        report_id = report.data["id"]
        name = report.data.get("reporter_name", "Citizen")
        # Get incident details
        incident = supabase.table("incidents").select("title", "status").eq("id", report.data["linked_incident_id"]).single().execute()
        title = incident.data.get("title", "")
        status = incident.data.get("status", "")
        # Build message
        message = f"Dear {name},\nYour report #{report_id} regarding '{title}' is currently {status}. Our response team is en route. Stay safe. If you need further assistance, reply HELP."
        # Send via Twilio in background
        client = get_twilio_client()
        background_tasks.add_task(
            client.messages.create,
            body=message,
            from_=os.environ.get("TWILIO_PHONE_NUMBER"),
            to=os.environ.get("RECIPIENT_PHONE_NUMBER")
        )
        return {"status": "sms queued"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
