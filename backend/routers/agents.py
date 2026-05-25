import json
import asyncio
from datetime import datetime, timezone
from fastapi import APIRouter, Request, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from config.supabase_client import supabase
from agents.analyst import analyze_incident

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
        # Step 1 (0s): Insert log
        supabase.table("agent_logs").insert({
            "agent_name": "Scout",
            "action_text": "[Scout] 🌊 GDACS LIVE ALERT: Cyclone DELTA-7 detected in Arabian Sea. Tracking landfall trajectory toward Gujarat coast. Wind: 168 km/h."
        }).execute()
        
        await asyncio.sleep(1.0)
        
        # Step 2 (1s): Insert incident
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
            
        await asyncio.sleep(1.0)
        
        # Step 3 (2s): Insert log
        supabase.table("agent_logs").insert({
            "agent_name": "Analyst",
            "action_text": "[Analyst] ⚡ Cross-referencing OWM wind data... Confirmed 162 km/h at (21.17, 72.83). Severity assessment: 9/10. CRITICAL THRESHOLD EXCEEDED.",
            "incident_id": inc_id
        }).execute()
        
        await asyncio.sleep(1.0)
        
        # Step 4 (3s): Insert log
        supabase.table("agent_logs").insert({
            "agent_name": "Analyst",
            "action_text": "[Analyst] ✅ Real alert verified. Fake probability: 2%. Initiating Commander protocol. Estimated 2.3M people in impact zone.",
            "incident_id": inc_id
        }).execute()
        
        await asyncio.sleep(1.0)
        
        # Step 5 (4s): Insert log
        supabase.table("agent_logs").insert({
            "agent_name": "Commander",
            "action_text": "[Commander] 📍 Geospatial query complete. Nearest NDRF: Battalion 4 Delhi (847km), Battalion 6 Kolkata (891km). Calculating optimal routes...",
            "incident_id": inc_id
        }).execute()
        
        await asyncio.sleep(1.0)
        
        # Step 6 (5s): Insert log
        supabase.table("agent_logs").insert({
            "agent_name": "Commander",
            "action_text": "[Commander] 🚁 DEPLOYING: 2 NDRF battalions, 3 medical teams (Victoria Hospital + Hyderabad Camp), 8,500 food packets (Mumbai depot). ETA: 4.2 hours.",
            "incident_id": inc_id
        }).execute()
        
        await asyncio.sleep(1.0)
        
        # Step 7 (6s): Update resources available counts for ndrf and medical by 20%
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
            
        await asyncio.sleep(1.0)
        
        # Step 8 (7s): Insert log
        supabase.table("agent_logs").insert({
            "agent_name": "Herald",
            "action_text": "[Herald] 🌐 Gemini translating evacuation instructions to EN/HI/KN/TA/BN...",
            "incident_id": inc_id
        }).execute()
        
        await asyncio.sleep(1.0)
        
        # Step 9 (8s): Insert broadcast
        supabase.table("broadcasts").insert({
            "incident_id": inc_id,
            "message_en": "EMERGENCY: Cyclone DELTA-7 landfall imminent. Evacuate coastal areas immediately. Move to designated shelters.",
            "message_hi": "आपातकाल: चक्रवात DELTA-7 आ रहा है। तटीय क्षेत्र तुरंत खाली करें।",
            "message_kn": "ತುರ್ತು: ಚಂಡಮಾರುತ DELTA-7 ಬರುತ್ತಿದೆ. ತಟೀಯ ಪ್ರದೇಶ ತಕ್ಷಣ ಖಾಲಿ ಮಾಡಿ.",
            "message_ta": "அவசரம்: சுழற்காற்று DELTA-7 வருகிறது. கடலோர பகுதிகளை உடனே விட்டு செல்லுங்கள்.",
            "message_bn": "জরুরি: ঘূর্ণিঝড় DELTA-7 আসছে। উপকূলীয় এলাকা এখনই ছেড়ে যান।",
            "sms_sent_count": 1
        }).execute()
        
        await asyncio.sleep(1.0)
        
        # Step 10 (9s): Insert log
        supabase.table("agent_logs").insert({
            "agent_name": "Herald",
            "action_text": "[Herald] 📱 SMS broadcast dispatched in 5 languages. 1 verified number reached (demo mode). WhatsApp broadcast queued.",
            "incident_id": inc_id
        }).execute()
        
        await asyncio.sleep(1.0)
        
        # Step 11 (10s): Insert log
        supabase.table("agent_logs").insert({
            "agent_name": "Vox",
            "action_text": "[Vox] 📞 Initiating authorization call to Emergency Commander. Vapi agent connecting...",
            "incident_id": inc_id
        }).execute()
        
        await asyncio.sleep(1.0)
        
        # Step 12 (11s): Insert log
        supabase.table("agent_logs").insert({
            "agent_name": "Vox",
            "action_text": "[Vox] ✅ DEPLOYMENT AUTHORIZED. Full autonomous loop complete. Human chain replaced: 4 hours → 11 seconds. LIRA operational.",
            "incident_id": inc_id
        }).execute()
        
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
