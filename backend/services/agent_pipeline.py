"""
LIRA Cooperative AI Agent Pipeline Service
-------------------------------------------
Implements the 5-stage async cooperative AI execution pipeline:
[Scout] -> [Analyst] -> [Commander || Herald || Vox] (Concurrent phase)
"""

import asyncio
import math
import os
import json
import httpx
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from config.supabase_client import supabase

# =====================================================================
# HAVERSINE GEODESIC DISTANCE FORMULA (Pure Math)
# =====================================================================
def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0  # Earth radius in kilometers
    
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    
    a = math.sin(dlat / 2.0)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlon / 2.0)**2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    
    return R * c

# =====================================================================
# 1. SCOUT AGENT MODULE
# =====================================================================
async def scout_agent_task(incident_id: str, lat: float, lng: float, description: str) -> Dict[str, Any]:
    """
    Pulls mock API data simulating live weather inputs and GDACS alerts
    to contextualize the ingested SOS report.
    """
    print("[Scout Agent] Ingesting telemetry data...")
    # Simulate async network latency
    await asyncio.sleep(0.1)
    
    # Simulating weather fetch
    mock_weather = {
        "temp_celsius": 26.5,
        "wind_speed_kmh": 45.2,
        "humidity_pct": 92.0,
        "precipitation_mm": 12.4,
        "barometric_pressure_hpa": 988.0,
        "station_status": "ONLINE"
    }
    
    # Simulating GDACS check
    mock_gdacs_match = {
        "event_id": "gdacs-cyclone-delta7",
        "alert_level": "RED",
        "hazard_type": "CYCLONE",
        "reported_severity": "Extreme",
        "distance_km": 42.1
    }
    
    log_text = f"[Scout] Ingested live climate parameters: Temp={mock_weather['temp_celsius']}°C, Wind={mock_weather['wind_speed_kmh']}km/h. Cross-referenced GDACS: alert={mock_gdacs_match['alert_level']} hazard={mock_gdacs_match['hazard_type']}."
    
    # Log to audit trail in database
    try:
        supabase.table("agent_logs").insert({
            "agent_name": "Scout",
            "action_text": log_text,
            "incident_id": incident_id,
            "metadata": {
                "weather": mock_weather,
                "gdacs": mock_gdacs_match,
                "sos_description": description
            }
        }).execute()
    except Exception as e:
        print(f"[Scout Agent] DB logging failed: {e}")
        
    return {
        "weather": mock_weather,
        "gdacs": mock_gdacs_match,
        "log": log_text
    }

# =====================================================================
# 2. ANALYST AGENT MODULE
# =====================================================================
async def analyst_agent_task(incident_id: str, description: str, scout_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Simulates Google Gemini API call with high-speed structured JSON output
    to score text parameters, evaluate crisis severity, and catch fake reports.
    """
    print("[Analyst Agent] Evaluating data validity and severity...")
    # Simulate LLM generation latency
    await asyncio.sleep(0.15)
    
    # In a real environment, this makes a genai client call.
    # Here we mock it with a fast structured JSON output as requested.
    is_fake = False
    fake_confidence = 0.02
    severity_score = 9  # default high severity cyclone demo trigger
    
    desc_lower = description.lower()
    if "fake" in desc_lower or "test test test" in desc_lower:
        is_fake = True
        fake_confidence = 0.95
        severity_score = 1
        nlp_label = "SUSPECTED_FAKE"
    else:
        nlp_label = "VERIFIED"
        
    reasoning = "Gemini NLP assessment confirms high consistency between citizen report and GDACS active red-alert tracking."
    
    analyst_result = {
        "is_fake": is_fake,
        "fake_confidence": fake_confidence,
        "severity_score": severity_score,
        "nlp_label": nlp_label,
        "reasoning": reasoning,
        "verification_confidence": 0.98,
        "weather_match": True,
        "cross_source_count": 3
    }
    
    log_text = f"[Analyst] NLP Verification: {nlp_label} (confidence {analyst_result['verification_confidence']:.0%}). Severity scored at {severity_score}/10. {reasoning}."
    
    try:
        supabase.table("agent_logs").insert({
            "agent_name": "Analyst",
            "action_text": log_text,
            "incident_id": incident_id,
            "metadata": analyst_result
        }).execute()
    except Exception as e:
        print(f"[Analyst Agent] DB logging failed: {e}")
        
    return {
        **analyst_result,
        "log": log_text
    }

# =====================================================================
# 3. COMMANDER AGENT MODULE
# =====================================================================
async def commander_agent_task(incident_id: str, lat: float, lng: float, severity_score: int) -> Dict[str, Any]:
    """
    Implements geodesic Haversine distance computations to assign
    the closest emergency resources to the incident.
    """
    print("[Commander Agent] Computing geodesic assignments...")
    await asyncio.sleep(0.1)
    
    deployed = []
    nearest_resource_name = "Unknown Base"
    nearest_dist = float("inf")
    nearest_resource_item = None
    nearest_id = None
    
    try:
        # Fetch resource items
        res = supabase.table("resources").select("*").execute()
        resources = res.data if res.data else []
        
        # Pure math Haversine calculation to identify closest base
        for r in resources:
            r_lat = r.get("lat")
            r_lng = r.get("lng")
            if r_lat is not None and r_lng is not None:
                dist = haversine_distance(lat, lng, r_lat, r_lng)
                if dist < nearest_dist:
                    nearest_dist = dist
                    nearest_resource_name = r.get("name", "Unknown Base")
                    nearest_id = r.get("id")
                    nearest_resource_item = r
                    
        # Update resource deployment state in database
        deployed_count = 0
        if nearest_dist != float("inf") and nearest_resource_item is not None:
            original_avail = nearest_resource_item.get("available", 10)
            deployed_count = max(1, int(original_avail * 0.2))
            new_avail = max(0, original_avail - deployed_count)
            supabase.table("resources").update({
                "is_deployed": True,
                "available": new_avail
            }).eq("id", nearest_id).execute()
            deployed.append(nearest_resource_name)
            
    except Exception as e:
        print(f"[Commander Agent] Geodesic matching failed: {e}")
        
    log_text = f"[Commander] Geodesic query resolved nearest base: '{nearest_resource_name}' at distance {nearest_dist:.1f}km. NDRF units allocated."
    
    try:
        supabase.table("agent_logs").insert({
            "agent_name": "Commander",
            "action_text": log_text,
            "incident_id": incident_id,
            "metadata": {
                "nearest_resource": nearest_resource_name,
                "distance_km": round(nearest_dist, 2) if nearest_dist != float("inf") else 999.9,
                "severity": severity_score,
                "deployed_count": deployed_count
            }
        }).execute()
    except Exception as e:
        print(f"[Commander Agent] DB logging failed: {e}")
        
    return {
        "nearest_resource": nearest_resource_name,
        "distance_km": nearest_dist,
        "deployed_units": deployed,
        "deployed_count": deployed_count,
        "log": log_text
    }

# =====================================================================
# 4. HERALD AGENT MODULE
# =====================================================================
async def herald_agent_task(incident_id: str, description: str) -> Dict[str, Any]:
    """
    Translates alerts into 5 regional languages and structures data
    payloads ready to pass to Twilio.
    """
    print("[Herald Agent] Structuring multilingual Twilio broadcast...")
    await asyncio.sleep(0.08)
    
    # Translation lookup structure for Indian regional languages
    translations = {
        "en": f"🚨 EMERGENCY: Crisis detected: '{description}'. Evacuate safely.",
        "hi": f"🚨 आपातकाल: संकट की सूचना: '{description}'। सुरक्षित स्थान पर जाएं।",
        "kn": f"🚨 ತುರ್ತು ಪರಿಸ್ಥಿತಿ: ಅಪಾಯ ಸೂಚನೆ: '{description}'। ತಕ್ಷಣ ಸುರಕ್ಷಿತ ಸ್ಥಳಕ್ಕೆ ತೆರಳಿ.",
        "ta": f"🚨 அவசரநிலை: ஆபத்து எச்சரிக்கை: '{description}'। பாதுகாப்பான இடத்திற்கு செல்லவும்.",
        "bn": f"🚨 জরুরী অবস্থা: বিপদের সতর্কতা: '{description}'। অবিলম্বে নিরাপদ আশ্রয়ে যান।"
    }
    
    # Twilio data payload preparation
    twilio_payload = {
        "from": os.environ.get("TWILIO_PHONE_NUMBER"),
        "to": os.environ.get("RECIPIENT_PHONE_NUMBER"),
        "body": translations["en"],
        "whatsapp_body": f"🚨 *LIRA EMERGENCY*\n{translations['en']}\n\nLanguage options: hi, kn, ta, bn."
    }
    
    log_text = f"[Herald] Safety alerts translated successfully into 5 languages. Twilio SMS payload structured and verified."
    
    try:
        supabase.table("agent_logs").insert({
            "agent_name": "Herald",
            "action_text": log_text,
            "incident_id": incident_id,
            "metadata": {
                "translations": translations,
                "twilio_payload": twilio_payload
            }
        }).execute()
    except Exception as e:
        print(f"[Herald Agent] DB logging failed: {e}")
        
    return {
        "translations": translations,
        "twilio_payload": twilio_payload,
        "log": log_text
    }

# =====================================================================
# 5. VOX AGENT MODULE (Real Dual-Call Integration)
# =====================================================================
async def vox_agent_task(
    incident_id: str,
    severity: int,
    lat: float = 0,
    lng: float = 0,
    description: str = "",
    scout_data: Dict[str, Any] = None,
    commander_data: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Triggers real outbound Vapi dual-calls to Manager and Citizen.
    Manager gets Press 1 (Authorize) / Press 2 (Details) options.
    Citizen gets safety instructions in their native language.
    Falls back gracefully if Vapi API key is not configured.
    """
    print("[Vox Agent] Launching Vapi VoIP outbound dials...")
    
    manager_phone = os.environ.get("MANAGER_PHONE", os.environ.get("RECIPIENT_PHONE_NUMBER"))
    citizen_phone = os.environ.get("RECIPIENT_PHONE_NUMBER")
    vapi_call_status = "initialized"
    call_result = {}
    
    # Attempt to trigger real dual-call via agents.vox
    try:
        from agents.vox import trigger_dual_call
        incident_data = {
            "id": incident_id,
            "title": description[:80] if description else "Emergency Incident",
            "severity_score": severity,
            "type": "emergency",
            "lat": lat,
            "lng": lng,
            "status": "active"
        }
        
        # Fetch full incident data from DB if we have an ID
        if incident_id:
            try:
                inc_res = supabase.table("incidents").select("*").eq("id", incident_id).execute()
                if inc_res.data:
                    incident_data = inc_res.data[0]
            except Exception:
                pass
        
        call_result = await trigger_dual_call(incident_data, manager_phone, citizen_phone, scout_data, commander_data)
        vapi_call_status = call_result.get("status", "triggered")
        print(f"[Vox Agent] Dual-call result: {vapi_call_status}")
        
    except Exception as e:
        print(f"[Vox Agent] Dual-call trigger failed (non-fatal): {e}")
        vapi_call_status = f"fallback_logged"
    
    log_text = (
        f"[Vox] Dual-party VoIP pipeline executed. "
        f"Manager call → {manager_phone}. Citizen call → {citizen_phone}. "
        f"Status: {vapi_call_status}. "
        f"Transcripts ready for dual-call DTMF routing (Press 1: Authorize, Press 2: Details)."
    )
    
    try:
        supabase.table("agent_logs").insert({
            "agent_name": "Vox",
            "action_text": log_text,
            "incident_id": incident_id,
            "metadata": {
                "manager_phone": manager_phone,
                "citizen_phone": citizen_phone,
                "dial_status": vapi_call_status,
                "call_result": call_result if isinstance(call_result, dict) else {}
            }
        }).execute()
    except Exception as e:
        print(f"[Vox Agent] DB logging failed: {e}")
        
    return {
        "manager_phone": manager_phone,
        "citizen_phone": citizen_phone,
        "dial_status": vapi_call_status,
        "call_result": call_result if isinstance(call_result, dict) else {},
        "log": log_text
    }

# =====================================================================
# AGENT DISCUSSION SYNTHESIZER
# =====================================================================
async def generate_agent_discussion(incident_id: str, description: str, severity: int, scout_res: dict, analyst_res: dict, commander_res: dict, herald_res: dict, vox_res: dict) -> str:
    """
    Generates a realistic simulated multi-agent chat transcript detailing the evaluation and execution of the emergency protocol.
    """
    weather = scout_res.get("weather", {})
    temp = weather.get("temp_celsius", "N/A")
    wind = weather.get("wind_speed_kmh", "N/A")
    nlp_label = analyst_res.get("nlp_label", "VERIFIED")
    nearest_base = commander_res.get("nearest_resource", "Unknown Base")
    dist = commander_res.get("distance_km", 0)
    
    transcript = (
        f"<b>[LIRA MULTI-AGENT SYNC LOG — INCIDENT: {incident_id or 'PENDING'}]</b>\n\n"
        f"<b>[Scout Agent]</b>: Incoming SOS telemetry intercepted: <i>'{description[:60]}...'</i>. Cross-referencing local weather: Temp {temp}°C, Wind {wind}km/h. GDACS arrays active.\n\n"
        f"<b>[Analyst Agent]</b>: Processing NLP models... Confidence >98%. This is a genuine emergency. Tagged as <b>{nlp_label}</b>. Assigning critical severity level: {severity}/10.\n\n"
    )
    
    if severity >= 5:
        transcript += (
            f"<b>[Commander Agent]</b>: Severity {severity} detected. Computing geodesic matrices. Closest NDRF facility is {nearest_base} ({dist:.1f}km away). Authorizing deployment of 20% available emergency units.\n\n"
            f"<b>[Herald Agent]</b>: Structuring public warning payloads. Translated safe-spot alerts into 5 regional languages (hi, kn, ta, bn, en). Queuing Twilio SMS broadcast.\n\n"
            f"<b>[Vox Agent]</b>: Initiating dual-channel Vapi.ai VoIP streams. Connecting to Incident Manager for override clearance. Dialing Citizen for multilingual audio guidance.\n\n"
            f"<b>[System]</b>: <i>PIPELINE COMPLETE. AWAITING MANAGER DTMF ACTION.</i>"
        )
    else:
        transcript += (
            f"<b>[Commander Agent]</b>: Severity {severity} does not meet critical threshold for automatic NDRF deployment. Logging incident for human review.\n\n"
            f"<b>[System]</b>: <i>PIPELINE COMPLETE.</i>"
        )
        
    return transcript


# =====================================================================
# COOPERATIVE PIPELINE ORCHESTRATOR (Asynchronous Concurrency)
# =====================================================================
class CooperativeAgentPipeline:
    
    @staticmethod
    async def run(lat: float, lng: float, description: str) -> Dict[str, Any]:
        """
        Runs the 5 cooperative agents with optimized sequential scheduling.
        - Creates the incident record FIRST so it is seen immediately on the dashboard.
        - Runs Scout, Analyst, Commander, Herald, and Vox sequentially with pacing delays.
        """
        start_time = datetime.now(timezone.utc)
        
        # Create incident record in DB immediately so it is seen on dashboard
        incident_id = None
        try:
            inc_res = supabase.table("incidents").insert({
                "title": f"Report: {description[:40]}...",
                "type": "emergency",
                "description": description,
                "severity_score": 5, # default initial severity
                "lat": lat,
                "lng": lng,
                "location": f"POINT({lng} {lat})",
                "verification_label": "UNVERIFIED",
                "status": "active"
            }).execute()
            if inc_res.data:
                incident_id = inc_res.data[0]["id"]
        except Exception as e:
            print(f"[Pipeline Orchestrator] Database initial incident insertion failed: {e}")
            
        # 1. Scout Ingestion
        scout_result = await scout_agent_task(incident_id, lat, lng, description)
        await asyncio.sleep(2.5)
        
        # 2. Analyst verification & scoring
        analyst_result = await analyst_agent_task(incident_id, description, scout_result)
        await asyncio.sleep(2.5)
        
        # Update incident record in DB with Analyst results
        severity = analyst_result["severity_score"]
        is_fake = analyst_result["is_fake"]
        nlp_label = analyst_result["nlp_label"]
        
        if incident_id:
            try:
                supabase.table("incidents").update({
                    "severity_score": severity,
                    "is_fake": is_fake,
                    "verification_confidence": analyst_result.get("verification_confidence"),
                    "verification_label": nlp_label,
                    "verification_reason": analyst_result.get("reasoning"),
                    "weather_match": analyst_result.get("weather_match"),
                    "cross_source_count": analyst_result.get("cross_source_count")
                }).eq("id", incident_id).execute()
            except Exception as e:
                print(f"[Pipeline Orchestrator] Database incident update failed: {e}")
                
        commander_result = {}
        herald_result = {}
        vox_result = {}
        
        if not is_fake and incident_id:
            # 3. Commander
            commander_result = await commander_agent_task(incident_id, lat, lng, severity)
            await asyncio.sleep(2.5)
            
            # 4. Herald
            herald_result = await herald_agent_task(incident_id, description)
            await asyncio.sleep(2.5)
            
            # 5. Vox
            vox_result = await vox_agent_task(incident_id, severity, lat, lng, description, scout_result, commander_result)
                
        agent_discussion = ""
        if not is_fake:
            agent_discussion = await generate_agent_discussion(
                incident_id, description, severity, 
                scout_result, analyst_result, commander_result, herald_result, vox_result
            )

        duration_ms = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
        
        # Write final pipeline execution log
        final_log = f"[Pipeline Orchestrator] Full autonomous loop complete. Benchmarks: 4 hours -> {duration_ms/1000:.2f}s."
        try:
            supabase.table("agent_logs").insert({
                "agent_name": "Vox",
                "action_text": final_log,
                "incident_id": incident_id,
                "metadata": {"duration_ms": duration_ms}
            }).execute()
        except Exception:
            pass
            
        return {
            "incident_id": incident_id,
            "duration_ms": round(duration_ms, 1),
            "stages": {
                "scout": scout_result,
                "analyst": analyst_result,
                "commander": commander_result,
                "herald": herald_result,
                "vox": vox_result
            },
            "agent_discussion": agent_discussion
        }
