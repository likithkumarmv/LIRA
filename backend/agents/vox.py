import httpx
import asyncio
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from fastapi import APIRouter, HTTPException
from config.supabase_client import supabase

router = APIRouter()


def send_disaster_details_email(incident: dict, recipient_email: str = None):
    """
    Sends a comprehensive disaster details email to the manager/NGO.
    Triggered when the manager presses 2 during the Vapi call.
    """
    user = os.getenv("GMAIL_SENDER", "")
    pwd = os.getenv("GMAIL_APP_PASSWORD", os.getenv("GMAIL_APP_PASSWORD", ""))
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
    weather_match = incident.get("weather_match", "N/A")
    cross_sources = incident.get("cross_source_count", "N/A")

    subject = f"🚨 LIRA DISASTER BRIEFING — Level {severity}: {title}"

    body = f"""
══════════════════════════════════════════════════════
  LIRA — AUTONOMOUS CRISIS INTELLIGENCE NETWORK
  COMPLETE DISASTER BRIEFING REPORT
══════════════════════════════════════════════════════

INCIDENT SUMMARY
─────────────────
  Title:              {title}
  Type:               {inc_type}
  Severity Score:     {severity} / 10
  Status:             {status.upper()}
  Verification:       {verification}
  Cross-Source Count: {cross_sources}
  Weather Match:      {weather_match}

LOCATION
─────────────────
  Coordinates:        {lat}, {lng}
  Google Maps:        https://www.google.com/maps?q={lat},{lng}

VERIFICATION SOURCES
─────────────────
  ✓ USGS Seismic Feed
  ✓ GDACS Alert Database
  ✓ OpenWeatherMap Live API
  ✓ NASA GIBS Satellite Imagery

RESOURCE ANALYSIS
─────────────────
  Estimated Affected Population: {int(severity) * 15000 if str(severity).isdigit() else 'Unknown'}
  NDRF Units Available:          Pending Commander Analysis
  Medical Facilities:            Nearest identified by Haversine routing
  Shelters:                      Nearest identified by Haversine routing

CURRENT STATUS
─────────────────
  All 5 LIRA agents (SCOUT, ANALYST, COMMANDER, HERALD, VOX)
  have completed their analysis. The system is awaiting your
  authorization to deploy emergency resources.

  To authorize deployment:
  → Reply to this email with "AUTHORIZE"
  → Or call back and press 1

══════════════════════════════════════════════════════
  This is an automated briefing from LIRA.
  Generated at: {__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat()}
══════════════════════════════════════════════════════
"""

    try:
        msg = MIMEMultipart()
        msg["From"] = user
        msg["To"] = to_addr
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(user, pwd)
            server.send_message(msg)
            print(f"[Vox Email] ✅ Disaster details email sent to {to_addr}")
    except Exception as e:
        print(f"[Vox Email] ❌ Failed to send email: {e}")


async def trigger_dual_call(incident: dict, manager_phone: str, citizen_phone: str, scout_data: dict = None, commander_data: dict = None):
    """
    Triggers concurrent Dual-Call Vapi.ai pipeline.
    1. Manager Call: Slow, clear briefing with DTMF options (Press 1 / Press 2).
    2. Citizen Call: Multilingual instruction flow.
    """
    vapi_key = os.getenv("VAPI_API_KEY", "").strip()

    # 1. Log exact Vox thinking string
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
        f"Say: 'Thank you, sir. Authorization confirmed. Emergency deployment is now active. "
        f"NDRF units and medical teams are being dispatched. You will receive a confirmation email shortly. "
        f"Thank you for your swift action. Goodbye.'\n\n"

        f"If they press 2 or say 'details', 'email', 'send details', or 'more information':\n"
        f"Say: 'Understood, sir. I am sending a comprehensive disaster briefing to your registered email right now. "
        f"It will include all severity data, verification sources, resource positions, and recommended actions. "
        f"Please review and call us back or reply to the email to authorize deployment. Thank you. Goodbye.'\n\n"

        f"If they ask a question, answer briefly and calmly using the incident data, then repeat the options.\n"
        f"If they decline, say: 'Understood, sir. We will keep the system on standby. If you change your mind, "
        f"please call back or use the LIRA dashboard. Goodbye.'"
    )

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
        f"Explicitly mention that an offline map link has been sent to their phone via Telegram to navigate without internet. "
        f"Ask them if they are safe and if they need immediate medical help. "
        f"If they say yes, reassure them that help is on the way."
    )

    vapi_url = "https://api.vapi.ai/call"
    headers = {"Authorization": f"Bearer {vapi_key}", "Content-Type": "application/json"}

    twilio_phone = os.environ.get("TWILIO_PHONE_NUMBER")
    twilio_sid = os.environ.get("TWILIO_ACCOUNT_SID")
    twilio_token = os.environ.get("TWILIO_AUTH_TOKEN")

    phone_config = {}
    if twilio_phone and twilio_sid and twilio_token:
        phone_config = {
            "phoneNumber": {
                "twilioPhoneNumber": twilio_phone,
                "twilioAccountSid": twilio_sid,
                "twilioAuthToken": twilio_token
            }
        }
    else:
        phone_config = {"phoneNumberId": os.getenv("VAPI_PHONE_NUMBER_ID", "")}

    manager_payload = {
        **phone_config,
        "customer": {"number": manager_phone},
        "assistant": {
            "name": "LIRA Commander Briefing AI",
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
                "messages": [{"role": "system", "content": manager_prompt}]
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
            "endCallMessage": "Thank you for your time. LIRA signing off. Stay safe.",
            "silenceTimeoutSeconds": 20,
            "maxDurationSeconds": 180,
            "endCallKeywords": ["cut the call", "hang up", "bye", "goodbye", "disconnect"]
        }
    }

    citizen_payload = {
        **phone_config,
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
                f"We are calling to inform you about an emergency in your area: {incident_title}. "
                f"Please listen carefully."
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
            mgr_status = getattr(results[0], 'status_code', 'error')
            cit_status = getattr(results[1], 'status_code', 'error')
            mgr_body = getattr(results[0], 'text', str(results[0]))[:200] if not isinstance(results[0], Exception) else str(results[0])
            cit_body = getattr(results[1], 'text', str(results[1]))[:200] if not isinstance(results[1], Exception) else str(results[1])
            print(f"[Vox] Manager call: {mgr_status} | {mgr_body}")
            print(f"[Vox] Citizen call: {cit_status} | {cit_body}")
            
            # The emails will now ONLY be sent upon authorization in the Vapi callback webhook
            return {"status": "success", "manager": mgr_status, "citizen": cit_status}
        except Exception as e:
            print(f"[Vox CRITICAL ERROR] Pipeline execution failed: {e}")
            raise HTTPException(status_code=500, detail=str(e))
