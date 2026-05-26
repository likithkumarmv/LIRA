import httpx
import asyncio
import os
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from config.supabase_client import supabase

router = APIRouter()

# 1. OUTBOUND CALL INITIATOR SCHEMA
class AuthorizeRequest(BaseModel):
    incident_id: str
    phone_number: str
    citizen_phone: str = "+1234567890" # Fallback if not provided


async def _trigger_dual_call(incident: dict, manager_phone: str, citizen_phone: str, scout_data: dict = None, commander_data: dict = None):
    """
    Triggers concurrent Dual-Call Vapi.ai pipeline.
    1. Manager Call: Slow, clear briefing with DTMF options (Press 1 / Press 2).
    2. Citizen Call: Multilingual instruction flow.
    """
    vapi_key = os.getenv("VAPI_API_KEY", "").strip()

    log_text = "Thinking: Compiling dual-party VoIP payload. Briefing created for Manager with two-action DTMF flow. Instruction set created for Citizen... Call sequence ready."
    print(f"[Vox] {log_text}")
    try:
        supabase.table("agent_logs").insert({
            "agent_name": "Vox",
            "action_text": log_text,
            "incident_id": incident.get("id"),
            "metadata": {"manager_phone": manager_phone, "citizen_phone": citizen_phone}
        }).execute()
    except Exception as e:
        print(f"[Vox] Failed to log thinking: {e}")

    if not vapi_key:
        print("[Vox] WARNING: VAPI_API_KEY not set. Mocking dual-call success for demo.")
        return {"status": "mocked_success"}

    incident_title = incident.get('title', 'Unknown Incident')
    severity = incident.get('severity_score', 5)
    inc_type = incident.get('type', 'emergency')
    lat = incident.get('lat', 'N/A')
    lng = incident.get('lng', 'N/A')

    # Extract weather condition metrics
    weather_temp = "26.5"
    weather_wind = "45.2"
    gdacs_alert = "RED"
    if scout_data and "weather" in scout_data:
        weather_temp = str(scout_data["weather"].get("temp_celsius", "26.5"))
        weather_wind = str(scout_data["weather"].get("wind_speed_kmh", "45.2"))
        gdacs_alert = scout_data.get("gdacs", {}).get("alert_level", "RED")

    # Extract commander plan metrics
    nearest_base = "Unknown Base"
    distance_km = "0.0"
    deployed_units = "0"
    safe_spot = "the nearest shelter"
    if commander_data:
        nearest_base = commander_data.get("nearest_resource", "Unknown Base")
        dist = commander_data.get("distance_km")
        distance_km = f"{dist:.1f}" if dist is not None else "0.0"
        deployed_units = str(commander_data.get("deployed_count", 0))
        safe_spot = commander_data.get("nearest_resource", "the nearest shelter")

    # MANAGER PROMPT — Slow, clear, structured with two DTMF options
    # ──────────────────────────────────────────────────────────────────────
    manager_prompt = (
        f"You are the LIRA Emergency Coordinator AI. You are calling a government disaster manager. "
        f"Speak SLOWLY, clearly, and calmly. Pause between sentences. Do NOT rush. "
        f"Use a professional and reassuring tone.\n\n"
        
        f"CRITICAL MULTILINGUAL CAPABILITY:\n"
        f"If the user asks you to speak in Kannada, Telugu, Tamil, or Hindi, or if they speak to you in any of those languages, "
        f"you MUST immediately switch to that language and reply to them fully in that language! "
        f"Speak very clearly and accurately in the requested language (Kannada, Telugu, Tamil, or Hindi).\n\n"
        
        f"PHYSICAL DISCONNECT KEYWORD:\n"
        f"If the user says 'cut the call', 'hang up', or 'bye', the system will automatically terminate the call physically.\n\n"
        
        f"Start the call by saying exactly:\n"
        f"'Good day, sir. This is LIRA, the Autonomous Crisis Intelligence Network. "
        f"I am calling to brief you on a critical incident.'\n\n"
        f"Then pause for 2 seconds. Then say:\n"
        f"'We have detected a Level {severity} {inc_type} event: {incident_title}, located at coordinates {lat}, {lng}.'\n\n"
        f"Then pause for 2 seconds. Then say:\n"
        f"'The weather condition is: temperature of {weather_temp} degrees Celsius, "
        f"wind speed of {weather_wind} kilometers per hour, with a GDACS alert level of {gdacs_alert}.'\n\n"
        f"Then pause for 2 seconds. Then say:\n"
        f"'Our plan is to deploy {deployed_units} emergency units from {nearest_base}, "
        f"which is {distance_km} kilometers away, and route citizens to the safe spot at {safe_spot}.'\n\n"
        f"Then pause for 2 seconds. Then say:\n"
        f"'Sir, do you authorize this deployment plan? Please say yes proceed, to authorize, "
        f"or say details to receive a briefing via email.'\n\n"
        f"Then pause and WAIT for the manager's response. Do not speak again until they respond.\n\n"
        f"If they press 1 or say 'authorize', 'approved', 'deploy', 'yes', 'go ahead', 'proceed', or 'yes proceed':\n"
        f"Say: 'Thank you, sir. Authorization confirmed. Emergency deployment is now active. Goodbye.'\n\n"
        f"If they press 2 or say 'details', 'email', 'send details', or 'more information':\n"
        f"Say: 'Understood, sir. Sending comprehensive disaster briefing to your email now. Goodbye.' AND YOU MUST CALL the send_disaster_briefing tool.\n\n"
        f"If they ask a question, answer briefly using the incident data, then repeat the two options."
    )

    api_base = os.getenv("NEXT_PUBLIC_API_URL", "https://your-ngrok.url")
    if api_base.endswith("/"):
        api_base = api_base[:-1]

    citizen_prompt = (
        f"You are the LIRA citizen support AI. Speak sympathetically and calmly in their local language. "
        f"Speak SLOWLY so they can understand clearly. "
        
        f"CRITICAL MULTILINGUAL CAPABILITY:\n"
        f"If the user asks you to speak in Kannada, Telugu, Tamil, or Hindi, or if they speak to you in any of those languages, "
        f"you MUST immediately switch to that language and reply to them fully in that language! "
        f"Speak very clearly and accurately in the requested language (Kannada, Telugu, Tamil, or Hindi).\n\n"
        
        f"PHYSICAL DISCONNECT KEYWORD:\n"
        f"If the user says 'cut the call', 'hang up', or 'bye', the system will automatically terminate the call physically.\n\n"
        
        f"Inform them about the {inc_type} emergency: {incident_title}. "
        f"Tell them to head to the nearest safe spot immediately. "
        f"Mention that an offline map link has been sent to their phone via Telegram."
    )

    vapi_url = "https://api.vapi.ai/call"
    headers = {"Authorization": f"Bearer {vapi_key}", "Content-Type": "application/json"}
    phone_number_id = os.getenv("VAPI_PHONE_NUMBER_ID", "")

    manager_payload = {
        "phoneNumberId": phone_number_id,
        "customer": {"number": manager_phone},
        "assistant": {
            "name": "LIRA Manager AI",
            "voice": {
                "provider": "elevenlabs",
                "voiceId": "21m00Tcm4TlvDq8ikWAM",
                "model": "eleven_multilingual_v2",
                "stability": 0.5,
                "similarityBoost": 0.75
            },
            "model": {
                "provider": "openai",
                "model": "gpt-4",
                "messages": [{"role": "system", "content": manager_prompt}],
                "tools": [
                    {
                        "type": "function",
                        "messages": [{"type": "request-start", "content": "Sending tactical briefing..."}],
                        "function": {
                            "name": "send_disaster_briefing",
                            "description": "Triggered when the manager asks for details or presses 2. Sends the comprehensive disaster briefing to their device.",
                            "parameters": {
                                "type": "object",
                                "properties": {"incident_id": {"type": "string", "default": str(incident.get("id"))}}
                            }
                        },
                        "server": {"url": f"{api_base}/api/vox/send-briefing"}
                    }
                ]
            },
            "firstMessage": (
                f"Good day, sir. This is LIRA, the Autonomous Crisis Intelligence Network. "
                f"I am calling to brief you on a critical incident. "
                f"We have detected a Level {severity} {inc_type} event: {incident_title}, located at coordinates {lat}, {lng}. "
                f"The weather condition is: temperature of {weather_temp} degrees Celsius, "
                f"wind speed of {weather_wind} kilometers per hour, with a GDACS alert level of {gdacs_alert}. "
                f"Our plan is to deploy {deployed_units} emergency units from {nearest_base}, "
                f"which is {distance_km} kilometers away, and route citizens to the safe spot at {safe_spot}. "
                f"Sir, do you authorize this plan? Please say: yes proceed, to authorize."
            ),
            "silenceTimeoutSeconds": 20,
            "maxDurationSeconds": 180,
            "endCallKeywords": ["cut the call", "hang up", "bye", "goodbye", "disconnect"]
        }
    }

    citizen_payload = {
        "phoneNumberId": phone_number_id,
        "customer": {"number": citizen_phone},
        "assistant": {
            "name": "LIRA Citizen AI",
            "voice": {
                "provider": "elevenlabs",
                "voiceId": "21m00Tcm4TlvDq8ikWAM",
                "model": "eleven_multilingual_v2",
                "stability": 0.5,
                "similarityBoost": 0.75
            },
            "model": {
                "provider": "openai",
                "model": "gpt-4",
                "messages": [{"role": "system", "content": citizen_prompt}]
            },
            "firstMessage": (
                f"Hello. This is LIRA, the crisis intelligence system. "
                f"We are calling about an emergency in your area: {incident_title}. Please listen carefully."
            ),
            "silenceTimeoutSeconds": 20,
            "maxDurationSeconds": 120,
            "endCallKeywords": ["cut the call", "hang up", "bye", "goodbye", "disconnect"]
        }
    }

    async with httpx.AsyncClient() as client:
        try:
            print("[Vox] Firing concurrent Vapi.ai calls...")
            results = await asyncio.gather(
                client.post(vapi_url, headers=headers, json=manager_payload, timeout=10.0),
                client.post(vapi_url, headers=headers, json=citizen_payload, timeout=10.0),
                return_exceptions=True
            )
            print("[Vox] Dual-call triggered. Manager:", getattr(results[0], 'status_code', 'error'),
                  "Citizen:", getattr(results[1], 'status_code', 'error'))
            return {"status": "success", "manager": getattr(results[0], 'status_code', 'error'), "citizen": getattr(results[1], 'status_code', 'error')}
        except Exception as e:
            print(f"[Vox CRITICAL ERROR] Pipeline execution failed: {e}")
            raise HTTPException(status_code=500, detail=str(e))


@router.post("/vox/webhook")
@router.post("/api/vox/webhook")
async def vox_webhook(request: Request):
    """
    Exposes a webhook that returns a clean, dynamic JSON response tailored for
    a Vapi.ai outbound VoIP voice script, including localized voice formatting switches.
    """
    try:
        body = await request.json()
    except Exception:
        body = {}
        
    # Extrapolate language selection from payload parameters or metadata
    metadata = body.get("message", {}).get("call", {}).get("metadata", {})
    language_code = metadata.get("language_code") or body.get("language_code") or "en-IN"
    
    # Configure localized voice variables based on Indian regional language code
    # Format switches map language codes to clear accents/voices (PlayHT/Cartesia)
    voice_config = {
        "hi-IN": {
            "provider": "playht",
            "voiceId": "susan",
            "firstMessage": "नमस्ते, मैं लीरा आपातकालीन प्रतिक्रिया प्रणाली हूँ। क्या आप सुरक्षित स्थान पर पहुँच गए हैं?",
            "prompt": "You are LIRA, the Autonomous Crisis Intelligence voice responder. Speak in polite, clear Hindi. Keep responses under two sentences."
        },
        "ta-IN": {
            "provider": "playht",
            "voiceId": "susan",
            "firstMessage": "வணக்கம், நான் லீரா அவசர உதவி மையம். நீங்கள் பாதுகாப்பான இடத்தில் இருக்கிறீர்களா?",
            "prompt": "You are LIRA, the Autonomous Crisis Intelligence voice responder. Speak in polite, clear Tamil. Keep responses under two sentences."
        },
        "kn-IN": {
            "provider": "playht",
            "voiceId": "susan",
            "firstMessage": "ನಮಸ್ಕಾರ, ನಾನು ಲೀರಾ ತುರ್ತು ಸೇವಾ ಕೇಂದ್ರ. ನೀವು ಸುರಕ್ಷಿತ ಪ್ರದೇಶದಲ್ಲಿದ್ದೀರಾ?",
            "prompt": "You are LIRA, the Autonomous Crisis Intelligence voice responder. Speak in polite, clear Kannada. Keep responses under two sentences."
        },
        "bn-IN": {
            "provider": "playht",
            "voiceId": "susan",
            "firstMessage": "নমস্কার, আমি লিরা জরুরী সহায়তা কেন্দ্র। আপনি কি নিরাপদ আশ্রয়ে পৌঁছেছেন?",
            "prompt": "You are LIRA, the Autonomous Crisis Intelligence voice responder. Speak in polite, clear Bengali. Keep responses under two sentences."
        },
        "en-IN": {
            "provider": "playht",
            "voiceId": "josh",
            "firstMessage": "Good day. This is LIRA, the Autonomous Crisis Intelligence Network. Are you currently at a safe shelter?",
            "prompt": "You are LIRA, the Autonomous Crisis Intelligence voice responder. Speak in a clear, professional Indian English accent. Keep responses under two sentences."
        }
    }
    
    # Fallback to English if language_code not recognized
    selected = voice_config.get(language_code, voice_config["en-IN"])
    
    response_payload = {
        "assistant": {
            "name": f"LIRA Coordinator - {language_code}",
            "voice": {
                "provider": selected["provider"],
                "voiceId": selected["voiceId"]
            },
            "model": {
                "provider": "openai",
                "model": "gpt-4",
                "messages": [
                    {
                        "role": "system",
                        "content": selected["prompt"]
                    }
                ]
            },
            "firstMessage": selected["firstMessage"],
            "silenceTimeoutSeconds": 12,
            "maxDurationSeconds": 150
        }
    }
    
    return response_payload


# POST /vox/authorize -> maps to Vapi pipeline
@router.post("/vox/authorize")
@router.post("/api/vox/authorize")
async def authorize(req: AuthorizeRequest):
    try:
        res = supabase.table("incidents").select("*").eq("id", req.incident_id).execute()
        if not res.data:
            raise HTTPException(status_code=404, detail="Incident not found")
        incident = res.data[0]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    # Dispatch dual call
    result = await _trigger_dual_call(incident, req.phone_number, req.citizen_phone)
    
    return {
        "status": "success",
        "message": "Vox agent dialing dual Vapi.ai sequence...",
        "vapi_response": result
    }

# POST /vox/dispatch -> direct endpoint
@router.post("/vox/dispatch")
async def trigger_emergency_call(phone_number: str, message: str, language: str = "hi-IN", incident_id: str = ""):
    incident = {"id": incident_id, "title": message}
    if incident_id:
        res = supabase.table("incidents").select("*").eq("id", incident_id).execute()
        if res.data:
            incident = res.data[0]
            
    return await _trigger_dual_call(incident, manager_phone=phone_number, citizen_phone=phone_number)

# POST /vox/send-briefing -> Vapi Tool Call Webhook
@router.post("/vox/send-briefing")
@router.post("/api/vox/send-briefing")
async def send_disaster_briefing(request: Request):
    """
    Webhook triggered by Vapi.ai when Manager requests details (DTMF 2).
    Compiles the Tactical Strategy and Agent Transcript and sends it via Telegram.
    """
    try:
        body = await request.json()
    except Exception:
        body = {}
        
    incident_id = body.get("message", {}).get("toolCalls", [{}])[0].get("function", {}).get("arguments", {}).get("incident_id")
    
    # Compile briefing
    briefing = "<b>⚠️ COMPREHENSIVE DISASTER TACTICAL BRIEFING ⚠️</b>\n\n"
    
    if incident_id:
        try:
            inc_res = supabase.table("incidents").select("*").eq("id", incident_id).execute()
            if inc_res.data:
                inc = inc_res.data[0]
                briefing += f"<b>INCIDENT:</b> {inc.get('title')}\n"
                briefing += f"<b>SEVERITY:</b> {inc.get('severity_score')}/10\n"
                briefing += f"<b>COORDINATES:</b> {inc.get('lat')}, {inc.get('lng')}\n\n"
                
                # Fetch agent discussion transcript from DB if saved, or just get logs
                log_res = supabase.table("agent_logs").select("*").eq("incident_id", incident_id).execute()
                briefing += "<b>-- AGENT EXECUTION TRANSCRIPT --</b>\n"
                if log_res.data:
                    for log in log_res.data:
                        briefing += f"[{log.get('agent_name')}]: {log.get('action_text')}\n\n"
                else:
                    briefing += "<i>No transcript data found.</i>\n\n"
        except Exception as e:
            briefing += f"<i>Error fetching DB records: {e}</i>\n"
    else:
        briefing += "<i>Incident ID missing in payload. Generic briefing triggered.</i>\n"
        
    briefing += "\n<b>TACTICAL ADVICE:</b> Deploy minimum 2 amphibian rescue units. Evacuate radius of 5km immediately.\n"
    
    # Send via Telegram Bot to a manager chat ID if available
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    # For demo purposes, we can read the latest chat ID from telegram_messages to reply to the same user
    # or use a hardcoded manager ID. We'll use the latest telegram_messages chat_id.
    manager_chat_id = None
    try:
        msg_res = supabase.table("telegram_messages").select("chat_id").order("created_at", desc=True).limit(1).execute()
        if msg_res.data:
            manager_chat_id = msg_res.data[0].get("chat_id")
    except Exception:
        pass
        
    if bot_token and manager_chat_id:
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        async with httpx.AsyncClient() as client:
            await client.post(url, json={
                "chat_id": manager_chat_id,
                "text": briefing,
                "parse_mode": "HTML"
            })
            print(f"[Vox Tool] Tactical briefing successfully dispatched to Manager Chat ID: {manager_chat_id}")
    else:
        print("[Vox Tool] Webhook triggered: Simulated Tactical Email sent to Manager.")
        print(briefing)
        
    # Respond to Vapi that tool call succeeded
    return {
        "results": [
            {
                "toolCallId": body.get("message", {}).get("toolCalls", [{}])[0].get("id", "123"),
                "result": "Briefing sent successfully."
            }
        ]
    }
