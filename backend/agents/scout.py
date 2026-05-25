import os
import httpx
import feedparser
from datetime import datetime, timedelta, timezone
from config.supabase_client import supabase

# Helper to verify duplicates in the last 24 hours
def is_duplicate(title: str, lat: float, lng: float) -> bool:
    try:
        # Calculate time threshold in UTC
        time_threshold = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()
        
        # Query supabase for existing incidents with matching title, lat, and lng
        response = supabase.table("incidents") \
            .select("id") \
            .eq("title", title) \
            .eq("lat", lat) \
            .eq("lng", lng) \
            .gte("created_at", time_threshold) \
            .execute()
            
        return len(response.data) > 0
    except Exception as e:
        print(f"[Scout] Error checking duplicates for '{title}': {e}")
        return False

# Insert incident helper
def insert_incident(data: dict):
    try:
        # Ensure location is a geography-compatible WKT format
        lat = data.get("lat")
        lng = data.get("lng")
        if lat is not None and lng is not None:
            data["location"] = f"POINT({lng} {lat})"
            
        response = supabase.table("incidents").insert(data).execute()
        return len(response.data) > 0
    except Exception as e:
        print(f"[Scout] Error inserting incident '{data.get('title')}': {e}")
        return False

# 1. Fetch and Parse GDACS RSS Feed
async def process_gdacs(client: httpx.AsyncClient) -> int:
    new_events_count = 0
    url = "https://www.gdacs.org/xml/rss.xml"
    try:
        response = await client.get(url, timeout=10.0)
        response.raise_for_status()
        
        # Parse XML feed
        feed = feedparser.parse(response.content)
        for entry in feed.entries:
            title = entry.get("title", "")
            summary = entry.get("summary", "")
            
            # Extract coordinates from georss:point or fallbacks
            lat, lng = None, None
            if "georss_point" in entry:
                try:
                    parts = entry["georss_point"].split()
                    if len(parts) == 2:
                        lat = float(parts[0])
                        lng = float(parts[1])
                except Exception:
                    pass
            
            # Map alert level to severity score
            alert_level = entry.get("gdacs_alertlevel", "").lower()
            if "red" in alert_level:
                severity = 9
            elif "orange" in alert_level:
                severity = 6
            elif "green" in alert_level:
                severity = 3
            else:
                severity = 4  # Default severity

            # Determine disaster type from title keywords
            title_lower = title.lower()
            if "earthquake" in title_lower or "quake" in title_lower:
                disaster_type = "earthquake"
            elif "flood" in title_lower:
                disaster_type = "flood"
            elif "cyclone" in title_lower or "typhoon" in title_lower or "hurricane" in title_lower or "tropical" in title_lower:
                disaster_type = "cyclone"
            elif "volcano" in title_lower or "eruption" in title_lower:
                disaster_type = "volcano"
            elif "fire" in title_lower or "wildfire" in title_lower:
                disaster_type = "wildfire"
            elif "storm" in title_lower:
                disaster_type = "storm"
            else:
                disaster_type = "extreme_weather"

            if lat is not None and lng is not None and title:
                # Perform Duplicate Check
                if not is_duplicate(title, lat, lng):
                    incident_data = {
                        "title": title,
                        "description": summary,
                        "lat": lat,
                        "lng": lng,
                        "severity_score": severity,
                        "type": disaster_type,
                        "source": "gdacs",
                        "status": "active"
                    }
                    if insert_incident(incident_data):
                        new_events_count += 1
                        
    except Exception as e:
        print(f"[Scout] GDACS Ingestion Error: {e}")
        
    return new_events_count

# 2. Fetch and Parse USGS Earthquakes Feed
async def process_usgs(client: httpx.AsyncClient) -> int:
    new_events_count = 0
    url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_week.geojson"
    try:
        response = await client.get(url, timeout=10.0)
        response.raise_for_status()
        
        data = response.json()
        features = data.get("features", [])
        for feature in features:
            properties = feature.get("properties", {})
            geometry = feature.get("geometry", {})
            coordinates = geometry.get("coordinates", [])
            
            if len(coordinates) >= 2:
                lng = float(coordinates[0])
                lat = float(coordinates[1])
                mag = properties.get("mag")
                place = properties.get("place", "Unknown Location")
                title = properties.get("title", f"Significant Earthquake at {place}")
                
                if mag is None:
                    continue
                
                # Map magnitude to severity score
                if mag > 7.0:
                    severity = 9
                elif mag > 6.0:
                    severity = 7
                elif mag > 5.0:
                    severity = 5
                else:
                    severity = 3
                
                # Perform Duplicate Check
                if not is_duplicate(title, lat, lng):
                    incident_data = {
                        "title": title,
                        "description": f"Significant earthquake detected near {place}. Magnitude: {mag}.",
                        "lat": lat,
                        "lng": lng,
                        "severity_score": severity,
                        "type": "earthquake",
                        "source": "usgs",
                        "status": "active"
                    }
                    if insert_incident(incident_data):
                        new_events_count += 1
                        
    except Exception as e:
        print(f"[Scout] USGS Ingestion Error: {e}")
        
    return new_events_count

# 3. Fetch and Parse OpenWeatherMap Current Weather (2.5)
async def process_owm(client: httpx.AsyncClient) -> int:
    new_events_count = 0
    key = os.environ.get("OPENWEATHERMAP_API_KEY", "").strip()
    if not key:
        print("[Scout] Skipping OWM: OPENWEATHERMAP_API_KEY is not configured.")
        return 0
        
    cities = [
        ("Delhi", 28.6139, 77.2090),
        ("Mumbai", 19.0760, 72.8777),
        ("Chennai", 13.0827, 80.2707),
        ("Kolkata", 22.5726, 88.3639),
        ("Bengaluru", 12.9716, 77.5946),
        ("Hyderabad", 17.3850, 78.4867),
        ("Bhubaneswar", 20.2961, 85.8245),
        ("Ahmedabad", 23.0225, 72.5714)
    ]
    
    for city_name, lat, lng in cities:
        url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lng}&appid={key}&units=metric"
        try:
            response = await client.get(url, timeout=10.0)
            response.raise_for_status()
            
            weather_data = response.json()
            weather_list = weather_data.get("weather", [])
            if not weather_list:
                continue
                
            main_condition = weather_list[0].get("main", "")
            desc = weather_list[0].get("description", "")
            wind = weather_data.get("wind", {})
            wind_speed = wind.get("speed", 0.0)  # in m/s
            main_metrics = weather_data.get("main", {})
            temp = main_metrics.get("temp", 0.0)
            
            trigger_incident = False
            severity = 1
            disaster_type = "extreme_weather"
            
            # Check custom thresholds
            if main_condition == "Thunderstorm":
                trigger_incident = True
                severity = 6
                disaster_type = "storm"
            elif main_condition == "Tornado":
                trigger_incident = True
                severity = 9
                disaster_type = "cyclone"
            elif main_condition == "Squall":
                trigger_incident = True
                severity = 7
                disaster_type = "storm"
            elif "extreme" in desc.lower():
                trigger_incident = True
                severity = 8
                disaster_type = "extreme_weather"
            elif wind_speed > 22.0:  # > 80 km/h (22.22 m/s)
                trigger_incident = True
                severity = 7
                disaster_type = "cyclone"
            elif temp > 45.0:
                trigger_incident = True
                severity = 5
                disaster_type = "heatwave"
                
            if trigger_incident:
                title = f"{city_name} Extreme Weather: {main_condition}"
                if not is_duplicate(title, lat, lng):
                    incident_data = {
                        "title": title,
                        "description": f"OWM reported {main_condition} ({desc}) in {city_name}. Temp: {temp}°C, Wind Speed: {wind_speed} m/s.",
                        "lat": lat,
                        "lng": lng,
                        "severity_score": severity,
                        "type": disaster_type,
                        "source": "owm",
                        "status": "active"
                    }
                    if insert_incident(incident_data):
                        new_events_count += 1
                        
        except Exception as e:
            print(f"[Scout] OWM Error for {city_name}: {e}")
            
    return new_events_count

# Main Scout cycle execution entrypoint
async def run_scout_cycle():
    print("[Scout] Starting scouting cycle...")
    total_ingested = 0
    
    async with httpx.AsyncClient() as client:
        # Ingest GDACS Events
        gdacs_count = await process_gdacs(client)
        total_ingested += gdacs_count
        
        # Ingest USGS Significant Earthquakes
        usgs_count = await process_usgs(client)
        total_ingested += usgs_count
        
        # Ingest OWM extreme weather events
        owm_count = await process_owm(client)
        total_ingested += owm_count
        
    print(f"[Scout] Ingested {total_ingested} new incidents in total.")
    
    # 5. Insert Log
    try:
        log_data = {
            "agent_name": "Scout",
            "action_text": f"[Scout] Cycle complete. Ingested {total_ingested} new events. Sources: GDACS ✓ USGS ✓ OWM ✓"
        }
        supabase.table("agent_logs").insert(log_data).execute()
        print("[Scout] Log successfully inserted into agent_logs.")
    except Exception as e:
        print(f"[Scout] Error writing execution logs to agent_logs: {e}")
