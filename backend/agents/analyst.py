import os
import json
import httpx
from datetime import datetime, timezone
import google.generativeai as genai
from config.supabase_client import supabase

# Configure the Gemini Generative AI Client
api_key = os.getenv("GEMINI_API_KEY", "").strip()
if api_key:
    genai.configure(api_key=api_key)
else:
    print("[Analyst] Warning: GEMINI_API_KEY is not configured in the environment.")

# Helper to clean markdown JSON blocks from Gemini responses
def clean_json_response(text: str) -> str:
    cleaned = text.strip()
    # If the response is wrapped in markdown code fences, strip them
    if cleaned.startswith("```"):
        # Find the first newline after ``` to discard optional tag (e.g. ```json)
        first_newline = cleaned.find("\n")
        if first_newline != -1:
            cleaned = cleaned[first_newline:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
    return cleaned.strip()

# Main Analyst cycle/incident analysis function
async def analyze_incident(incident_id: str, citizen_text: str = None, lat: float = None, lng: float = None):
    print(f"[Analyst] Starting analysis for incident: {incident_id}")
    
    # 2. FAKE ALERT DETECTION PATH (For citizen reports)
    if citizen_text is not None:
        print(f"[Analyst] Workflow: Citizen Report Verification")
        weather_json = "{}"
        
        # a. Fetch current weather from OpenWeatherMap 2.5 endpoint
        owm_key = os.getenv("OPENWEATHERMAP_API_KEY", "").strip()
        if owm_key and lat is not None and lng is not None:
            try:
                url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lng}&appid={owm_key}&units=metric"
                async with httpx.AsyncClient() as client:
                    response = await client.get(url, timeout=10.0)
                    if response.status_code == 200:
                        weather_json = json.dumps(response.json())
                        print(f"[Analyst] Retrieved weather context successfully.")
                    else:
                        print(f"[Analyst] Weather fetch returned status: {response.status_code}")
            except Exception as e:
                print(f"[Analyst] OpenWeatherMap fetch failed: {e}")
                
        # b. Build Gemini prompt
        prompt = f"""A citizen at ({lat}, {lng}) reports: '{citizen_text}'
Current weather at this location: {weather_json}

Analyze if this report is consistent with actual conditions.
Respond ONLY in this exact JSON (no markdown, no backticks):
{{
  "is_fake": true or false,
  "fake_confidence": 0.0 to 1.0,
  "severity_score": 1 to 10,
  "reasoning": "step by step explanation in 2 sentences",
  "incident_type": "flood or earthquake or fire or cyclone or heatwave or other",
  "verification_confidence": 0.0 to 1.0,
  "verification_label": "VERIFIED or SUSPECTED_FAKE or UNVERIFIED",
  "verification_reason": "one sentence explaining the verification decision",
  "weather_match": true or false,
  "cross_source_count": 1 to 5
}}"""

        try:
            # c. Send prompt to Gemini 1.5 Flash
            model = genai.GenerativeModel("gemini-1.5-flash")
            gemini_res = model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(temperature=0.1)
            )
            
            raw_result = gemini_res.text
            cleaned_result = clean_json_response(raw_result)
            parsed_json = json.loads(cleaned_result)
            
            is_fake = bool(parsed_json.get("is_fake", False))
            fake_confidence = float(parsed_json.get("fake_confidence", 0.0))
            severity_score = int(parsed_json.get("severity_score", 5))
            reasoning = str(parsed_json.get("reasoning", ""))
            incident_type = str(parsed_json.get("incident_type", "other"))

            # --- NLP Verification fields ---
            # Use Gemini values if provided; fall back to inversion of fake_confidence
            raw_vc = parsed_json.get("verification_confidence")
            verification_confidence = float(raw_vc) if raw_vc is not None else round(1.0 - fake_confidence, 2)

            raw_vl = parsed_json.get("verification_label", "")
            if raw_vl in ("VERIFIED", "SUSPECTED_FAKE", "UNVERIFIED"):
                verification_label = raw_vl
            else:
                if verification_confidence >= 0.8:
                    verification_label = "VERIFIED"
                elif verification_confidence >= 0.5:
                    verification_label = "UNVERIFIED"
                else:
                    verification_label = "SUSPECTED_FAKE"

            verification_reason = str(
                parsed_json.get("verification_reason") or
                parsed_json.get("reasoning", "No reason provided.")
            )
            weather_match = bool(parsed_json.get("weather_match", weather_json != "{}"))
            cross_source_count = int(parsed_json.get("cross_source_count", 1))

            print(
                f"[Analyst] NLP Verification: {verification_label} "
                f"({verification_confidence:.0%}) | weather_match={weather_match} | "
                f"cross_source_count={cross_source_count}"
            )
            print(f"[Analyst] Gemini evaluation parsed: is_fake={is_fake}, confidence={fake_confidence:.0%}, severity={severity_score}/10")

            # d. Update incident details in Supabase
            supabase.table("incidents").update({
                "is_fake": is_fake,
                "fake_confidence": fake_confidence,
                "severity_score": severity_score,
                "reasoning_chain": reasoning,
                "type": incident_type,
                "verification_confidence": verification_confidence,
                "verification_label": verification_label,
                "verification_reason": verification_reason,
                "weather_match": weather_match,
                "cross_source_count": cross_source_count,
            }).eq("id", incident_id).execute()
            print(f"[Analyst] Incident {incident_id} successfully updated in Supabase.")
            
            # e. Log to agent_logs table
            log_text = (
                f"[Analyst] {verification_label} ({verification_confidence:.0%} confidence). "
                f"Fake probability: {fake_confidence:.0%}. {reasoning}"
            )
            supabase.table("agent_logs").insert({
                "agent_name": "Analyst",
                "action_text": log_text,
                "incident_id": incident_id,
                "metadata": {
                    **parsed_json,
                    "verification_confidence": verification_confidence,
                    "verification_label": verification_label,
                    "verification_reason": verification_reason,
                    "weather_match": weather_match,
                    "cross_source_count": cross_source_count,
                }
            }).execute()
            print(f"[Analyst] Telemetry written to agent_logs.")
            
            # Trigger Commander resource allocation if severity > 8 and it's NOT fake
            if severity_score > 8 and not is_fake:
                print(f"[Analyst] Critical event detected (severity: {severity_score}). Triggering Commander and Herald...")
                
                # Map incident type to resource needs
                needs_map = {
                    "flood": ["ndrf", "food", "shelter"],
                    "earthquake": ["ndrf", "medical", "shelter"],
                    "cyclone": ["ndrf", "shelter", "food"],
                    "fire": ["ndrf", "medical"],
                    "heatwave": ["medical", "food"]
                }
                needs = needs_map.get(incident_type.lower(), ["medical", "food"])
                
                from agents.commander import allocate_resources
                await allocate_resources(incident_id, severity_score, lat, lng, needs)
                
                # Trigger Herald safety instructions broadcast
                try:
                    from agents.herald import broadcast_safety_instructions
                    location_name = f"Coordinates ({lat}, {lng})"
                    await broadcast_safety_instructions(incident_id, incident_type, severity_score, location_name)
                except Exception as ex:
                    print(f"[Analyst] Herald trigger failed: {ex}")
                
        except Exception as e:
            print(f"[Analyst] Fake alert detection pipeline failed: {e}")
            
    # 3. SEVERITY SCORING PATH (For Scout-ingested incidents)
    else:
        print(f"[Analyst] Workflow: Scout Ingestion Severity Scoring")
        try:
            # Fetch incident details from Supabase
            incident_res = supabase.table("incidents").select("*").eq("id", incident_id).execute()
            if not incident_res.data:
                print(f"[Analyst] Error: Incident ID {incident_id} not found in Supabase.")
                return
                
            incident = incident_res.data[0]
            inc_type = incident.get("type", "other")
            lat = incident.get("lat")
            lng = incident.get("lng")
            description = incident.get("description", "")
            
            # Build Gemini prompt
            prompt = f"""Rate this disaster severity 1-10 and identify resource needs:
Type: {inc_type}, Location: {lat},{lng}, Description: {description}

Respond ONLY in this JSON (no markdown):
{{
  "severity_score": 1 to 10,
  "immediate_needs": ["medical", "food", "shelter", "ndrf"],
  "estimated_affected": 100,
  "reasoning": "one sentence",
  "verification_confidence": 0.0 to 1.0,
  "verification_label": "VERIFIED or UNVERIFIED",
  "verification_reason": "one sentence explaining data quality or confidence",
  "weather_match": true or false,
  "cross_source_count": 1 to 5
}}"""

            # Send prompt to Gemini 1.5 Flash
            model = genai.GenerativeModel("gemini-1.5-flash")
            gemini_res = model.generate_content(
                prompt,
                generation_config=genai.GenerationConfig(temperature=0.1)
            )
            
            raw_result = gemini_res.text
            cleaned_result = clean_json_response(raw_result)
            parsed_json = json.loads(cleaned_result)
            
            severity_score = int(parsed_json.get("severity_score", 5))
            immediate_needs = parsed_json.get("immediate_needs", [])
            estimated_affected = parsed_json.get("estimated_affected", 0)
            reasoning = str(parsed_json.get("reasoning", ""))

            # --- NLP Verification fields for scout-ingested incidents ---
            raw_vc = parsed_json.get("verification_confidence")
            verification_confidence = float(raw_vc) if raw_vc is not None else round(min(0.72 + severity_score * 0.02, 0.95), 2)

            raw_vl = parsed_json.get("verification_label", "")
            if raw_vl in ("VERIFIED", "SUSPECTED_FAKE", "UNVERIFIED"):
                verification_label = raw_vl
            else:
                verification_label = "VERIFIED" if verification_confidence >= 0.8 else "UNVERIFIED"

            verification_reason = str(
                parsed_json.get("verification_reason") or
                f"Scout-ingested {inc_type} event cross-referenced with severity model; {reasoning}"
            )
            weather_match = bool(parsed_json.get("weather_match", True))
            cross_source_count = int(parsed_json.get("cross_source_count", 2))

            print(
                f"[Analyst] NLP Verification: {verification_label} "
                f"({verification_confidence:.0%}) | weather_match={weather_match} | "
                f"sources={cross_source_count}"
            )
            print(f"[Analyst] Gemini evaluation parsed: severity={severity_score}/10, needs={immediate_needs}, estimated affected={estimated_affected}")

            # Format combined reasoning chain to save
            reasoning_chain = f"Reasoning: {reasoning}. Needs: {', '.join(immediate_needs)}. Est. Affected: {estimated_affected}."

            # Update incident details in Supabase
            supabase.table("incidents").update({
                "severity_score": severity_score,
                "reasoning_chain": reasoning_chain,
                "verification_confidence": verification_confidence,
                "verification_label": verification_label,
                "verification_reason": verification_reason,
                "weather_match": weather_match,
                "cross_source_count": cross_source_count,
            }).eq("id", incident_id).execute()
            print(f"[Analyst] Incident {incident_id} successfully updated in Supabase.")

            # Log to agent_logs table
            log_text = (
                f"[Analyst] {verification_label} ({verification_confidence:.0%} confidence). "
                f"Severity assessed as {severity_score}/10. {reasoning}"
            )
            supabase.table("agent_logs").insert({
                "agent_name": "Analyst",
                "action_text": log_text,
                "incident_id": incident_id,
                "metadata": {
                    **parsed_json,
                    "verification_confidence": verification_confidence,
                    "verification_label": verification_label,
                    "verification_reason": verification_reason,
                    "weather_match": weather_match,
                    "cross_source_count": cross_source_count,
                }
            }).execute()
            print(f"[Analyst] Telemetry written to agent_logs.")
            
            # Trigger Commander resource allocation if severity > 8
            if severity_score > 8:
                print(f"[Analyst] Critical event detected (severity: {severity_score}). Triggering Commander and Herald...")
                from agents.commander import allocate_resources
                await allocate_resources(incident_id, severity_score, lat, lng, immediate_needs)
                
                # Trigger Herald safety instructions broadcast
                try:
                    from agents.herald import broadcast_safety_instructions
                    location_name = f"Coordinates ({lat}, {lng})"
                    await broadcast_safety_instructions(incident_id, inc_type, severity_score, location_name)
                except Exception as ex:
                    print(f"[Analyst] Herald trigger failed: {ex}")
                
        except Exception as e:
            print(f"[Analyst] Severity scoring pipeline failed: {e}")
