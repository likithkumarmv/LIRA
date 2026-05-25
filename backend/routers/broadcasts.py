from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from config.supabase_client import supabase
from agents.herald import broadcast_safety_instructions

router = APIRouter()

class TriggerBroadcastRequest(BaseModel):
    incident_id: str
    channel: str = "both"  # 'sms', 'whatsapp', or 'both'

# POST /broadcasts/trigger
@router.post("/trigger")
@router.post("/api/broadcasts/trigger")
async def trigger_broadcast(req: TriggerBroadcastRequest):
    try:
        # Fetch the active incident coordinates and category
        inc_res = supabase.table("incidents").select("*").eq("id", req.incident_id).execute()
        if not inc_res.data:
            raise HTTPException(status_code=404, detail="Incident not found in Supabase")
            
        incident = inc_res.data[0]
        incident_type = incident.get("type", "extreme_weather")
        severity = incident.get("severity_score", 5)
        lat = incident.get("lat")
        lng = incident.get("lng")
        
        location_name = f"Coordinates ({lat}, {lng})"
        
        # Await multilingual generation & Twilio dispatch
        translations = await broadcast_safety_instructions(
            req.incident_id,
            incident_type,
            severity,
            location_name,
            channel=req.channel
        )
        return translations
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# GET /broadcasts
@router.get("/")
@router.get("/api/broadcasts")
async def get_broadcasts():
    try:
        res = supabase.table("broadcasts") \
            .select("*") \
            .order("created_at", desc=True) \
            .execute()
        return res.data if res.data else []
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
