import os
from math import radians, sin, cos, sqrt, atan2
from config.supabase_client import supabase

# 2. HAVERSINE DISTANCE CALCULATOR
def haversine(lat1, lon1, lat2, lon2):
    R = 6371  # Earth radius in kilometers
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    return R * c

# 1. MAIN RESOURCE ALLOCATION FUNCTION
async def allocate_resources(incident_id: str, severity_score: int, lat: float, lng: float, needs: list):
    print(f"[Commander] Allocating resources for incident {incident_id} (severity: {severity_score})")
    
    deployed_resources = {
        "ndrf": [],
        "medical": [],
        "food": [],
        "shelter": [],
        "ambulance": []
    }
    assigned_vols_count = 0
    
    # 3. DEPLOYMENT LOGIC - if severity >= 8
    if severity_score >= 8:
        print(f"[Commander] Severity score is high (>= 8). Searching for nearest resource nodes...")
        try:
            # Fetch all resource nodes from Supabase
            res = supabase.table("resources").select("*").execute()
            all_resources = res.data if res.data else []
            
            # Define minimum availability thresholds
            thresholds = {
                "ndrf": 0,
                "medical": 50,
                "food": 100,
                "shelter": 200,
                "ambulance": 0
            }
            
            for needed_type in needs:
                needed_type_lower = needed_type.lower()
                # Filter resources of the matching type with availability strictly above threshold
                eligible = [
                    r for r in all_resources
                    if r.get("type", "").lower() == needed_type_lower
                    and r.get("available", 0) > thresholds.get(needed_type_lower, 0)
                ]
                
                if not eligible:
                    print(f"[Commander] No eligible resource nodes found for type: {needed_type}")
                    continue
                    
                # Find the nearest eligible resource node using haversine distance
                nearest_resource = None
                min_distance = float("inf")
                
                for r in eligible:
                    dist = haversine(lat, lng, r.get("lat", 0.0), r.get("lng", 0.0))
                    if dist < min_distance:
                        min_distance = dist
                        nearest_resource = r
                        
                if nearest_resource:
                    r_id = nearest_resource.get("id")
                    r_name = nearest_resource.get("name", "Unknown Node")
                    current_avail = nearest_resource.get("available", 0)
                    
                    # Reduce available units by 20%
                    new_avail = int(current_avail * 0.8)
                    
                    # Update database state: set is_deployed to True and save new available capacity
                    supabase.table("resources").update({
                        "is_deployed": True,
                        "available": new_avail
                    }).eq("id", r_id).execute()
                    
                    deployed_resources[needed_type_lower].append(r_name)
                    print(f"[Commander] Deployed {needed_type_lower} from '{r_name}' (distance: {min_distance:.1f}km, capacity updated: {current_avail} -> {new_avail}).")
                    
        except Exception as e:
            print(f"[Commander] Resource deployment failed: {e}")
    else:
        print(f"[Commander] Severity score ({severity_score}) is below critical threshold (< 8). Skipping emergency resource node deployment.")
        
    # 4. VOLUNTEER ASSIGNMENT LOGIC (All emergencies, or prioritized by location)
    try:
        # Fetch available volunteers
        vol_res = supabase.table("volunteers").select("*").eq("is_available", True).execute()
        all_volunteers = vol_res.data if vol_res.data else []
        
        print(f"[Commander] Found {len(all_volunteers)} available volunteers. Evaluating proximity...")
        for vol in all_volunteers:
            vol_id = vol.get("id")
            vol_lat = vol.get("lat")
            vol_lng = vol.get("lng")
            vol_name = vol.get("name", "Unknown Volunteer")
            
            if vol_lat is not None and vol_lng is not None:
                # Check if volunteer is within 50km
                dist = haversine(lat, lng, vol_lat, vol_lng)
                if dist <= 50.0:
                    skills = vol.get("skills", [])
                    
                    # Assign a tasks based on skills list
                    task = f"Emergency Support at Incident {incident_id}"
                    if "medical" in skills:
                        task = f"Field Medical Assistance at Incident {incident_id}"
                    elif "first_aid" in skills:
                        task = f"First Aid & Triage Support at Incident {incident_id}"
                    elif "logistics" in skills:
                        task = f"Supply Coordination & Relief Distribution at Incident {incident_id}"
                    elif "driving" in skills:
                        task = f"Emergency Relief Transportation at Incident {incident_id}"
                    elif skills:
                        task = f"Field Coordination ({skills[0]}) at Incident {incident_id}"
                        
                    # Update volunteer assignment in Supabase
                    supabase.table("volunteers").update({
                        "assigned_task": task,
                        "is_available": False
                    }).eq("id", vol_id).execute()
                    
                    assigned_vols_count += 1
                    print(f"[Commander] Mobilized Volunteer '{vol_name}' (distance: {dist:.1f}km) for task: {task}.")
                    
    except Exception as e:
        print(f"[Commander] Volunteer mobilization failed: {e}")
        
    # 5. LOG DEPLOYMENT to agent_logs
    ndrf_str = ", ".join(deployed_resources["ndrf"]) if deployed_resources["ndrf"] else "0"
    med_str = ", ".join(deployed_resources["medical"]) if deployed_resources["medical"] else "0"
    food_str = ", ".join(deployed_resources["food"]) if deployed_resources["food"] else "0"
    
    log_text = f"[Commander] Deployed {ndrf_str} NDRF, {med_str} medical, {food_str} food, {assigned_vols_count} volunteers to {incident_id}"
    
    try:
        supabase.table("agent_logs").insert({
            "agent_name": "Commander",
            "action_text": log_text,
            "incident_id": incident_id,
            "metadata": {
                "deployed_resources": deployed_resources,
                "volunteers_count": assigned_vols_count
            }
        }).execute()
        print(f"[Commander] Telemetry log saved: '{log_text}'")
    except Exception as e:
        print(f"[Commander] Error writing execution logs to agent_logs: {e}")
        
    # 6. RETURN DEPLOYMENT SUMMARY
    summary = {
        "deployed_resources": deployed_resources,
        "volunteers_assigned_count": assigned_vols_count,
        "incident_id": incident_id,
        "log": log_text
    }
    return summary
