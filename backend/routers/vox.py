from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from config.supabase_client import supabase
from agents.vox import dispatch_multilingual_call

router = APIRouter()

# 1. OUTBOUND CALL INITIATOR SCHEMA
class AuthorizeRequest(BaseModel):
    incident_id: str
    phone_number: str

# POST /vox/authorize -> maps to new n8n voice calling pipeline
@router.post("/vox/authorize")
@router.post("/api/vox/authorize")  # Fallback for alternative routing architectures
async def authorize(req: AuthorizeRequest):
    # Fetch incident details from Supabase to construct the message
    try:
        res = supabase.table("incidents").select("*").eq("id", req.incident_id).execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="Incident not found")
        incident = res.data[0]
        title = incident.get("title", "Critical Incident")
        desc = incident.get("description", "Emergency situation.")
        message = f"LIRA Alert: {title}. {desc}"
    except Exception as e:
        print(f"[Vox Router Error] Failed to fetch incident details: {e}")
        message = "LIRA Alert: Critical emergency detected. Please take immediate shelter."

    # Dispatch via the new n8n multilingual call pipeline
    result = await dispatch_multilingual_call(
        phone_number=req.phone_number,
        message=message,
        language_code="hi-IN"
    )
    
    # Save log to agent_logs
    try:
        supabase.table("agent_logs").insert({
            "agent_name": "Vox",
            "action_text": f"[Vox] Dispatched outbound emergency call via n8n to {req.phone_number}.",
            "incident_id": req.incident_id,
            "metadata": {
                "phone_number": req.phone_number,
                "message": message,
                "pipeline": "n8n_twilio"
            }
        }).execute()
    except Exception as e:
        print(f"[Vox Router Error] Failed logging to agent_logs: {e}")
        
    return {
        "status": "success",
        "message": "Vox agent dialing via n8n pipeline...",
        "n8n_response": result
    }

# POST /vox/dispatch -> direct endpoint
@router.post("/vox/dispatch")
async def trigger_emergency_call(phone_number: str, message: str, language: str = "hi-IN"):
    return await dispatch_multilingual_call(phone_number, message, language)
