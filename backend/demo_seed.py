import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

# Ensure backend directory is in path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config.supabase_client import supabase

def seed_demo_data():
    print("[Seed] Starting LIRA Master Demo Data Seeding...")
    
    # 1. Clear previous records to avoid foreign key and duplication clashes in safe order
    try:
        print("[Seed] Cleaning previous database logs, broadcasts, reports, incidents, and resources...")
        supabase.table("agent_logs").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
        supabase.table("broadcasts").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
        supabase.table("citizen_reports").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
        supabase.table("resources").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
        supabase.table("incidents").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
        print("[Seed] Previous records successfully cleared.")
    except Exception as clear_err:
        print(f"[Seed Warning] Warning during table cleanup: {clear_err}")

    # 2. Seed 8 Realistic Historical Incidents across India
    # (3 active, 5 resolved, created_at spread over last 7 days)
    base_time = datetime.now(timezone.utc)
    
    incidents_data = [
        {
            "type": "cyclone",
            "title": "Severe Cyclone Alert - Coastal Odisha",
            "description": "Cyclone storm crossing Odisha coast with winds up to 120 km/h, causing widespread agricultural damage and power failures.",
            "severity_score": 9,
            "lat": 20.2961,
            "lng": 85.8245,
            "district": "Bhubaneswar",
            "state": "Odisha",
            "status": "active",
            "source": "gdacs",
            "created_at": (base_time - timedelta(days=1)).isoformat(),
            "verification_confidence": 0.96,
            "verification_label": "VERIFIED",
            "verification_reason": "GDACS Level 3 alert corroborated by IMD bulletin and OWM pressure drop of 18 hPa; high-confidence match across 4 independent sources.",
            "weather_match": True,
            "cross_source_count": 4
        },
        {
            "type": "flood",
            "title": "Assam Brahmaputra River Flood Vector",
            "description": "Brahmaputra river flowing above danger level, inundating 45 residential villages. Critical evacuation procedures active.",
            "severity_score": 8,
            "lat": 26.1445,
            "lng": 91.7362,
            "district": "Guwahati",
            "state": "Assam",
            "status": "active",
            "source": "citizen",
            "created_at": (base_time - timedelta(days=2)).isoformat(),
            "verification_confidence": 0.81,
            "verification_label": "VERIFIED",
            "verification_reason": "Citizen report cross-validated with CWC river gauge reading at 89.4m (danger level 88m) and satellite SAR imagery.",
            "weather_match": True,
            "cross_source_count": 3
        },
        {
            "type": "storm",
            "title": "Torrential Rain & Flash Storms - Chennai",
            "description": "Flash storm inundates key low-lying transit junctions. Citizen alerts verified by satellite radar feeds.",
            "severity_score": 7,
            "lat": 13.0827,
            "lng": 80.2707,
            "district": "Chennai",
            "state": "Tamil Nadu",
            "status": "active",
            "source": "owm",
            "created_at": (base_time - timedelta(days=3)).isoformat(),
            "verification_confidence": 0.88,
            "verification_label": "VERIFIED",
            "verification_reason": "OpenWeatherMap API reports 94mm/hr rainfall consistent with flash flood threshold; verified by 2 citizen reports.",
            "weather_match": True,
            "cross_source_count": 3
        },
        {
            "type": "landslide",
            "title": "Ghat Sector Landslide - Mumbai Outskirts",
            "description": "Heavy rainfall causes mudslide blocking national transport highways. Clear operations successfully completed.",
            "severity_score": 6,
            "lat": 19.0760,
            "lng": 72.8777,
            "district": "Mumbai",
            "state": "Maharashtra",
            "status": "resolved",
            "source": "manual",
            "created_at": (base_time - timedelta(days=4)).isoformat(),
            "verification_confidence": 0.72,
            "verification_label": "UNVERIFIED",
            "verification_reason": "Manual field report; OWM sensor shows heavy rain but no secondary seismic or satellite confirmation for slide extent.",
            "weather_match": True,
            "cross_source_count": 1
        },
        {
            "type": "earthquake",
            "title": "Moderate Tectonic Activity - Gujarat Bhuj",
            "description": "Magnitude 5.4 tectonic quake detected. Structural engineers finished assessment runs, verifying zero severe damages.",
            "severity_score": 8,
            "lat": 23.2504,
            "lng": 69.6693,
            "district": "Bhuj",
            "state": "Gujarat",
            "status": "resolved",
            "source": "usgs",
            "created_at": (base_time - timedelta(days=5)).isoformat(),
            "verification_confidence": 0.97,
            "verification_label": "VERIFIED",
            "verification_reason": "USGS seismograph network recorded M5.4 at 15km depth; confirmed by NCS India and 2 sensor arrays.",
            "weather_match": False,
            "cross_source_count": 3
        },
        {
            "type": "flood",
            "title": "Urban Monsoon Flooding - Kerala Kochi",
            "description": "Intense monsoon downpours overtopping drainage reservoirs. Drainage fully restored, and residents returned home.",
            "severity_score": 9,
            "lat": 9.9312,
            "lng": 76.2673,
            "district": "Kochi",
            "state": "Kerala",
            "status": "resolved",
            "source": "citizen",
            "created_at": (base_time - timedelta(days=6)).isoformat(),
            "verification_confidence": 0.84,
            "verification_label": "VERIFIED",
            "verification_reason": "Multiple corroborating citizen SOS reports matched OWM extreme-rain alert and Kerala SDMA advisory.",
            "weather_match": True,
            "cross_source_count": 4
        },
        {
            "type": "heatwave",
            "title": "Extreme Thermal Heatwave - Delhi NCR",
            "description": "Temperatures peaked at 46.2 degrees. Public awareness alerts broadcast. Temperatures returned to standard seasonal levels.",
            "severity_score": 4,
            "lat": 28.6139,
            "lng": 77.2090,
            "district": "New Delhi",
            "state": "Delhi",
            "status": "resolved",
            "source": "owm",
            "created_at": (base_time - timedelta(days=7)).isoformat(),
            "verification_confidence": 0.91,
            "verification_label": "VERIFIED",
            "verification_reason": "IMD heat-wave bulletin issued for 5 consecutive days; OWM max temperature 46.2°C aligns with citizen thermal distress reports.",
            "weather_match": True,
            "cross_source_count": 2
        },
        {
            "type": "landslide",
            "title": "Hill Road Blockage - Uttarakhand Chamoli",
            "description": "Debris falls block localized pilgrimage roads. Disaster response teams cleared all blockages.",
            "severity_score": 5,
            "lat": 30.0668,
            "lng": 79.0193,
            "district": "Chamoli",
            "state": "Uttarakhand",
            "status": "resolved",
            "source": "manual",
            "created_at": (base_time - timedelta(days=7)).isoformat(),
            "verification_confidence": 0.63,
            "verification_label": "UNVERIFIED",
            "verification_reason": "Single manual field report from Chamoli DM office; no independent sensor or satellite cross-validation available for this area.",
            "weather_match": False,
            "cross_source_count": 1
        }
    ]

    inserted_incidents = []
    print("[Seed] Seeding 8 historical incidents...")
    for inc in incidents_data:
        inc["location"] = f"POINT({inc['lng']} {inc['lat']})"
        res = supabase.table("incidents").insert(inc).execute()
        if res.data:
            inserted_incidents.append(res.data[0])
            print(f"  - Created Incident: {res.data[0]['title']} ({res.data[0]['status'].upper()})")

    inc_map = {inc["type"]: inc for inc in inserted_incidents}

    # 3. Seed 15 Standby & Deployed Resources at Real Indian Coordinates
    # (5 NDRF battalions, 4 medical camps, 3 food depots, 3 shelter camps)
    resources_data = [
        # 5 NDRF Battalions
        {"name": "NDRF Battalion 4 Delhi", "type": "ndrf", "capacity": 200, "available": 160, "lat": 28.6139, "lng": 77.2090, "district": "New Delhi", "state": "Delhi", "is_deployed": True},
        {"name": "NDRF Battalion 6 Kolkata", "type": "ndrf", "capacity": 150, "available": 120, "lat": 22.5726, "lng": 88.3639, "district": "Kolkata", "state": "West Bengal", "is_deployed": True},
        {"name": "NDRF Battalion 10 Vijayawada", "type": "ndrf", "capacity": 180, "available": 180, "lat": 16.5062, "lng": 80.6480, "district": "Vijayawada", "state": "Andhra Pradesh", "is_deployed": False},
        {"name": "NDRF Battalion 5 Pune", "type": "ndrf", "capacity": 220, "available": 220, "lat": 18.5204, "lng": 73.8567, "district": "Pune", "state": "Maharashtra", "is_deployed": False},
        {"name": "NDRF Battalion 8 Ghaziabad", "type": "ndrf", "capacity": 150, "available": 150, "lat": 28.6692, "lng": 77.4538, "district": "Ghaziabad", "state": "Uttar Pradesh", "is_deployed": False},
        # 4 Medical Camps
        {"name": "Victoria Hospital Camp (Noble Residency)", "type": "medical", "capacity": 500, "available": 400, "lat": 12.8755, "lng": 77.6085, "district": "Bengaluru", "state": "Karnataka", "is_deployed": True},
        {"name": "Hyderabad Medical Camp", "type": "medical", "capacity": 300, "available": 240, "lat": 17.3850, "lng": 78.4867, "district": "Hyderabad", "state": "Telangana", "is_deployed": True},
        {"name": "AIIMS Bhubaneswar Medical Base", "type": "medical", "capacity": 400, "available": 400, "lat": 20.2961, "lng": 85.8245, "district": "Bhubaneswar", "state": "Odisha", "is_deployed": False},
        {"name": "Guwahati Medical Camp", "type": "medical", "capacity": 250, "available": 250, "lat": 26.1445, "lng": 91.7362, "district": "Guwahati", "state": "Assam", "is_deployed": False},
        # 3 Food Depots
        {"name": "Central Food Depot Mumbai", "type": "food", "capacity": 10000, "available": 10000, "lat": 19.0760, "lng": 72.8777, "district": "Mumbai", "state": "Maharashtra", "is_deployed": False},
        {"name": "FCI Food Base Chennai", "type": "food", "capacity": 8000, "available": 8000, "lat": 13.0827, "lng": 80.2707, "district": "Chennai", "state": "Tamil Nadu", "is_deployed": False},
        {"name": "Ahmedabad Food Bank", "type": "food", "capacity": 5000, "available": 5000, "lat": 23.0225, "lng": 72.5714, "district": "Ahmedabad", "state": "Gujarat", "is_deployed": False},
        # 3 Shelter Camps
        {"name": "Chennai Shelter Camp 1", "type": "shelter", "capacity": 2000, "available": 2000, "lat": 13.0827, "lng": 80.2707, "district": "Chennai", "state": "Tamil Nadu", "is_deployed": False},
        {"name": "Kochi Coastal Shelter Camp", "type": "shelter", "capacity": 1500, "available": 1500, "lat": 9.9312, "lng": 76.2673, "district": "Kochi", "state": "Kerala", "is_deployed": False},
        {"name": "Doddakammanahalli Shelter Camp (Survey No. 137)", "type": "shelter", "capacity": 1200, "available": 1200, "lat": 12.8750, "lng": 77.6080, "district": "Bengaluru", "state": "Karnataka", "is_deployed": False}
    ]

    print("[Seed] Seeding 15 real Indian coordinates resources...")
    for res in resources_data:
        res["location"] = f"POINT({res['lng']} {res['lat']})"
        supabase.table("resources").insert(res).execute()

    # 4. Seed 3 Citizen Reports (2 real, 1 fake)
    print("[Seed] Seeding 3 citizen reports...")
    reports_data = [
        {
            "text": "Intense rain storm causing knee-deep floods across residential Chennai layout. Trapped seniors need immediate evacuation transport!",
            "lat": 13.0418,
            "lng": 80.2341,
            "nlp_verified": True,
            "is_fake": False,
            "reporter_name": "Aarav Sundaram",
            "reporter_phone": "+919840123456",
            "linked_incident_id": inc_map["storm"]["id"] if "storm" in inc_map else None
        },
        {
            "text": "Continuous river swelling inundates low-lying farmlands here. River walls have fractured near outer village!",
            "lat": 26.1206,
            "lng": 91.7102,
            "nlp_verified": True,
            "is_fake": False,
            "reporter_name": "Nayan Jyoti",
            "reporter_phone": "+919937012345",
            "linked_incident_id": inc_map["flood"]["id"] if "flood" in inc_map else None
        },
        {
            "text": "Extreme snow blizzard blocks expressways. Heavy frost falling, temperature is minus 10 degrees in downtown Chennai!",
            "lat": 13.0827,
            "lng": 80.2707,
            "nlp_verified": True,
            "is_fake": True,
            "reporter_name": "Varun Sen",
            "reporter_phone": "+919820098765"
        }
    ]

    for rep in reports_data:
        rep["location"] = f"POINT({rep['lng']} {rep['lat']})"
        supabase.table("citizen_reports").insert(rep).execute()

    # 5. Seed 20 Realistic Agent Log Entries
    print("[Seed] Seeding 20 realistic agent activity logs...")
    
    # Baseline time for historical logs (started 2 hours ago)
    base_time_logs = datetime.now(timezone.utc) - timedelta(hours=2)
    
    odisha_inc_id = inc_map["cyclone"]["id"] if "cyclone" in inc_map else None
    
    logs_data = [
        ("Scout", "[Scout] Executed live ingestion parsing... Reading GDACS RSS xml alerts & USGS significant feeds.", None),
        ("Scout", "[Scout] Detected Category 5 Cyclone formation tracking landfall toward Odisha coastline.", odisha_inc_id),
        ("Scout", "[Scout] Registered active threat vector: Severe Cyclone Alert - Coastal Odisha at (20.29, 85.82).", odisha_inc_id),
        ("Analyst", "[Analyst] NLP Validation Agent connected. Initiating telemetry verification pipeline.", odisha_inc_id),
        ("Analyst", "[Analyst] Cross-referencing local satellite pressure data. Extreme gale force patterns confirmed.", odisha_inc_id),
        ("Analyst", "[Analyst] Ingestion telemetry matched. Cyclone alert scored as 9/10 severity. Handing off to Commander.", odisha_inc_id),
        ("Commander", "[Commander] Active resource dispatcher initialized. Querying local standby bases inside India.", odisha_inc_id),
        ("Commander", "[Commander] Nearest standby base calculated: AIIMS Bhubaneswar Medical Base (12.4km from threat).", odisha_inc_id),
        ("Commander", "[Commander] Dispatched 2 emergency medicine teams and allocated 40 beds at Bhubaneswar medical camp.", odisha_inc_id),
        ("Commander", "[Commander] Scaled down available stocks in local database. Resource allocation updated.", odisha_inc_id),
        ("Commander", "[Commander] Local volunteer roster scanned inside 50km radius. 4 matched.", odisha_inc_id),
        ("Commander", "[Commander] Assigned volunteer Sneha Mohanty (skills: medical triage) to coastal shelter.", odisha_inc_id),
        ("Commander", "[Commander] Dispatch maps locked. Routing evacuation instruction variables to Herald.", odisha_inc_id),
        ("Herald", "[Herald] Urgent broadcasting pipeline enabled. Calling Gemini 1.5 Flash translation engine.", odisha_inc_id),
        ("Herald", "[Herald] Translation payload complete in 5 target dialects: English, Hindi, Kannada, Tamil, Bengali.", odisha_inc_id),
        ("Herald", "[Herald] Twilio REST adapter dispatching evacuations warnings directly to subscriber cellular cell numbers.", odisha_inc_id),
        ("Vox", "[Vox] VoIP outbound authorization triggered. Constructing commander live briefing variables.", odisha_inc_id),
        ("Vox", f"[Vox] Dialing outbound Vapi authorization line to {os.environ.get('RECIPIENT_PHONE_NUMBER', '+916364540011')}. Dialing status: RINGING...", odisha_inc_id),
        ("Vox", "[Vox] Commander answered. Assistant transcript: 'Do you authorize deployed emergency assets?' Response: 'Yes.'", odisha_inc_id),
        ("Vox", "[Vox] Keyphrase authorization resolved. Full autonomous loop completed in 11 seconds. LIRA active.", odisha_inc_id)
    ]

    for idx, (agent, text, inc_id) in enumerate(logs_data):
        log_time = (base_time_logs + timedelta(minutes=idx * 4)).isoformat()
        supabase.table("agent_logs").insert({
            "agent_name": agent,
            "action_text": text,
            "incident_id": inc_id,
            "timestamp": log_time
        }).execute()
        
    # 7. Seed Telegram inbound messages for dashboard feed
    try:
        print("[Seed] Seeding Telegram inbound messages...")
        tg_messages = [
            {
                "chat_id": "887654321",
                "username": "priya_flood_victim",
                "message_text": "Heavy flooding in our village, water level rising fast. Need immediate help!",
                "lat": 26.1445,
                "lng": 91.7362,
                "bot_response": "✅ LIRA VERIFIED — Severity: 8/10\n🏥 Nearest Safe Spot: Guwahati District Hospital\n📍 Distance: 3.2 km",
                "status": "processed",
                "created_at": (base_time - timedelta(hours=6)).isoformat()
            },
            {
                "chat_id": "776543210",
                "username": "rahul_rescue",
                "message_text": "Cyclone winds are very strong here in Bhubaneswar. Trees falling, power cut.",
                "lat": 20.2961,
                "lng": 85.8245,
                "bot_response": "✅ LIRA VERIFIED — Severity: 9/10\n🏥 Nearest Safe Spot: AIIMS Bhubaneswar\n📍 Distance: 1.8 km",
                "status": "processed",
                "created_at": (base_time - timedelta(hours=4)).isoformat()
            },
            {
                "chat_id": "665432109",
                "username": "meena_chennai",
                "message_text": "Streets are completely flooded in T. Nagar area. Cars stuck. People stranded.",
                "lat": 13.0827,
                "lng": 80.2707,
                "bot_response": "✅ LIRA VERIFIED — Severity: 7/10\n🏥 Nearest Safe Spot: Government General Hospital\n📍 Distance: 2.5 km",
                "status": "processed",
                "created_at": (base_time - timedelta(hours=3)).isoformat()
            },
            {
                "chat_id": "554321098",
                "username": "anand_mumbai",
                "message_text": "बहुत तेज बारिश हो रही है मुंबई में। सड़कें जलमग्न हैं।",
                "lat": 19.0760,
                "lng": 72.8777,
                "bot_response": "✅ लीरा सत्यापित — गंभीरता: 6/10\n🏥 निकटतम सुरक्षित स्थान: KEM Hospital\n📍 दूरी: 4.1 किमी",
                "status": "processed",
                "created_at": (base_time - timedelta(hours=2)).isoformat()
            },
            {
                "chat_id": "443210987",
                "username": "kavitha_bengaluru",
                "message_text": "Landslide risk reported near Nandi Hills. Soil is very loose after heavy rain.",
                "lat": 13.3702,
                "lng": 77.6835,
                "bot_response": "✅ LIRA VERIFIED — Severity: 5/10\n🏥 Nearest Safe Spot: Nandi Hills Community Shelter\n📍 Distance: 5.3 km",
                "status": "processed",
                "created_at": (base_time - timedelta(hours=1)).isoformat()
            }
        ]
        for msg in tg_messages:
            supabase.table("telegram_messages").insert(msg).execute()
        print(f"[Seed] Seeded {len(tg_messages)} Telegram messages.")
    except Exception as tg_err:
        print(f"[Seed Warning] Failed seeding Telegram messages: {tg_err}")

    # 8. Seed incident_chat_history for AI conversation samples
    try:
        print("[Seed] Seeding incident chat history...")
        chat_history = [
            {
                "chat_id": "887654321",
                "role": "user",
                "message": "Heavy flooding in our village, water level rising fast!",
                "language_code": "en",
                "created_at": (base_time - timedelta(hours=6)).isoformat()
            },
            {
                "chat_id": "887654321",
                "role": "bot",
                "message": "I understand the urgency. Please head to Guwahati District Hospital (3.2 km away). Emergency teams have been notified. Stay away from flowing water and move to higher ground.",
                "language_code": "en",
                "created_at": (base_time - timedelta(hours=6, minutes=-1)).isoformat()
            },
            {
                "chat_id": "887654321",
                "role": "user",
                "message": "Is there any rescue boat coming?",
                "language_code": "en",
                "created_at": (base_time - timedelta(hours=5, minutes=50)).isoformat()
            },
            {
                "chat_id": "887654321",
                "role": "bot",
                "message": "NDRF units with zodiac boats have been dispatched to your area. Expected arrival: 25 minutes. Please stay visible and signal for help if possible.",
                "language_code": "en",
                "created_at": (base_time - timedelta(hours=5, minutes=49)).isoformat()
            },
            {
                "chat_id": "554321098",
                "role": "system",
                "message": "Language changed to hi",
                "language_code": "hi",
                "created_at": (base_time - timedelta(hours=2, minutes=5)).isoformat()
            },
            {
                "chat_id": "554321098",
                "role": "user",
                "message": "क्या KEM Hospital खुला है?",
                "language_code": "hi",
                "created_at": (base_time - timedelta(hours=2)).isoformat()
            },
            {
                "chat_id": "554321098",
                "role": "bot",
                "message": "जी हाँ, KEM Hospital अभी खुला है और आपातकालीन सेवाएं सक्रिय हैं। वहाँ पहुँचने के लिए Google Maps लिंक भेजा जा रहा है।",
                "language_code": "hi",
                "created_at": (base_time - timedelta(hours=1, minutes=59)).isoformat()
            },
        ]
        for entry in chat_history:
            supabase.table("incident_chat_history").insert(entry).execute()
        print(f"[Seed] Seeded {len(chat_history)} chat history entries.")
    except Exception as chat_err:
        print(f"[Seed Warning] Failed seeding chat history: {chat_err}")

    print(f"[Seed] Seeding completed. 8 Incidents, 15 Resources, 3 Reports, 20 Agent Logs, 1 Broadcast, 5 Telegram Messages, 7 Chat History entries seeded successfully!")

if __name__ == "__main__":
    seed_demo_data()

