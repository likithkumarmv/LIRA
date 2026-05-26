import time
import os
import httpx
from fastapi import APIRouter

router = APIRouter()

# Caches format: {"timestamp": float, "data": dict}
_weather_cache = {"timestamp": 0.0, "data": None}
_disasters_cache = {"timestamp": 0.0, "data": None}

WEATHER_CACHE_DURATION = 10 * 60  # 10 minutes
DISASTERS_CACHE_DURATION = 5 * 60  # 5 minutes

@router.get("/weather")
async def get_weather():
    global _weather_cache
    now = time.time()
    if _weather_cache["data"] is not None and (now - _weather_cache["timestamp"]) < WEATHER_CACHE_DURATION:
        return _weather_cache["data"]

    # Read OWM_API_KEY from environment
    api_key = (
        os.environ.get("OPENWEATHER_API_KEY") or
        os.environ.get("OPENWEATHERMAP_API_KEY") or
        os.environ.get("NEXT_PUBLIC_OPENWEATHER_API_KEY") or
        os.environ.get("NEXT_PUBLIC_OWM_KEY") or
        ""
    ).strip()

    fallback = {
        "error": "unavailable",
        "temp": 32,
        "humidity": 74,
        "wind": 18,
        "description": "Partly Cloudy",
        "condition_id": 801,
        "main": {
            "temp": 32,
            "humidity": 74
        },
        "wind": {
            "speed": 5.0  # 5.0 m/s * 3.6 = 18 km/h
        },
        "weather": [
            {
                "id": 801,
                "description": "Partly Cloudy"
            }
        ]
    }

    if not api_key:
        return fallback

    try:
        url = f"https://api.openweathermap.org/data/2.5/weather?q=Chennai,IN&appid={api_key}&units=metric"
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, timeout=10.0)
            if resp.status_code == 200:
                data = resp.json()
                _weather_cache = {"timestamp": now, "data": data}
                return data
            else:
                return fallback
    except Exception:
        return fallback

@router.get("/india-disasters")
async def get_india_disasters():
    global _disasters_cache
    now = time.time()
    if _disasters_cache["data"] is not None and (now - _disasters_cache["timestamp"]) < DISASTERS_CACHE_DURATION:
        return _disasters_cache["data"]

    fallback = {
        "data": [
            {
                "fields": {
                    "name": "India Floods 2025",
                    "type": [{"name": "Flood"}],
                    "date": {"created": "2025-05-01T00:00:00Z"}
                }
            },
            {
                "fields": {
                    "name": "Cyclone Watch — Bay of Bengal",
                    "type": [{"name": "Cyclone"}],
                    "date": {"created": "2025-05-10T00:00:00Z"}
                }
            }
        ],
        "totalCount": 2
    }

    try:
        url = (
            "https://api.reliefweb.int/v1/disasters?appname=lira-hackathon"
            "&filter[operator]=AND"
            "&filter[conditions][0][field]=country.iso3"
            "&filter[conditions][0][value]=IND"
            "&filter[conditions][1][field]=status"
            "&filter[conditions][1][value]=current"
            "&limit=5"
            "&fields[include][]=name"
            "&fields[include][]=type"
            "&fields[include][]=date"
        )
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, timeout=10.0)
            if resp.status_code == 200:
                data = resp.json()
                _disasters_cache = {"timestamp": now, "data": data}
                return data
            else:
                return fallback
    except Exception:
        return fallback
