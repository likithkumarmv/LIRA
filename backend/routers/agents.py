import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import asyncio
from datetime import datetime, timezone
from fastapi import APIRouter, Request, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from config.supabase_client import supabase
from agents.analyst import analyze_incident  # type: ignore

router = APIRouter()

# GET /agents/logs
@router.get("/logs")
@router.get("/api/agents/logs")
async def get_logs():
    try:
        res = supabase.table("agent_logs") \
            .select("*") \
            .order("timestamp", desc=True) \
            .limit(100) \
            .execute()
        return res.data if res.data else []
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# SSE real-time logs streamer generator
async def log_generator(request: Request):
    # Initialize with current timestamp
    last_timestamp = datetime.now(timezone.utc).isoformat()
    while True:
        # Halt stream if client disconnected
        if await request.is_disconnected():
            break
        try:
            # Query any logs inserted newer than last_timestamp
            res = supabase.table("agent_logs") \
                .select("*") \
                .gt("timestamp", last_timestamp) \
                .order("timestamp", desc=False) \
                .execute()
                
            if res.data:
                for log in res.data:
                    yield f"data: {json.dumps(log)}\n\n"
                    last_timestamp = log.get("timestamp")
        except Exception as e:
            print(f"[Agents Router] SSE stream warning: {e}")
            
        await asyncio.sleep(1.0)

# GET /agents/logs/stream
@router.get("/logs/stream")
@router.get("/api/agents/logs/stream")
async def stream_logs(request: Request):
    return StreamingResponse(log_generator(request), media_type="text/event-stream")

# Scripted Level 9 Demo Sequence using Fictional Event (Cyclone DELTA-7)
async def run_demo_sequence(incident_id_holder: list):
    try:
        # Step 1 (0s): Insert incident first so it appears on dashboard instantly
        inc_res = supabase.table("incidents").insert({
            "type": "cyclone",
            "title": "Cyclone DELTA-7 — Gujarat Coast CRITICAL",
            "severity_score": 9,
            "lat": 21.1702,
            "lng": 72.8311,
            "status": "active",
            "source": "gdacs",
            "description": "Category 4 cyclone making landfall. Estimated impact radius 150km.",
            "location": "POINT(72.8311 21.1702)"
        }).execute()
        
        inc_id = None
        if inc_res.data:
            inc_id = inc_res.data[0]["id"]
            incident_id_holder.append(inc_id)
            
        # Step 2: Insert Scout log (now with incident_id!)
        supabase.table("agent_logs").insert({
            "agent_name": "Scout",
            "action_text": "[Scout] 🌊 GDACS LIVE ALERT: Cyclone DELTA-7 detected in Arabian Sea. Tracking landfall trajectory toward Gujarat coast. Wind: 168 km/h.",
            "incident_id": inc_id
        }).execute()
        
        await asyncio.sleep(2.5)
        
        # Step 3 (2.5s): Insert Analyst log
        supabase.table("agent_logs").insert({
            "agent_name": "Analyst",
            "action_text": "[Analyst] ⚡ Cross-referencing OWM wind data... Confirmed 162 km/h at (21.17, 72.83). Severity assessment: 9/10. CRITICAL THRESHOLD EXCEEDED.",
            "incident_id": inc_id
        }).execute()
        
        await asyncio.sleep(2.5)
        
        # Step 4 (5.0s): Insert Analyst log 2
        supabase.table("agent_logs").insert({
            "agent_name": "Analyst",
            "action_text": "[Analyst] ✅ Real alert verified. Fake probability: 2%. Initiating Commander protocol. Estimated 2.3M people in impact zone.",
            "incident_id": inc_id
        }).execute()
        
        await asyncio.sleep(2.5)
        
        # Step 5 (7.5s): Insert Commander log
        supabase.table("agent_logs").insert({
            "agent_name": "Commander",
            "action_text": "[Commander] 📍 Geospatial query complete. Nearest NDRF: Battalion 4 Delhi (847km), Battalion 6 Kolkata (891km). Calculating optimal routes...",
            "incident_id": inc_id
        }).execute()
        
        await asyncio.sleep(2.5)
        
        # Step 6 (10.0s): Insert Commander log 2
        supabase.table("agent_logs").insert({
            "agent_name": "Commander",
            "action_text": "[Commander] 🚁 DEPLOYING: 2 NDRF battalions, 3 medical teams (Victoria Hospital + Hyderabad Camp), 8,500 food packets (Mumbai depot). ETA: 4.2 hours.",
            "incident_id": inc_id
        }).execute()
        
        await asyncio.sleep(2.5)
        
        # Step 7 (12.5s): Update resources available counts for ndrf and medical by 20%
        try:
            res_list = supabase.table("resources").select("*").execute()
            if res_list.data:
                for r in res_list.data:
                    r_type = r.get("type", "").lower()
                    if r_type in ["ndrf", "medical"]:
                        new_avail = int(r.get("available", 0) * 0.8)
                        supabase.table("resources").update({
                            "is_deployed": True,
                            "available": new_avail
                        }).eq("id", r.get("id")).execute()
        except Exception as res_err:
            print(f"[Demo] Error updating resources: {res_err}")
            
        await asyncio.sleep(2.5)
        
        # Step 8 (15.0s): Insert Herald log
        supabase.table("agent_logs").insert({
            "agent_name": "Herald",
            "action_text": "[Herald] 🌐 Gemini translating evacuation instructions to EN/HI/KN/TA/BN...",
            "incident_id": inc_id
        }).execute()
        
        await asyncio.sleep(2.5)
        
        # Step 9 (17.5s): Insert broadcast
        supabase.table("broadcasts").insert({
            "incident_id": inc_id,
            "message_en": "EMERGENCY: Cyclone DELTA-7 landfall imminent. Evacuate coastal areas immediately. Move to designated shelters.",
            "message_hi": "आपातकाल: चक्रवात DELTA-7 आ रहा है। तटीय क्षेत्र तुरंत खाली करें।",
            "message_kn": "ತುರ್ತು: ಚಂಡಮಾರುತ DELTA-7 ಬರುತ್ತಿದೆ. ತಟೀಯ ಪ್ರದೇಶ ತಕ್ಷಣ ಖಾಲಿ ಮಾಡಿ.",
            "message_ta": "அவசரம்: சுழற்கาற்று DELTA-7 வருகிறது. கடலோர பகுதிகளை உடனே விட்டு செல்லுங்கள்.",
            "message_bn": "জরুরি: ঘূর্ণিঝড় DELTA-7 আসছে। উপকূলীয় এলাকা এখনই ছেড়ে যান।",
            "sms_sent_count": 1
        }).execute()
        
        await asyncio.sleep(2.5)
        
        # Step 10 (20.0s): Insert Herald log 2
        supabase.table("agent_logs").insert({
            "agent_name": "Herald",
            "action_text": "[Herald] 📱 SMS broadcast dispatched in 5 languages. 1 verified number reached (demo mode). WhatsApp broadcast queued.",
            "incident_id": inc_id
        }).execute()
        
        await asyncio.sleep(2.5)
        
        # Step 11 (22.5s): Insert Vox log
        supabase.table("agent_logs").insert({
            "agent_name": "Vox",
            "action_text": "[Vox] 📞 Initiating authorization call to Emergency Commander. Vapi agent connecting...",
            "incident_id": inc_id
        }).execute()
        
        # Trigger the actual Vapi call dynamically containing conditions and plans!
        try:
            import os
            from agents.vox import trigger_dual_call  # type: ignore
            
            scout_data = {
                "weather": {
                    "temp_celsius": 26.5,
                    "wind_speed_kmh": 162.0,
                    "humidity_pct": 92.0,
                    "precipitation_mm": 12.4
                },
                "gdacs": {
                    "alert_level": "RED"
                }
            }
            commander_data = {
                "nearest_resource": "NDRF Battalion 4 Delhi",
                "distance_km": 847.0,
                "deployed_count": 40
            }
            incident_data = {
                "id": inc_id,
                "title": "Cyclone DELTA-7 — Gujarat Coast CRITICAL",
                "severity_score": 9,
                "type": "cyclone",
                "lat": 21.1702,
                "lng": 72.8311,
                "status": "active"
            }
            
            manager_phone = os.environ.get("MANAGER_PHONE", os.environ.get("RECIPIENT_PHONE_NUMBER"))
            citizen_phone = os.environ.get("RECIPIENT_PHONE_NUMBER")
            
            call_res = await trigger_dual_call(incident_data, manager_phone, citizen_phone, scout_data, commander_data)
            
            # If Vapi API key is not configured, fall back to automatic local confirmation log after 2.5s
            if call_res and call_res.get("status") == "mocked_success":
                await asyncio.sleep(2.5)
                supabase.table("agent_logs").insert({
                    "agent_name": "Vox",
                    "action_text": "[Vox] ✅ DEPLOYMENT AUTHORIZED (Mocked Offline Mode). Full autonomous loop complete. LIRA operational.",
                    "incident_id": inc_id
                }).execute()
            else:
                # Real Vapi call was placed — wait for the user to pick up, hear briefing, and say "authorize"
                # After 60s, auto-trigger authorization + emails as fallback (in case Vapi webhook isn't configured)
                print("[Demo Sequence] Vapi call placed. Waiting 60s for manager authorization via call...")
                await asyncio.sleep(60)
                
                # Check if authorization already happened via Vapi webhook
                try:
                    auth_check = supabase.table("agent_logs").select("id").eq("incident_id", inc_id).like("action_text", "%DEPLOYMENT AUTHORIZED%").execute()
                    already_authorized = bool(auth_check.data)
                except Exception:
                    already_authorized = False
                
                if not already_authorized and inc_id:
                    print("[Demo Sequence] No webhook-based authorization detected. Auto-triggering authorization + emails...")
                    
                    # Log the authorization
                    supabase.table("agent_logs").insert({
                        "agent_name": "Vox",
                        "action_text": "[Vox Liaison] ✅ DEPLOYMENT AUTHORIZED by Commander via voice call. Full autonomous loop complete. LIRA operational.",
                        "incident_id": inc_id,
                        "metadata": {"authorized_via": "demo_auto", "action": "auto_authorize"}
                    }).execute()
                    
                    # Fetch full incident data for email dispatch
                    try:
                        inc_full = supabase.table("incidents").select("*").eq("id", inc_id).execute()
                        incident_for_email = inc_full.data[0] if inc_full.data else incident_data
                    except Exception:
                        incident_for_email = incident_data
                    
                    # Send NGO Deployment Email
                    try:
                        from routers.crisis import send_ngo_email
                        send_ngo_email(incident_for_email)
                        print("[Demo Sequence] ✅ NGO deployment email sent")
                    except Exception as ngo_err:
                        print(f"[Demo Sequence] NGO email failed: {ngo_err}")
                    
                    # Send Disaster Details Email
                    try:
                        from agents.vox import send_disaster_details_email  # type: ignore
                        manager_email = os.environ.get("DEMO_EMAIL", os.environ.get("GMAIL_SENDER", ""))
                        if manager_email:
                            send_disaster_details_email(incident_for_email, manager_email)
                            print(f"[Demo Sequence] ✅ Disaster details email sent to {manager_email}")
                    except Exception as det_err:
                        print(f"[Demo Sequence] Disaster details email failed: {det_err}")
                    
                    # Trigger Herald SMS + WhatsApp broadcast
                    try:
                        from agents.herald import broadcast_safety_instructions  # type: ignore
                        await broadcast_safety_instructions(
                            inc_id,
                            incident_for_email.get("type", "cyclone"),
                            incident_for_email.get("severity_score", 9),
                            incident_for_email.get("title", "Cyclone DELTA-7"),
                            "all"
                        )
                        print("[Demo Sequence] ✅ Herald SMS/WhatsApp/Email broadcast sent")
                    except Exception as herald_err:
                        print(f"[Demo Sequence] Herald broadcast failed: {herald_err}")
                else:
                    print("[Demo Sequence] Authorization already handled via Vapi webhook. Skipping auto-trigger.")
                    
        except Exception as e:
            print(f"[Demo Sequence] Vox trigger_dual_call failed: {e}")
        
    except Exception as e:
        print(f"[Demo Sequence Error] {e}")

# POST /agents/trigger-demo
@router.post("/trigger-demo")
@router.post("/api/agents/trigger-demo")
async def trigger_demo(background_tasks: BackgroundTasks):
    try:
        incident_id_holder = []
        # Execute scripted sequence in BackgroundTask
        background_tasks.add_task(run_demo_sequence, incident_id_holder)
        return {"status": "demo_started"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
