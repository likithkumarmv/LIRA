import httpx
import asyncio
from fastapi import APIRouter, HTTPException

router = APIRouter()

# n8n PRODUCTION Webhook URL
N8N_PRODUCTION_URL = "https://likithmv2.app.n8n.cloud/webhook/disaster-call"

async def dispatch_multilingual_call(phone_number: str, message: str, language_code: str):
    """
    Triggers the n8n automation pipeline to:
    1. Ingest threat data
    2. Translate alert & generate safety steps using Gemini 1.5 Flash
    3. Trigger a Twilio outbound Voice call in the target native language
    """
    payload = {
        "phone_number": phone_number,
        "message": message,
        "language": language_code
    }
    
    async with httpx.AsyncClient() as client:
        try:
            print(f"[VOX AGENT] Dispatching localized call vector to n8n Core for {phone_number}...")
            response = await client.post(N8N_PRODUCTION_URL, json=payload, timeout=8.0)
            
            if response.status_code == 200:
                print(f"[VOX AGENT] Success: Call task successfully offloaded to n8n engine.")
                return {"status": "success", "network": "n8n_twilio_bridge"}
            else:
                print(f"[VOX AGENT] Unexpected upstream status: {response.status_code}")
                raise HTTPException(status_code=500, detail="Upstream automation returned an error status.")
                
        except httpx.TimeoutException:
            print("[VOX AGENT] Error: Connection to n8n core timed out.")
            raise HTTPException(status_code=504, detail="Voice gateway timeout.")
        except Exception as e:
            print(f"[VOX AGENT CRITICAL ERROR] Pipeline execution failed: {e}")
            raise HTTPException(status_code=500, detail=str(e))

@router.post("/vox/dispatch")
async def trigger_emergency_call(phone_number: str, message: str, language: str = "hi-IN"):
    return await dispatch_multilingual_call(phone_number, message, language)
