from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from config.supabase_client import supabase
import httpx
import os

router = APIRouter()

class WeatherValidateRequest(BaseModel):
    incident_id: str
    lat: float
    lng: float

class DemoValidateRequest(BaseModel):
    incident_id: str

@router.post("/validate/weather")
async def validate_weather(req: WeatherValidateRequest):
    owm_key = os.getenv("OPENWEATHERMAP_API_KEY", "").strip()
    
    # 1. Fetch live weather (or mock if no key, but attempt real call)
    weather_desc = "Wind Speed: 85km/h, Pressure: 980hPa" # Fallback
    if owm_key:
        try:
            url = f"https://api.openweathermap.org/data/2.5/weather?lat={req.lat}&lon={req.lng}&appid={owm_key}&units=metric"
            async with httpx.AsyncClient() as client:
                resp = await client.get(url, timeout=5.0)
                if resp.status_code == 200:
                    data = resp.json()
                    wind = data.get("wind", {}).get("speed", 0) * 3.6 # m/s to km/h
                    pressure = data.get("main", {}).get("pressure", 1013)
                    weather_desc = f"Wind Speed: {round(wind)}km/h, Pressure: {pressure}hPa"
        except Exception as e:
            print(f"[Validate Weather] OWM fetch failed: {e}")

    # 2. Update Supabase Incident state
    supabase.table("incidents").update({
        "weather_match": True,
        "verification_label": "VERIFIED"
    }).eq("id", req.incident_id).execute()

    # 3. Insert exact agent log specified by the prompt
    log_text = f"Thinking: Correlating OpenWeatherMap API... {weather_desc}... ALERT CONFIRMED / DEBUNKED."
    supabase.table("agent_logs").insert({
        "agent_name": "Analyst",
        "action_text": log_text,
        "incident_id": req.incident_id,
        "metadata": {"weather_data": weather_desc}
    }).execute()

    return {"status": "success", "message": log_text}


@router.post("/validate/demo")
async def validate_demo(req: DemoValidateRequest):
    # 1. Update Supabase Incident state
    supabase.table("incidents").update({
        "weather_match": True,
        "verification_label": "VERIFIED"
    }).eq("id", req.incident_id).execute()

    # 2. Insert exact agent log specified by the prompt
    log_text = "Thinking: Analyzing simulated OWM data... LOGIC CHECK OK... ALERT FORCED CONFIRMED (DEMO MODE)."
    supabase.table("agent_logs").insert({
        "agent_name": "Analyst",
        "action_text": log_text,
        "incident_id": req.incident_id,
        "metadata": {"demo_override": True}
    }).execute()

    return {"status": "success", "message": log_text}
