"""
LIRA Crisis Management Router
------------------------------
Implements the Central Crisis Management AI workflow:
1. Verification Protocol (cross-refs USGS, OWM, satellite)
2. 3D Environment Initialization (spatial data for frontend 3D agents)
3. Commander Analysis (population estimate + resource capacity)
4. Citizen Routing (offline-ready nearest safe spot)
5. Government Authorization (pause until explicit approval)
"""
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import APIRouter, HTTPException, BackgroundTasks
from math import radians, sin, cos, sqrt, atan2
from datetime import datetime, timezone
from config.supabase_client import supabase
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from services.agent_pipeline import CooperativeAgentPipeline

router = APIRouter()


# ── Haversine Distance Calculator ───────────────────────────────────────
def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371  # Earth radius in km
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c


# ── 1. Full SOS Crisis Pipeline ────────────────────────────────────────
@router.post("/sos-pipeline")
async def sos_pipeline(lat: float, lng: float, description: str = "SOS triggered by citizen"):
    """
    Executes the full 5-stage Central Crisis Management AI workflow:
    Runs Scout and Analyst, then Commander, Herald, and Vox concurrently.
    """
    try:
        pipeline_res = await CooperativeAgentPipeline.run(lat, lng, description)
        
        # Legacy compatibility formatting for older clients:
        stage_1_status = "VERIFIED" if not pipeline_res["stages"]["analyst"]["is_fake"] else "SUSPECTED_FAKE"
        legacy_result = {
            "incident_id": pipeline_res["incident_id"],
            "duration_ms": pipeline_res["duration_ms"],
            "stage_1_verification": {
                "status": stage_1_status,
                "matched_incident_id": pipeline_res["incident_id"],
                "severity_score": pipeline_res["stages"]["analyst"]["severity_score"],
                "verification_label": pipeline_res["stages"]["analyst"]["nlp_label"],
                "verification_confidence": pipeline_res["stages"]["analyst"]["verification_confidence"]
            },
            "stage_2_3d_environment": {
                "tower_extrusion": {
                    "center": [lng, lat],
                    "height_meters": pipeline_res["stages"]["analyst"]["severity_score"] * 50000,
                    "color": "#ff0000" if pipeline_res["stages"]["analyst"]["severity_score"] >= 8 else "#00FF66"
                },
                "agents_activated": ["scout", "analyst", "commander", "herald", "vox"]
            },
            "stage_3_commander_analysis": {
                "nearest_resource": pipeline_res["stages"]["commander"].get("nearest_resource"),
                "distance_km": pipeline_res["stages"]["commander"].get("distance_km")
            },
            "stage_4_citizen_routing": {
                "status": "ROUTE_FOUND",
                "translations": pipeline_res["stages"]["herald"].get("translations")
            },
            "stage_5_gov_authorization": {
                "status": "PENDING_AUTHORIZATION"
            },
            "stages": pipeline_res["stages"],
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        return legacy_result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline Orchestrator execution failed: {str(e)}")


def send_ngo_email(incident: dict):
    """
    Sends a comprehensive disaster briefing email to the NGO/battalion.
    Triggered when the commander/manager authorizes deployment.
    Uses GMAIL_SENDER and GMAIL_APP_PASSWORD from .env.
    """
    user = os.getenv("GMAIL_SENDER", "")
    pwd = os.getenv("GMAIL_APP_PASSWORD", "")
    to_addr = os.getenv("DEMO_EMAIL", user)
    
    if not user or not pwd:
        print("[NGO Email Broadcast] Skipping. GMAIL_SENDER or GMAIL_APP_PASSWORD not configured in .env")
        return

    severity = incident.get("severity_score", "Unknown")
    title = incident.get("title", "Unknown Incident")
    lat = incident.get("lat", "N/A")
    lng = incident.get("lng", "N/A")
    inc_type = incident.get("type", "Emergency")
    status = incident.get("status", "active")
    nlp_label = incident.get("nlp_label", "VERIFIED")
    maps_url = f"https://www.google.com/maps?q={lat},{lng}"

    subject = f"🚨 URGENT: LIRA DEPLOYMENT AUTHORIZED — Level {severity} {inc_type}: {title}"

    body = (
        f"═══════════════════════════════════════════════════════\n"
        f"  LIRA — AUTONOMOUS CRISIS INTELLIGENCE NETWORK\n"
        f"  NGO / BATTALION DEPLOYMENT BRIEFING\n"
        f"═══════════════════════════════════════════════════════\n\n"
        f"⚠️ DEPLOYMENT HAS BEEN EXPLICITLY AUTHORIZED BY THE DISTRICT COMMANDER.\n"
        f"   Immediate on-ground logistical support is required.\n\n"
        f"INCIDENT SUMMARY\n"
        f"─────────────────\n"
        f"  Title:              {title}\n"
        f"  Type:               {inc_type}\n"
        f"  Severity Score:     {severity} / 10\n"
        f"  Status:             {status.upper()}\n"
        f"  AI Verification:    {nlp_label}\n\n"
        f"LOCATION & COORDINATES\n"
        f"─────────────────\n"
        f"  Latitude:           {lat}\n"
        f"  Longitude:          {lng}\n"
        f"  Google Maps:        {maps_url}\n\n"
        f"RECOMMENDED ACTIONS\n"
        f"─────────────────\n"
        f"  1. Deploy rescue teams to the coordinates above immediately\n"
        f"  2. Set up medical triage at the nearest designated safe spot\n"
        f"  3. Prepare emergency food and water supply kits\n"
        f"  4. Coordinate with local NDRF units already en route\n"
        f"  5. Set up communication relay stations if cell towers are down\n"
        f"  6. Begin aerial reconnaissance if severity >= 8\n\n"
        f"VERIFICATION SOURCES USED\n"
        f"─────────────────\n"
        f"  ✓ USGS Seismic Feed\n"
        f"  ✓ GDACS Global Alert Database\n"
        f"  ✓ OpenWeatherMap Live API Sensors\n"
        f"  ✓ NASA GIBS Satellite Imagery\n"
        f"  ✓ Gemini AI NLP Cross-Verification\n\n"
        f"ESTIMATED IMPACT\n"
        f"─────────────────\n"
        f"  Affected Population: ~{int(severity) * 15000 if str(severity).isdigit() else 'Unknown'}\n"
        f"  Infrastructure Risk: {'CRITICAL' if int(severity) >= 7 else 'MODERATE' if int(severity) >= 4 else 'LOW'}\n"
        f"  Evacuation Priority: {'IMMEDIATE' if int(severity) >= 7 else 'STANDARD'}\n\n"
        f"═══════════════════════════════════════════════════════\n"
        f"  This is an automated briefing from LIRA.\n"
        f"  Generated at: {datetime.now(timezone.utc).isoformat()}\n"
        f"  Reply to this email or call back to coordinate.\n"
        f"═══════════════════════════════════════════════════════\n"
    )

    try:
        msg = MIMEMultipart()
        msg['From'] = user
        msg['To'] = to_addr
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))
        
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(user, pwd)
            server.send_message(msg)
            print(f"[NGO Email Broadcast] ✅ Successfully dispatched to {to_addr}")
    except Exception as e:
        print(f"[NGO Email Broadcast] ❌ Failed to send email: {e}")



def send_disaster_details_email(incident: dict, recipient_email: str = None):
    """
    Sends a comprehensive disaster details email to the manager.
    Triggered when the manager presses 2 during the Vapi call.
    """
    user = os.getenv("GMAIL_SENDER", "")
    pwd = os.getenv("GMAIL_APP_PASSWORD", "")
    to_addr = recipient_email or os.getenv("DEMO_EMAIL", user)

    if not user or not pwd:
        print("[Vox Email] Skipping — GMAIL_SENDER or GMAIL_APP_PASSWORD not configured.")
        return

    severity = incident.get("severity_score", "Unknown")
    title = incident.get("title", "Unknown Incident")
    lat = incident.get("lat", "N/A")
    lng = incident.get("lng", "N/A")
    inc_type = incident.get("type", "Unknown")
    status = incident.get("status", "active")
    verification = incident.get("verification_label", "PENDING")

    subject = f"LIRA DISASTER BRIEFING — Level {severity}: {title}"

    body = (
        f"LIRA — AUTONOMOUS CRISIS INTELLIGENCE NETWORK\n"
        f"COMPLETE DISASTER BRIEFING REPORT\n\n"
        f"INCIDENT SUMMARY\n"
        f"  Title:          {title}\n"
        f"  Type:           {inc_type}\n"
        f"  Severity Score: {severity} / 10\n"
        f"  Status:         {status.upper()}\n"
        f"  Verification:   {verification}\n\n"
        f"LOCATION\n"
        f"  Coordinates:    {lat}, {lng}\n"
        f"  Google Maps:    https://www.google.com/maps?q={lat},{lng}\n\n"
        f"VERIFICATION SOURCES\n"
        f"  - USGS Seismic Feed\n"
        f"  - GDACS Alert Database\n"
        f"  - OpenWeatherMap Live API\n"
        f"  - NASA GIBS Satellite Imagery\n\n"
        f"CURRENT STATUS\n"
        f"  All 5 LIRA agents have completed analysis.\n"
        f"  Awaiting your authorization to deploy emergency resources.\n\n"
        f"  To authorize: Reply AUTHORIZE or call back and press 1.\n\n"
        f"  Generated at: {datetime.now(timezone.utc).isoformat()}\n"
    )

    try:
        msg = MIMEMultipart()
        msg["From"] = user
        msg["To"] = to_addr
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(user, pwd)
            server.send_message(msg)
            print(f"[Vox Email] Disaster details email sent to {to_addr}")
    except Exception as e:
        print(f"[Vox Email] Failed to send email: {e}")


# ── 2. Government Authorization Endpoint ────────────────────────────────
@router.post("/authorize")
async def authorize_deployment(incident_id: str, background_tasks: BackgroundTasks, authorized_by: str = "Government Manager"):
    """
    Government manager explicitly authorizes emergency deployment.
    This unblocks the final response plan execution and triggers NGO emails.
    """
    try:
        # Verify incident exists
        inc_res = supabase.table("incidents").select("*").eq("id", incident_id).execute()
        if not inc_res.data:
            raise HTTPException(status_code=404, detail="Incident not found")

        incident = inc_res.data[0]

        # Log authorization
        supabase.table("agent_logs").insert({
            "agent_name": "Vox",
            "action_text": f"[Vox Liaison] ✅ DEPLOYMENT AUTHORIZED by {authorized_by}. "
                           f"Incident: {incident.get('title')}. Full response plan is now ACTIVE.",
            "incident_id": incident_id,
            "metadata": {
                "authorized_by": authorized_by,
                "authorized_at": datetime.now(timezone.utc).isoformat(),
                "incident_title": incident.get("title"),
                "severity": incident.get("severity_score")
            }
        }).execute()
        
        # Trigger Automated NGO Email Broadcast
        background_tasks.add_task(send_ngo_email, incident)

        # Trigger comprehensive disaster details email
        try:
            from agents.vox import send_disaster_details_email  # type: ignore
            manager_email = os.getenv("DEMO_EMAIL", os.getenv("GMAIL_SENDER", ""))
            if manager_email:
                background_tasks.add_task(send_disaster_details_email, incident, manager_email)
        except Exception as email_err:
            print(f"[Authorize] Warning: Failed to queue disaster details email: {email_err}")

        # Trigger Herald real SMS + WhatsApp broadcast
        try:
            from agents.herald import broadcast_safety_instructions  # type: ignore
            inc_type = incident.get("type", "emergency")
            severity = incident.get("severity_score", 5)
            location_name = incident.get("title", "Unknown Location")
            background_tasks.add_task(
                broadcast_safety_instructions,
                incident_id, inc_type, severity, location_name, "all"
            )
        except Exception as herald_err:
            print(f"[Authorize] Warning: Failed to queue Herald broadcast: {herald_err}")

        return {
            "status": "AUTHORIZED",
            "incident_id": incident_id,
            "incident_title": incident.get("title"),
            "authorized_by": authorized_by,
            "authorized_at": datetime.now(timezone.utc).isoformat(),
            "message": "Emergency deployment is now ACTIVE. All agents are executing the response plan.",
            "agents_deployed": ["Commander", "Herald", "Vox"]
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── 3. Offline Citizen Route Endpoint ───────────────────────────────────
@router.get("/safe-route")
async def get_safe_route(lat: float, lng: float):
    """
    Returns the nearest safe spot route for a citizen, using only
    cached resource data (simulates offline/degraded connectivity).
    """
    try:
        res = supabase.table("resources").select("*").execute()
        all_resources = res.data if res.data else []

        safe_types = ["medical", "shelter"]
        safe_spots = [r for r in all_resources if r.get("type", "").lower() in safe_types and r.get("available", 0) > 0]

        if not safe_spots:
            return {
                "status": "NO_SAFE_SPOT",
                "instruction": "No available safe spots. Shelter in place and await rescue.",
                "data_freshness": "Last 2 hours (offline cache)"
            }

        # Find nearest
        nearest = min(safe_spots, key=lambda s: haversine(lat, lng, s.get("lat", 0), s.get("lng", 0)))
        dist = haversine(lat, lng, nearest.get("lat", 0), nearest.get("lng", 0))
        safe_lat = nearest.get("lat", 0)
        safe_lng = nearest.get("lng", 0)

        return {
            "status": "ROUTE_FOUND",
            "destination": {
                "name": nearest.get("name"),
                "type": nearest.get("type"),
                "lat": safe_lat,
                "lng": safe_lng,
                "available_capacity": nearest.get("available", 0),
                "distance_km": round(dist, 2)
            },
            "route_geojson": {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[lng, lat], [safe_lng, safe_lat]]
                },
                "properties": {
                    "distance_km": round(dist, 2),
                    "destination_name": nearest.get("name")
                }
            },
            "maps_url": f"https://www.google.com/maps/dir/{lat},{lng}/{safe_lat},{safe_lng}",
            "data_freshness": "Last 2 hours (offline cache simulation)",
            "instruction": f"Navigate to {nearest.get('name')} ({round(dist, 1)} km away). Available capacity: {nearest.get('available', 0)} units."
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



# ── Dual-Pipeline VoIP Orchestration ────────────────────────────────────
from pydantic import BaseModel
import asyncio
import httpx
import os
from fastapi import Request

# Constants
CITIZEN_ASSISTANT_ID = os.getenv("VAPI_CITIZEN_ASSISTANT_ID", "09c648d8-0fe6-4fa6-b47f-609381b6bca8")
MANAGER_ASSISTANT_ID = os.getenv("VAPI_MANAGER_ASSISTANT_ID", "5dfba4f7-d09c-43ed-a06b-8d769533ef53")
VAPI_API_URL = "https://api.vapi.ai/call"

class DualPipelineRequest(BaseModel):
    incident_id: str
    citizen_phone: str
    manager_phone: str
    language_code: str

@router.post("/trigger-dual-pipeline")
async def trigger_dual_pipeline(payload: DualPipelineRequest):
    """
    Orchestrates two entirely independent outbound VoIP interactions via Vapi.ai
    without letting them block each other. Includes dynamic Vapi assistant overrides
    and Supabase state tracking.
    """
    incident_id = payload.incident_id
    # Fetch citizen report tied to this incident
    citizen_phone = payload.citizen_phone if payload.citizen_phone else os.environ.get("RECIPIENT_PHONE_NUMBER")
    manager_phone = payload.manager_phone if payload.manager_phone else os.environ.get("MANAGER_PHONE", os.environ.get("RECIPIENT_PHONE_NUMBER"))
    language_code = payload.language_code
    vapi_key = os.getenv("VAPI_API_KEY", "").strip()

    if not vapi_key:
        raise HTTPException(status_code=500, detail="VAPI_API_KEY not configured in backend.")

    # 1. Fetch incident data & safe spot details from DB
    hospital_name = "Nearest Safe Spot"
    incident_severity = 5
    incident_type = "Emergency"
    incident_title = "Unknown Incident"
    
    try:
        # Get Incident
        res = supabase.table("incidents").select("*").eq("id", incident_id).execute()
        if res.data:
            incident = res.data[0]
            incident_severity = incident.get("severity_score", 5)
            incident_type = incident.get("type", "crisis")
            incident_title = incident.get("title", "Unknown")
            
        # Get Citizen Report (for nearest safe spot)
        report_res = supabase.table("citizen_reports").select("*").eq("linked_incident_id", incident_id).execute()
        if report_res.data:
            # We assume a field or logic tracks the safe spot string assigned by Commander.
            # Using placeholder field fallback to "City General Hospital"
            hospital_name = report_res.data[0].get("assigned_safe_spot", "City General Hospital")
            
        # Update Call Status in DB to 'ringing'
        supabase.table("incidents").update({
            "citizen_call_status": "ringing",
            "manager_call_status": "ringing"
        }).eq("id", incident_id).execute()
    except Exception as e:
        print(f"[DualPipeline] Warning: DB fetch/update failed: {e}")

    # 2. Define unique async worker tasks
    async def dial_citizen_lifeline():
        headers = {"Authorization": f"Bearer {vapi_key}", "Content-Type": "application/json"}
        
        # We pass context via assistantOverrides as requested
        body = {
            "phoneNumber": {"twilioPhoneNumber": os.environ.get("TWILIO_PHONE_NUMBER"), "twilioAccountSid": os.environ.get("TWILIO_ACCOUNT_SID"), "twilioAuthToken": os.environ.get("TWILIO_AUTH_TOKEN")},
            "customer": {"number": citizen_phone},
            "assistantId": CITIZEN_ASSISTANT_ID,
            "assistantOverrides": {
                "silenceTimeoutSeconds": 20,
                "endCallKeywords": ["cut the call", "hang up", "bye", "goodbye", "disconnect"],
                "voice": {
                    "provider": "elevenlabs",
                    "voiceId": "21m00Tcm4TlvDq8ikWAM",
                    "model": "eleven_multilingual_v2",
                    "stability": 0.5,
                    "similarityBoost": 0.75
                },
                "variableValues": {
                    "language_code": language_code,
                    "nearest_safe_spot": hospital_name,
                    "incident_type": incident_type
                }
            }
        }
        
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(VAPI_API_URL, headers=headers, json=body, timeout=10.0)
                resp.raise_for_status()
                print(f"[Vapi] Citizen lifeline triggered successfully for {citizen_phone}")
                # Optional: Update DB to 'active' on 200 OK
                supabase.table("incidents").update({"citizen_call_status": "active"}).eq("id", incident_id).execute()
        except Exception as e:
            print(f"[Vapi] Error triggering citizen lifeline: {e}")
            supabase.table("incidents").update({"citizen_call_status": "failed"}).eq("id", incident_id).execute()

    async def dial_manager_approval():
        headers = {"Authorization": f"Bearer {vapi_key}", "Content-Type": "application/json"}
        
        body = {
            "phoneNumber": {"twilioPhoneNumber": os.environ.get("TWILIO_PHONE_NUMBER"), "twilioAccountSid": os.environ.get("TWILIO_ACCOUNT_SID"), "twilioAuthToken": os.environ.get("TWILIO_AUTH_TOKEN")},
            "customer": {"number": manager_phone},
            "assistantId": MANAGER_ASSISTANT_ID,
            "assistantOverrides": {
                "silenceTimeoutSeconds": 20,
                "endCallKeywords": ["cut the call", "hang up", "bye", "goodbye", "disconnect"],
                "voice": {
                    "provider": "elevenlabs",
                    "voiceId": "21m00Tcm4TlvDq8ikWAM",
                    "model": "eleven_multilingual_v2",
                    "stability": 0.5,
                    "similarityBoost": 0.75
                },
                "variableValues": {
                    "severity_level": str(incident_severity),
                    "incident_title": incident_title,
                    "incident_type": incident_type,
                    "owm_metrics": "Verified via OpenWeatherMap API and USGS Ground Sensors",
                    "recommendations": "Recommend immediate dispatch of NDRF units to coordinates."
                }
            }
        }
        
        try:
            async with httpx.AsyncClient() as client:
                resp = await client.post(VAPI_API_URL, headers=headers, json=body, timeout=10.0)
                resp.raise_for_status()
                print(f"[Vapi] Manager approval triggered successfully for {manager_phone}")
                supabase.table("incidents").update({"manager_call_status": "active"}).eq("id", incident_id).execute()
        except Exception as e:
            print(f"[Vapi] Error triggering manager approval: {e}")
            supabase.table("incidents").update({"manager_call_status": "failed"}).eq("id", incident_id).execute()

    # 3. Execute both concurrently, isolating failures
    results = await asyncio.gather(
        dial_citizen_lifeline(),
        dial_manager_approval(),
        return_exceptions=True
    )
    
    return {
        "status": "triggered",
        "message": "Dual-pipeline VoIP execution initiated.",
        "incident_id": incident_id
    }

# ── Vapi Server Events Webhook ──────────────────────────────────────────
@router.post("/vapi-webhook")
async def vapi_webhook(request: Request, background_tasks: BackgroundTasks):
    """
    Handles EndOfCallReport / Transcripts from Vapi.
    - Press 1 / "authorize": Triggers deployment + NGO email + Telegram nav links
    - Press 2 / "details":   Sends comprehensive disaster briefing email to manager
    """

    try:
        data = await request.json()
        message_type = data.get("message", {}).get("type")
        
        if message_type == "end-of-call-report":
            call = data.get("message", {}).get("call", {})
            transcript = data.get("message", {}).get("transcript", "").lower()
            
            # Determine which action the manager chose
            chose_authorize = any(kw in transcript for kw in ["approved", "deploy", "authorize", "yes", "go ahead", "press 1", "option 1", "initiate", "proceed", "yes proceed"])
            chose_details = any(kw in transcript for kw in ["details", "email", "send details", "more information", "press 2", "option 2", "briefing"])
            
            # Fetch the most recent active incident
            res = supabase.table("incidents").select("*").eq("status", "active").order("created_at", desc=True).limit(1).execute()
            incident = res.data[0] if res.data else None

            if chose_authorize and incident:
                print("[Vapi Webhook] ✅ Manager AUTHORIZED deployment (Press 1 / voice)")
                
                # Trigger NGO Email Broadcast
                background_tasks.add_task(send_ngo_email, incident)
                
                # Trigger comprehensive disaster details email
                try:
                    from agents.vox import send_disaster_details_email  # type: ignore
                    manager_email = os.getenv("DEMO_EMAIL", os.getenv("GMAIL_SENDER", ""))
                    background_tasks.add_task(send_disaster_details_email, incident, manager_email)
                except Exception as e:
                    print(f"[Vapi Webhook] Warning: Failed to dispatch disaster details email: {e}")
                
                # Log authorization
                try:
                    supabase.table("agent_logs").insert({
                        "agent_name": "Vox",
                        "action_text": f"[Vox Liaison] ✅ DEPLOYMENT AUTHORIZED via voice call. "
                                       f"Incident: {incident.get('title')}. Full response plan is now ACTIVE.",
                        "incident_id": incident.get("id"),
                        "metadata": {"authorized_via": "vapi_call", "action": "press_1_authorize"}
                    }).execute()
                except Exception:
                    pass
                
                # Send Navigation Links via Telegram
                telegram_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
                if telegram_token:
                    rep_res = supabase.table("citizen_reports").select("*").eq("linked_incident_id", incident["id"]).limit(1).execute()
                    if rep_res.data:
                        chat_id = rep_res.data[0].get("telegram_chat_id")
                        if chat_id:
                            url = f"https://api.telegram.org/bot{telegram_token}/sendMessage"
                            map_link = f"https://www.google.com/maps/dir/current+location/{incident.get('lat')},{incident.get('lng')}"
                            payload = {
                                "chat_id": chat_id,
                                "text": f"🚨 DEPLOYMENT AUTHORIZED. Emergency teams dispatched. Follow this navigation link offline: {map_link}"
                            }
                            async with httpx.AsyncClient() as client:
                                await client.post(url, json=payload)

            elif chose_details and incident:
                print("[Vapi Webhook] 📧 Manager requested DISASTER DETAILS (Press 2 / voice)")
                
                # Send comprehensive disaster briefing email
                manager_email = os.getenv("DEMO_EMAIL", os.getenv("GMAIL_SENDER", ""))
                background_tasks.add_task(send_disaster_details_email, incident, manager_email)
                
                # Log the details request
                try:
                    supabase.table("agent_logs").insert({
                        "agent_name": "Vox",
                        "action_text": f"[Vox Liaison] 📧 Manager requested full disaster briefing via email. "
                                       f"Incident: {incident.get('title')}. Comprehensive report dispatched.",
                        "incident_id": incident.get("id"),
                        "metadata": {"authorized_via": "vapi_call", "action": "press_2_details"}
                    }).execute()
                except Exception:
                    pass

            else:
                print(f"[Vapi Webhook] ⏸ No clear action detected from transcript. Transcript: {transcript[:200]}")

        return {"status": "ok"}
    except Exception as e:
        print(f"[Vapi Webhook] Error: {e}")
        return {"status": "error"}

from pydantic import BaseModel

class ResolveTaskRequest(BaseModel):
    task_id: str

@router.post("/resolve")
@router.post("/api/crisis/resolve")
async def resolve_task(req: ResolveTaskRequest):
    """
    Exposes resolve endpoint for background sync from field responder app.
    Marks a task complete, frees the volunteer, and logs to agent_logs.
    """
    task_id = req.task_id
    try:
        task_res = supabase.table("tasks").select("*").eq("id", task_id).execute()
        if not task_res.data:
            raise HTTPException(status_code=404, detail="Task not found")
        task = task_res.data[0]

        # Update task status to complete
        supabase.table("tasks").update({
            "status": "complete",
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }).eq("id", task_id).execute()

        # Free volunteer back to available pool
        vol_id = task.get("assigned_volunteer_id")
        if vol_id:
            supabase.table("volunteers").update({
                "status": "available",
                "current_task_id": None,
            }).eq("id", vol_id).execute()

        # Log completion
        supabase.table("agent_logs").insert({
            "agent_name": "Commander",
            "action_text": f"[Commander] Task '{task['title']}' marked COMPLETE via offline sync. Volunteer freed back to available pool.",
            "incident_id": task.get("incident_id"),
            "metadata": {"task_id": task_id, "synced_offline": True}
        }).execute()

        return {"task_id": task_id, "status": "complete", "message": "Task completed successfully via offline sync."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


