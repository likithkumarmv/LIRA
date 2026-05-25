import json
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any

from config.supabase_client import supabase

router = APIRouter()

# Helper: list of 20 districts with simplified polygon boxes (center lat/lng and offset degrees)
DISTRICTS = [
    {
        "name": "Assam (Guwahati)",
        "center": {"lat": 26.1445, "lng": 91.7362},
    },
    {
        "name": "Bihar (Patna)",
        "center": {"lat": 25.5941, "lng": 85.1376},
    },
    {
        "name": "West Bengal (Kolkata)",
        "center": {"lat": 22.5726, "lng": 88.3639},
    },
    {
        "name": "Kerala (Kochi)",
        "center": {"lat": 9.9312, "lng": 76.2673},
    },
    {
        "name": "Tamil Nadu (Chennai)",
        "center": {"lat": 13.0827, "lng": 80.2707},
    },
    {
        "name": "Maharashtra (Mumbai)",
        "center": {"lat": 19.0760, "lng": 72.8777},
    },
    {
        "name": "Uttar Pradesh (Lucknow)",
        "center": {"lat": 26.8467, "lng": 80.9462},
    },
    {
        "name": "Delhi",
        "center": {"lat": 28.7041, "lng": 77.1025},
    },
    {
        "name": "Gujarat (Ahmedabad)",
        "center": {"lat": 23.0225, "lng": 72.5714},
    },
    {
        "name": "Rajasthan (Jaipur)",
        "center": {"lat": 26.9124, "lng": 75.7873},
    },
    {
        "name": "Punjab (Amritsar)",
        "center": {"lat": 31.6340, "lng": 74.8723},
    },
    {
        "name": "Haryana (Gurgaon)",
        "center": {"lat": 28.4595, "lng": 77.0266},
    },
    {
        "name": "Odisha (Bhubaneswar)",
        "center": {"lat": 20.2961, "lng": 85.8245},
    },
    {
        "name": "Jharkhand (Ranchi)",
        "center": {"lat": 23.3441, "lng": 85.3096},
    },
    {
        "name": "Madhya Pradesh (Bhopal)",
        "center": {"lat": 23.2599, "lng": 77.4126},
    },
    {
        "name": "Karnataka (Bengaluru)",
        "center": {"lat": 12.9716, "lng": 77.5946},
    },
    {
        "name": "Andhra Pradesh (Visakhapatnam)",
        "center": {"lat": 17.6868, "lng": 83.2185},
    },
    {
        "name": "Uttarakhand (Dehradun)",
        "center": {"lat": 30.3165, "lng": 78.0322},
    },
    {
        "name": "Chhattisgarh (Raipur)",
        "center": {"lat": 21.2514, "lng": 81.6296},
    },
    {
        "name": "Tripura (Agartala)",
        "center": {"lat": 23.8315, "lng": 91.2868},
    },
]

OFFSET_DEG = 0.2  # approx 20km square around centre

def make_polygon(center: Dict[str, float]):
    lat, lng = center["lat"], center["lng"]
    return {
        "type": "Polygon",
        "coordinates": [[
            [lng - OFFSET_DEG, lat - OFFSET_DEG],
            [lng + OFFSET_DEG, lat - OFFSET_DEG],
            [lng + OFFSET_DEG, lat + OFFSET_DEG],
            [lng - OFFSET_DEG, lat + OFFSET_DEG],
            [lng - OFFSET_DEG, lat - OFFSET_DEG],
        ]]
    }

@router.get("/risk-zones")
async def get_risk_zones():
    """Return GeoJSON FeatureCollection with risk scores per district."""
    try:
        res = supabase.table("incidents").select("district,severity_score,type").execute()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    rows = res.data or []
    agg: Dict[str, Dict[str, Any]] = {}
    for row in rows:
        district = row.get("district")
        if not district:
            continue
        if district not in agg:
            agg[district] = {"count": 0, "severity_sum": 0, "type_counts": {}}
        agg[district]["count"] += 1
        agg[district]["severity_sum"] += row.get("severity_score", 0) or 0
        ev = row.get("type")
        if ev:
            agg[district]["type_counts"].setdefault(ev, 0)
            agg[district]["type_counts"][ev] += 1
    months_of_data = 7  # demo seed span; could be dynamic later
    features = []
    for d in DISTRICTS:
        name = d["name"]
        center = d["center"]
        count = agg.get(name, {}).get("count", 0)
        avg_sev = (agg.get(name, {}).get("severity_sum", 0) / count) if count else 0
        risk_score = (count * avg_sev) / months_of_data if months_of_data else 0
        top_event = None
        if count:
            type_counts = agg[name]["type_counts"]
            top_event = max(type_counts, key=type_counts.get) if type_counts else None
        feature = {
            "type": "Feature",
            "geometry": make_polygon(center),
            "properties": {
                "district": name,
                "risk_score": round(risk_score, 2),
                "incident_count": count,
                "top_event_type": top_event,
            },
        }
        features.append(feature)
    return {"type": "FeatureCollection", "features": features}

@router.get("/trends")
async def get_trends():
    """Provide analytics for the last 30 days using correct DB schema."""
    try:
        now = datetime.now(timezone.utc)
        thirty_days_ago = now - timedelta(days=30)
        
        # 1. Fetch incidents
        inc_res = supabase.table("incidents").select("created_at,severity_score,type").gte("created_at", thirty_days_ago.isoformat()).execute()
        incidents = inc_res.data or []
        
        incidents_per_day: Dict[str, int] = {}
        severity_distribution: Dict[int, int] = {i: 0 for i in range(1, 11)}
        event_type_counts: Dict[str, int] = {}
        
        for row in incidents:
            created = datetime.fromisoformat(row["created_at"].replace('Z', '+00:00'))
            day = created.strftime("%Y-%m-%d")
            incidents_per_day[day] = incidents_per_day.get(day, 0) + 1
            
            sev = row.get("severity_score")
            if isinstance(sev, int) and 1 <= sev <= 10:
                severity_distribution[sev] += 1
                
            ev = row.get("type")
            if ev:
                event_type_counts[ev] = event_type_counts.get(ev, 0) + 1
                
        # 2. Fetch tasks for response time calculation
        task_res = supabase.table("tasks").select("created_at,completed_at").execute()
        tasks = task_res.data or []
        response_times = []
        for task in tasks:
            created_str = task.get("created_at")
            completed_str = task.get("completed_at")
            if created_str and completed_str:
                c_dt = datetime.fromisoformat(created_str.replace('Z', '+00:00'))
                comp_dt = datetime.fromisoformat(completed_str.replace('Z', '+00:00'))
                diff = (comp_dt - c_dt).total_seconds() / 60
                response_times.append(int(diff))
                
        avg_response = round(sum(response_times) / len(response_times), 2) if response_times else 22.5  # fallback default response time
        
        # 3. Fetch resources for utilization calculation
        res_data = supabase.table("resources").select("is_deployed,capacity").execute()
        resources = res_data.data or []
        total_res_count = len(resources)
        deployed_res_count = sum(1 for r in resources if r.get("is_deployed"))
        
        utilization = round((deployed_res_count / total_res_count) * 100, 2) if total_res_count else 45.0
        
        return {
            "incidents_per_day": incidents_per_day,
            "severity_distribution": severity_distribution,
            "top_event_types": event_type_counts,
            "response_time_avg_minutes": avg_response,
            "resources_utilization_percent": utilization,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/heatmap-points")
async def get_heatmap_points():
    """Return all incident coordinates for heatmap rendering."""
    try:
        res = supabase.table("incidents").select("lat,lng").execute()
        rows = res.data or []
        points = [{"lat": r["lat"], "lng": r["lng"]} for r in rows if r.get("lat") is not None and r.get("lng") is not None]
        return points
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
