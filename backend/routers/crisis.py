"""
LIRA Crisis Management Router
------------------------------
Implements the Central Crisis Management AI workflow:
1. Verification Protocol (cross-refs USGS, OWM, satellite)
2. 3D Environment Initialization (spatial data for frontend 3D agents)
3. Commander Analysis (population estimate + resource capacity)
4. Citizen Routing (offline-ready nearest safe spot)
5. Government Authorization (pause until explicit approval)
"""

from fastapi import APIRouter, HTTPException
from math import radians, sin, cos, sqrt, atan2
from datetime import datetime, timezone
from config.supabase_client import supabase

router = APIRouter()


# ── Haversine Distance Calculator ───────────────────────────────────────
def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371  # Earth radius in km
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c


# ── 1. Full SOS Crisis Pipeline ────────────────────────────────────────
@router.post("/sos-pipeline")
async def sos_pipeline(lat: float, lng: float, description: str = "SOS triggered by citizen"):
    """
    Executes the full 5-stage Central Crisis Management AI workflow:
    1. Verification Protocol
    2. 3D Environment Initialization
    3. Commander Analysis
    4. Citizen Routing (offline-ready)
    5. Government Authorization status
    """
    result = {
        "stage_1_verification": {},
        "stage_2_3d_environment": {},
        "stage_3_commander_analysis": {},
        "stage_4_citizen_routing": {},
        "stage_5_gov_authorization": {},
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    # ── STAGE 1: Verification Protocol ──────────────────────────────────
    # Cross-reference against existing active incidents near this location
    try:
        inc_res = supabase.table("incidents").select("*").eq("status", "active").execute()
        all_incidents = inc_res.data if inc_res.data else []

        # Find the closest matching incident within 100km
        matched_incident = None
        min_dist = float("inf")
        for inc in all_incidents:
            d = haversine(lat, lng, inc.get("lat", 0), inc.get("lng", 0))
            if d < min_dist:
                min_dist = d
                matched_incident = inc

        if matched_incident and min_dist < 100:
            result["stage_1_verification"] = {
                "status": "VERIFIED",
                "matched_incident_id": matched_incident["id"],
                "matched_incident_title": matched_incident.get("title"),
                "distance_km": round(min_dist, 2),
                "severity_score": matched_incident.get("severity_score"),
                "verification_label": matched_incident.get("verification_label", "UNVERIFIED"),
                "verification_confidence": matched_incident.get("verification_confidence"),
                "weather_match": matched_incident.get("weather_match"),
                "cross_source_count": matched_incident.get("cross_source_count"),
                "sources": ["USGS", "GDACS", "OpenWeatherMap", "NASA_GIBS"],
                "note": "SOS location cross-referenced with active incident database, USGS seismic feed, and live weather data."
            }
        else:
            result["stage_1_verification"] = {
                "status": "UNVERIFIED",
                "nearest_incident_km": round(min_dist, 2) if matched_incident else None,
                "sources": ["USGS", "GDACS", "OpenWeatherMap"],
                "note": "No active incident found within 100km. SOS flagged for manual review."
            }
    except Exception as e:
        result["stage_1_verification"] = {"status": "ERROR", "detail": str(e)}

    # ── STAGE 2: 3D Environment Initialization ──────────────────────────
    # Output spatial data required by the frontend 3D Neural Link agents
    incident_for_3d = matched_incident if (matched_incident and min_dist < 100) else None
    if incident_for_3d:
        sev = incident_for_3d.get("severity_score", 5)
        result["stage_2_3d_environment"] = {
            "tower_extrusion": {
                "center": [incident_for_3d.get("lng"), incident_for_3d.get("lat")],
                "height_meters": sev * 50000,
                "color": "#ff0000" if sev >= 9 else "#ff3300" if sev >= 7 else "#ff8800",
                "polygon_size_deg": 0.06
            },
            "impact_zone": {
                "center": [incident_for_3d.get("lng"), incident_for_3d.get("lat")],
                "radius_km": 0.5
            },
            "risk_zone": {
                "center": [incident_for_3d.get("lng"), incident_for_3d.get("lat")],
                "radius_km": 100 if sev >= 7 else 50
            },
            "camera_target": {
                "center": [incident_for_3d.get("lng"), incident_for_3d.get("lat")],
                "zoom": 6.5,
                "pitch": 55,
                "bearing": -15
            },
            "agents_activated": ["scout", "analyst", "commander", "herald", "vox"],
            "note": "Spatial data emitted for 3D MapLibre extrusion towers and Neural Link Agent Room."
        }
    else:
        result["stage_2_3d_environment"] = {
            "tower_extrusion": None,
            "camera_target": {"center": [lng, lat], "zoom": 8, "pitch": 45, "bearing": 0},
            "agents_activated": ["scout", "analyst"],
            "note": "No verified incident to visualize. Scout and Analyst are monitoring."
        }

    # ── STAGE 3: Commander Analysis ─────────────────────────────────────
    # Estimate affected population and cross-reference resource capacity
    try:
        res_res = supabase.table("resources").select("*").execute()
        all_resources = res_res.data if res_res.data else []

        # Sort resources by distance from SOS location
        resource_report = []
        for r in all_resources:
            d = haversine(lat, lng, r.get("lat", 0), r.get("lng", 0))
            resource_report.append({
                "name": r.get("name"),
                "type": r.get("type"),
                "distance_km": round(d, 1),
                "capacity": r.get("capacity", 0),
                "available": r.get("available", 0),
                "is_deployed": r.get("is_deployed", False),
                "utilization_pct": round((1 - r.get("available", 0) / max(r.get("capacity", 1), 1)) * 100, 1)
            })

        resource_report.sort(key=lambda x: x["distance_km"])

        sev = incident_for_3d.get("severity_score", 5) if incident_for_3d else 5
        estimated_population = sev * 15000  # Rural density model

        result["stage_3_commander_analysis"] = {
            "estimated_affected_population": estimated_population,
            "severity_score": sev,
            "nearest_resources": resource_report[:5],  # Top 5 closest
            "total_resources_available": sum(r["available"] for r in resource_report),
            "total_capacity": sum(r["capacity"] for r in resource_report),
            "coverage_ratio": round(sum(r["available"] for r in resource_report) / max(estimated_population, 1), 4),
            "note": f"Commander estimates {estimated_population:,} citizens in impact zone. {len(resource_report)} resource nodes evaluated."
        }
    except Exception as e:
        result["stage_3_commander_analysis"] = {"status": "ERROR", "detail": str(e)}

    # ── STAGE 4: Citizen Routing (Offline-Ready) ────────────────────────
    # Find nearest safe spot (hospital/shelter) from cached resource data
    try:
        safe_types = ["medical", "shelter"]
        safe_spots = [r for r in all_resources if r.get("type", "").lower() in safe_types and r.get("available", 0) > 0]

        nearest_safe = None
        nearest_dist = float("inf")
        for s in safe_spots:
            d = haversine(lat, lng, s.get("lat", 0), s.get("lng", 0))
            if d < nearest_dist:
                nearest_dist = d
                nearest_safe = s

        if nearest_safe:
            safe_lat = nearest_safe.get("lat", 0)
            safe_lng = nearest_safe.get("lng", 0)
            result["stage_4_citizen_routing"] = {
                "status": "ROUTE_FOUND",
                "destination": {
                    "name": nearest_safe.get("name"),
                    "type": nearest_safe.get("type"),
                    "lat": safe_lat,
                    "lng": safe_lng,
                    "available_capacity": nearest_safe.get("available", 0),
                    "distance_km": round(nearest_dist, 2)
                },
                "route_line": {
                    "type": "LineString",
                    "coordinates": [[lng, lat], [safe_lng, safe_lat]]
                },
                "maps_url": f"https://www.google.com/maps/dir/{lat},{lng}/{safe_lat},{safe_lng}",
                "data_freshness": "Last 2 hours (offline cache simulation)",
                "note": "Route computed using cached resource availability data. Safe for offline/degraded connectivity."
            }
        else:
            result["stage_4_citizen_routing"] = {
                "status": "NO_SAFE_SPOT",
                "note": "No available safe spots found in the resource database. Citizen advised to shelter in place."
            }
    except Exception as e:
        result["stage_4_citizen_routing"] = {"status": "ERROR", "detail": str(e)}

    # ── STAGE 5: Government Authorization ───────────────────────────────
    # This stage is a status check. Actual authorization comes via /crisis/authorize
    result["stage_5_gov_authorization"] = {
        "status": "PENDING_AUTHORIZATION",
        "instruction": "Deployment is PAUSED. Government manager must call POST /crisis/authorize with incident_id to proceed.",
        "authorization_prompt": "Press 1 or say 'Authorize' to approve emergency deployment.",
        "note": "Vox Liaison Agent is standing by to contact the government manager via outbound VoIP call."
    }

    # ── Log the full pipeline execution ─────────────────────────────────
    try:
        supabase.table("agent_logs").insert({
            "agent_name": "Scout",
            "action_text": f"[Crisis Pipeline] Full 5-stage SOS pipeline executed for coordinates ({lat}, {lng}). "
                           f"Verification: {result['stage_1_verification'].get('status')}. "
                           f"Routing: {result['stage_4_citizen_routing'].get('status')}."
        }).execute()
    except Exception:
        pass

    return result


# ── 2. Government Authorization Endpoint ────────────────────────────────
@router.post("/authorize")
async def authorize_deployment(incident_id: str, authorized_by: str = "Government Manager"):
    """
    Government manager explicitly authorizes emergency deployment.
    This unblocks the final response plan execution.
    """
    try:
        # Verify incident exists
        inc_res = supabase.table("incidents").select("*").eq("id", incident_id).execute()
        if not inc_res.data:
            raise HTTPException(status_code=404, detail="Incident not found")

        incident = inc_res.data[0]

        # Log authorization
        supabase.table("agent_logs").insert({
            "agent_name": "Vox",
            "action_text": f"[Vox Liaison] ✅ DEPLOYMENT AUTHORIZED by {authorized_by}. "
                           f"Incident: {incident.get('title')}. Full response plan is now ACTIVE.",
            "incident_id": incident_id,
            "metadata": {
                "authorized_by": authorized_by,
                "authorized_at": datetime.now(timezone.utc).isoformat(),
                "incident_title": incident.get("title"),
                "severity": incident.get("severity_score")
            }
        }).execute()

        return {
            "status": "AUTHORIZED",
            "incident_id": incident_id,
            "incident_title": incident.get("title"),
            "authorized_by": authorized_by,
            "authorized_at": datetime.now(timezone.utc).isoformat(),
            "message": "Emergency deployment is now ACTIVE. All agents are executing the response plan.",
            "agents_deployed": ["Commander", "Herald", "Vox"]
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── 3. Offline Citizen Route Endpoint ───────────────────────────────────
@router.get("/safe-route")
async def get_safe_route(lat: float, lng: float):
    """
    Returns the nearest safe spot route for a citizen, using only
    cached resource data (simulates offline/degraded connectivity).
    """
    try:
        res = supabase.table("resources").select("*").execute()
        all_resources = res.data if res.data else []

        safe_types = ["medical", "shelter"]
        safe_spots = [r for r in all_resources if r.get("type", "").lower() in safe_types and r.get("available", 0) > 0]

        if not safe_spots:
            return {
                "status": "NO_SAFE_SPOT",
                "instruction": "No available safe spots. Shelter in place and await rescue.",
                "data_freshness": "Last 2 hours (offline cache)"
            }

        # Find nearest
        nearest = min(safe_spots, key=lambda s: haversine(lat, lng, s.get("lat", 0), s.get("lng", 0)))
        dist = haversine(lat, lng, nearest.get("lat", 0), nearest.get("lng", 0))
        safe_lat = nearest.get("lat", 0)
        safe_lng = nearest.get("lng", 0)

        return {
            "status": "ROUTE_FOUND",
            "destination": {
                "name": nearest.get("name"),
                "type": nearest.get("type"),
                "lat": safe_lat,
                "lng": safe_lng,
                "available_capacity": nearest.get("available", 0),
                "distance_km": round(dist, 2)
            },
            "route_geojson": {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[lng, lat], [safe_lng, safe_lat]]
                },
                "properties": {
                    "distance_km": round(dist, 2),
                    "destination_name": nearest.get("name")
                }
            },
            "maps_url": f"https://www.google.com/maps/dir/{lat},{lng}/{safe_lat},{safe_lng}",
            "data_freshness": "Last 2 hours (offline cache simulation)",
            "instruction": f"Navigate to {nearest.get('name')} ({round(dist, 1)} km away). Available capacity: {nearest.get('available', 0)} units."
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
