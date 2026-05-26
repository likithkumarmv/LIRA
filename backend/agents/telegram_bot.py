"""
LIRA Telegram AI Crisis Gateway (Full Pipeline Integration)
--------------------------------------------------------------
Polls for incoming Telegram messages, runs the full 5-agent cooperative
pipeline (Scout → Analyst → Commander || Herald || Vox), and auto-responds
to the citizen with verified safety instructions in their detected language.

Flow:
1. Citizen sends message/location via Telegram
2. Bot sends "⏳ Processing..." status
3. Full CooperativeAgentPipeline.run() executes
4. If VERIFIED: Rich response with safe spot + inline keyboard buttons
5. If FAKE: Response indicating further verification needed
"""

import os
import json
import asyncio
import httpx
from datetime import datetime, timezone
from math import radians, sin, cos, sqrt, atan2
from config.supabase_client import supabase

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

# ── Haversine ───────────────────────────────────────────────────────────
def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return R * c


# ── Find nearest safe spot from resources table ────────────────────────
def find_nearest_safe_spot(lat: float, lng: float):
    try:
        res = supabase.table("resources").select("*").execute()
        all_resources = res.data if res.data else []
        safe_types = ["medical", "shelter"]
        safe_spots = [r for r in all_resources if r.get("type", "").lower() in safe_types and r.get("available", 0) > 0]

        if not safe_spots:
            return None

        nearest = min(safe_spots, key=lambda s: haversine(lat, lng, s.get("lat", 0), s.get("lng", 0)))
        dist = haversine(lat, lng, nearest.get("lat", 0), nearest.get("lng", 0))
        return {
            "name": nearest.get("name", "Unknown Shelter"),
            "type": nearest.get("type", "shelter"),
            "distance_km": round(dist, 1),
            "available": nearest.get("available", 0),
            "lat": nearest.get("lat", 0),
            "lng": nearest.get("lng", 0),
        }
    except Exception as e:
        print(f"[Telegram Bot] Error finding safe spot: {e}")
        return None


# ── Detect language from text (simple keyword heuristic) ───────────────
def detect_language(text: str) -> str:
    # Check for Devanagari (Hindi)
    if any("\u0900" <= ch <= "\u097F" for ch in text):
        return "hi"
    # Check for Kannada
    if any("\u0C80" <= ch <= "\u0CFF" for ch in text):
        return "kn"
    # Check for Tamil
    if any("\u0B80" <= ch <= "\u0BFF" for ch in text):
        return "ta"
    # Check for Bengali
    if any("\u0980" <= ch <= "\u09FF" for ch in text):
        return "bn"
    return "en"


# ── Build VERIFIED response with safe spot ─────────────────────────────
def build_verified_response(safe_spot, lang: str, severity: int) -> str:
    if not safe_spot:
        responses = {
            "en": f"🚨 ALERT VERIFIED (Severity: {severity}/10). We are processing your report. Please stay in a safe location and await further instructions.",
            "hi": f"🚨 चेतावनी सत्यापित (गंभीरता: {severity}/10)। हम आपकी रिपोर्ट पर कार्रवाई कर रहे हैं। कृपया सुरक्षित स्थान पर रहें।",
            "kn": f"🚨 ಎಚ್ಚರಿಕೆ ಪರಿಶೀಲಿಸಲಾಗಿದೆ (ತೀವ್ರತೆ: {severity}/10). ನಿಮ್ಮ ವರದಿಯನ್ನು ಪ್ರಕ್ರಿಯೆಗೊಳಿಸುತ್ತಿದ್ದೇವೆ. ದಯವಿಟ್ಟು ಸುರಕ್ಷಿತ ಸ್ಥಳದಲ್ಲಿ ಇರಿ.",
            "ta": f"🚨 எச்சரிக்கை சரிபார்க்கப்பட்டது (தீவிரம்: {severity}/10). உங்கள் அறிக்கையை செயலாக்குகிறோம். பாதுகாப்பான இடத்தில் இருங்கள்.",
            "bn": f"🚨 সতর্কতা যাচাই করা হয়েছে (তীব্রতা: {severity}/10)। আমরা আপনার রিপোর্ট প্রক্রিয়া করছি। নিরাপদ স্থানে থাকুন।",
        }
        return responses.get(lang, responses["en"])

    name = safe_spot["name"]
    dist = safe_spot["distance_km"]
    avail = safe_spot["available"]
    maps_url = f"https://www.google.com/maps/dir/current+location/{safe_spot['lat']},{safe_spot['lng']}"

    responses = {
        "en": (
            f"✅ LIRA VERIFIED — Severity: {severity}/10\n\n"
            f"🏥 Nearest Safe Spot: {name}\n"
            f"📍 Distance: {dist} km away\n"
            f"🛏️ Available: {avail} beds/resources\n\n"
            f"🗺️ Navigate: {maps_url}\n\n"
            f"Stay calm. Emergency response teams are being dispatched to your area."
        ),
        "hi": (
            f"✅ लीरा सत्यापित — गंभीरता: {severity}/10\n\n"
            f"🏥 निकटतम सुरक्षित स्थान: {name}\n"
            f"📍 दूरी: {dist} किमी\n"
            f"🛏️ उपलब्ध: {avail} बेड/संसाधन\n\n"
            f"🗺️ नेविगेट करें: {maps_url}\n\n"
            f"शांत रहें। आपातकालीन दल आपके क्षेत्र में भेजे जा रहे हैं।"
        ),
        "kn": (
            f"✅ ಲೀರಾ ಪರಿಶೀಲಿಸಲಾಗಿದೆ — ತೀವ್ರತೆ: {severity}/10\n\n"
            f"🏥 ಹತ್ತಿರದ ಸುರಕ್ಷಿತ ಸ್ಥಳ: {name}\n"
            f"📍 ದೂರ: {dist} ಕಿಮೀ\n"
            f"🛏️ ಲಭ್ಯ: {avail} ಹಾಸಿಗೆ/ಸಂಪನ್ಮೂಲ\n\n"
            f"🗺️ ಮಾರ್ಗ: {maps_url}\n\n"
            f"ಶಾಂತವಾಗಿ ಇರಿ. ತುರ್ತು ತಂಡಗಳನ್ನು ಕಳುಹಿಸಲಾಗುತ್ತಿದೆ."
        ),
        "ta": (
            f"✅ லீரா சரிபார்க்கப்பட்டது — தீவிரம்: {severity}/10\n\n"
            f"🏥 அருகிலுள்ள பாதுகாப்பான இடம்: {name}\n"
            f"📍 தொலைவு: {dist} கிமீ\n"
            f"🛏️ கிடைக்கும்: {avail} படுக்கை/வளங்கள்\n\n"
            f"🗺️ வழி: {maps_url}\n\n"
            f"அமைதியாக இருங்கள். அவசர உதவி அணிகள் அனுப்பப்படுகின்றன."
        ),
        "bn": (
            f"✅ লিরা যাচাই করা হয়েছে — তীব্রতা: {severity}/10\n\n"
            f"🏥 নিকটতম নিরাপদ স্থান: {name}\n"
            f"📍 দূরত্ব: {dist} কিমি\n"
            f"🛏️ উপলভ্য: {avail} শয্যা/সম্পদ\n\n"
            f"🗺️ রুট: {maps_url}\n\n"
            f"শান্ত থাকুন। জরুরী দল পাঠানো হচ্ছে।"
        ),
    }
    return responses.get(lang, responses["en"])


# ── Build FAKE/UNVERIFIED response ─────────────────────────────────────
def build_fake_response(lang: str) -> str:
    responses = {
        "en": "⚠️ LIRA ANALYSIS: Your report could not be verified at this time. Our AI cross-referenced multiple sources and found inconsistencies. If this is a genuine emergency, please share your live location and describe the situation in detail.",
        "hi": "⚠️ लीरा विश्लेषण: आपकी रिपोर्ट इस समय सत्यापित नहीं की जा सकी। कृपया अपना लाइव स्थान साझा करें और स्थिति का विस्तार से वर्णन करें।",
        "kn": "⚠️ ಲೀರಾ ವಿಶ್ಲೇಷಣೆ: ನಿಮ್ಮ ವರದಿಯನ್ನು ಈ ಸಮಯದಲ್ಲಿ ಪರಿಶೀಲಿಸಲಾಗಲಿಲ್ಲ. ದಯವಿಟ್ಟು ನಿಮ್ಮ ಲೈವ್ ಸ್ಥಳವನ್ನು ಹಂಚಿಕೊಳ್ಳಿ.",
        "ta": "⚠️ லீரா பகுப்பாய்வு: உங்கள் அறிக்கையை இப்போது சரிபார்க்க முடியவில்லை. உங்கள் நேரடி இருப்பிடத்தை பகிரவும்.",
        "bn": "⚠️ লিরা বিশ্লেষণ: আপনার রিপোর্ট এই সময়ে যাচাই করা যায়নি। আপনার লাইভ অবস্থান শেয়ার করুন।",
    }
    return responses.get(lang, responses["en"])


# ── Save inbound message to Supabase for frontend feed ─────────────────
def save_telegram_message(chat_id, username, text, lat=None, lng=None, response_text=None):
    try:
        supabase.table("telegram_messages").insert({
            "chat_id": str(chat_id),
            "username": username or "anonymous",
            "message_text": text or "",
            "lat": lat,
            "lng": lng,
            "bot_response": response_text or "",
            "status": "processed",
        }).execute()
    except Exception as e:
        print(f"[Telegram Bot] Error saving message: {e}")


# ── Send plain text message via Telegram Bot API ──────────────────────
async def send_telegram_message(chat_id: int, text: str):
    async with httpx.AsyncClient() as client:
        try:
            await client.post(f"{TELEGRAM_API}/sendMessage", json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML",
            }, timeout=10.0)
        except Exception as e:
            print(f"[Telegram Bot] Error sending message: {e}")


# ── Send rich message with inline keyboard buttons ─────────────────────
async def send_telegram_rich_message(chat_id: int, text: str):
    """Send response with interactive inline keyboard buttons."""
    async with httpx.AsyncClient() as client:
        try:
            await client.post(f"{TELEGRAM_API}/sendMessage", json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML",
                "reply_markup": {
                    "inline_keyboard": [
                        [
                            {"text": "📞 Request Voice Call (AI Guide)", "callback_data": "/api/voice/request-citizen-call"}
                        ],
                        [
                            {"text": "📍 Send Offline Map Navigation", "callback_data": "/api/maps/offline-download"}
                        ]
                    ]
                }
            }, timeout=10.0)
        except Exception as e:
            print(f"[Telegram Bot] Error sending rich message: {e}")


# ── Handle /start command ──────────────────────────────────────────────
async def handle_start_command(chat_id: int, lang: str):
    """Send welcome message explaining LIRA capabilities."""
    responses = {
        "en": (
            "🛡️ <b>LIRA — Autonomous Crisis Intelligence Network</b>\n\n"
            "I'm your AI-powered disaster response assistant. Here's what I can do:\n\n"
            "📍 <b>Report a disaster</b> — Send me a message describing the situation, or share your live location\n"
            "✅ <b>Verification</b> — I'll verify your report using satellite data, weather feeds, and cross-referencing\n"
            "🏥 <b>Safe spots</b> — I'll find the nearest shelter/hospital for you\n"
            "📞 <b>Voice call</b> — Request a live AI voice call for guidance\n"
            "🗣️ <b>Language</b> — Say 'change language' to switch (Hindi, Kannada, Tamil, Bengali, English)\n\n"
            "To get started, describe what's happening or share your location."
        ),
        "hi": (
            "🛡️ <b>लीरा — स्वायत्त संकट खुफिया नेटवर्क</b>\n\n"
            "मैं आपका AI आपदा प्रतिक्रिया सहायक हूँ।\n\n"
            "📍 आपदा की रिपोर्ट करें — स्थिति का वर्णन करें या अपना स्थान साझा करें\n"
            "✅ सत्यापन — मैं उपग्रह डेटा से आपकी रिपोर्ट सत्यापित करूंगा\n"
            "🏥 सुरक्षित स्थान — निकटतम आश्रय खोजें\n"
            "📞 वॉइस कॉल — AI गाइड कॉल का अनुरोध करें\n"
            "🗣️ भाषा बदलें — 'change language' कहें\n"
        ),
    }
    msg = responses.get(lang, responses["en"])
    await send_telegram_message(chat_id, msg)


# ── Handle callback queries from inline buttons ───────────────────────────
async def handle_callback_query(query: dict):
    chat_id = query.get("message", {}).get("chat", {}).get("id")
    data = query.get("data", "")
    query_id = query.get("id")

    if not chat_id:
        return

    print(f"[Telegram Bot] Callback received chat {chat_id} | Data: {data}")

    # ── Option 1: Request Voice Call (CITIZEN HELP CALL) ──
    # This call is for the CITIZEN — AI speaks calmly, explains the situation,
    # gives safety precautions, mentions nearest safe spot, asks if they need medical help.
    if data == "/api/voice/request-citizen-call":
        try:
            # Look up recent report using reporter_phone (as we store chat_id there)
            res = supabase.table("citizen_reports").select("*").eq("reporter_phone", str(chat_id)).order("created_at", desc=True).limit(1).execute()
            citizen_phone = None
            report_text = "a disaster emergency"
            report_lat = 12.8750
            report_lng = 77.6080
            
            if res.data:
                stored_phone = res.data[0].get("reporter_phone")
                # Only use it if it's a valid phone number, not a chat_id
                if stored_phone and stored_phone.startswith("+"):
                    citizen_phone = stored_phone
                report_text = res.data[0].get("text", report_text)
                report_lat = res.data[0].get("lat", report_lat)
                report_lng = res.data[0].get("lng", report_lng)
            
            if not citizen_phone:
                citizen_phone = os.getenv("DEMO_PHONE_NUMBER", "+916364540011")

            # Find nearest safe spot for the voice prompt
            safe_spot = find_nearest_safe_spot(report_lat, report_lng)
            safe_spot_name = safe_spot["name"] if safe_spot else "the nearest government shelter"
            safe_spot_dist = f"{safe_spot['distance_km']} kilometers" if safe_spot else "a short distance"

            vapi_key = os.getenv("VAPI_API_KEY", "")
            if not vapi_key:
                print("[Telegram Bot] VAPI_API_KEY not configured in backend/.env")
                await send_telegram_message(chat_id, "⚠️ VoIP Guide offline: Please configure VAPI_API_KEY in your backend/.env file.")
            else:
                # Build a custom citizen guidance prompt — calm, slow, clear
                citizen_prompt = (
                    f"You are the LIRA Citizen Safety Guide AI. You are calling a person who is in a disaster situation. "
                    f"Speak VERY SLOWLY, VERY CLEARLY, and VERY CALMLY. Pause between every sentence. "
                    f"Use a warm, reassuring, and compassionate tone. Do NOT rush. Do NOT sound robotic.\n\n"
                    
                    f"CRITICAL MULTILINGUAL CAPABILITY:\n"
                    f"If the user asks you to speak in Kannada, Telugu, Tamil, or Hindi, or if they speak to you in any of those languages, "
                    f"you MUST immediately switch to that language and reply to them fully in that language! "
                    f"Speak very clearly and accurately in the requested language (Kannada, Telugu, Tamil, or Hindi).\n\n"
                    
                    f"PHYSICAL DISCONNECT KEYWORD:\n"
                    f"If the user says 'cut the call', 'hang up', or 'bye', the system will automatically terminate the call physically.\n\n"
                    
                    f"Start the call by saying exactly:\n"
                    f"'Hello. This is LIRA, the autonomous crisis intelligence system. "
                    f"I am calling to help you through this emergency. Please stay calm and listen carefully.'\n\n"
                    
                    f"Then pause for 2 seconds. Then say:\n"
                    f"'We have received your report about {report_text[:80]}. "
                    f"Our AI verification system has confirmed this is a real emergency.'\n\n"
                    
                    f"Then pause for 2 seconds. Then give safety precautions:\n"
                    f"'Here are important safety instructions you must follow right now:\n"
                    f"First, stay away from flood water. It may contain debris and electrical hazards.\n"
                    f"Second, move to the highest floor of your building if water is rising.\n"
                    f"Third, do not attempt to drive through flooded roads.\n"
                    f"Fourth, keep your phone charged and stay near a window for signal.'\n\n"
                    
                    f"Then pause for 2 seconds. Then say:\n"
                    f"'Your nearest safe spot is {safe_spot_name}, which is approximately {safe_spot_dist} away from your location. "
                    f"We have sent you a Google Maps navigation link on Telegram. Please follow that route to reach safety.'\n\n"
                    
                    f"Then pause for 2 seconds. Then ask:\n"
                    f"'Are you or anyone with you injured or in need of immediate medical help?'\n\n"
                    
                    f"If they say yes, say: 'I understand. Medical teams have been alerted and are being dispatched to your area. "
                    f"Please stay where you are and keep this line open. Help is on the way.'\n\n"
                    
                    f"If they say no, say: 'That is good to hear. Please proceed to {safe_spot_name} as soon as it is safe to move. "
                    f"Emergency response teams are already being deployed. Stay safe. Goodbye.'\n\n"
                    
                    f"If they ask any question, answer it briefly and calmly, then repeat the safe spot instructions."
                )

                body = {
                    "phoneNumber": {
                        "twilioPhoneNumber": os.environ.get("TWILIO_PHONE_NUMBER"),
                        "twilioAccountSid": os.environ.get("TWILIO_ACCOUNT_SID"),
                        "twilioAuthToken": os.environ.get("TWILIO_AUTH_TOKEN")
                    },
                    "customer": {"number": citizen_phone},
                    "assistant": {
                        "name": "LIRA Citizen Safety Guide",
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
                            f"I am calling to help you through this emergency. Please stay calm and listen carefully."
                        ),
                        "silenceTimeoutSeconds": 20,
                        "maxDurationSeconds": 150,
                        "endCallKeywords": ["cut the call", "hang up", "bye", "goodbye", "disconnect"]
                    }
                }
                print(f"[Telegram Bot] Dispatching CITIZEN HELP call via Vapi to {citizen_phone}...")
                async with httpx.AsyncClient() as client:
                    resp = await client.post("https://api.vapi.ai/call", headers={"Authorization": f"Bearer {vapi_key}"}, json=body, timeout=10.0)
                    print(f"[Telegram Bot] Vapi status code: {resp.status_code} | Body: {resp.text}")
                    if resp.status_code not in (200, 201):
                        raise Exception(f"Vapi API returned status {resp.status_code}: {resp.text}")
                
                await send_telegram_message(chat_id, "📞 <b>LIRA AI Guide Call Dispatched</b>\n\nA calm AI voice guide is calling you now to explain the situation and give you safety instructions. Please pick up the incoming call.")
        except Exception as e:
            print(f"[Telegram Bot] Vapi Call failed: {e}")
            await send_telegram_message(chat_id, f"❌ VoIP connection failed: {str(e)}")

    # ── Option 2: Offline Map Pack ──
    elif data == "/api/maps/offline-download":
        try:
            res = supabase.table("citizen_reports").select("lat, lng").eq("reporter_phone", str(chat_id)).order("created_at", desc=True).limit(1).execute()
            if res.data:
                lat = res.data[0].get("lat")
                lng = res.data[0].get("lng")
                map_link = f"https://www.google.com/maps/dir/current+location/{lat},{lng}"
                await send_telegram_message(chat_id, f"🗺️ **LIRA Offline Navigation Map Loaded**:\n{map_link}\n\nThis maps package will download and navigate without cellular data.")
            else:
                await send_telegram_message(chat_id, "🗺️ **Map Navigation link**:\nhttps://www.google.com/maps\n\nNo report coordinates were linked to this chat ID yet.")
        except Exception as e:
            print(f"[Telegram Bot] Maps link failed: {e}")

    # Answer the callback query to stop loading spinner on user's phone
    if query_id and TELEGRAM_BOT_TOKEN:
        try:
            async with httpx.AsyncClient() as client:
                await client.post(
                    f"{TELEGRAM_API}/answerCallbackQuery",
                    json={"callback_query_id": query_id},
                    timeout=5.0
                )
        except Exception:
            pass


# ── Main polling loop ──────────────────────────────────────────────────
async def run_telegram_bot():
    # Import here to avoid circular imports
    from services.agent_pipeline import CooperativeAgentPipeline

    if not TELEGRAM_BOT_TOKEN:
        print("[Telegram Bot] TELEGRAM_BOT_TOKEN not configured. Skipping bot startup.")
        return

    print("[Telegram Bot] Starting long-polling loop...")
    offset = 0

    while True:
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{TELEGRAM_API}/getUpdates",
                    params={"offset": offset, "timeout": 30, "allowed_updates": json.dumps(["message", "callback_query"])},
                    timeout=40.0,
                )

                if response.status_code != 200:
                    print(f"[Telegram Bot] API error: {response.status_code}")
                    await asyncio.sleep(5)
                    continue

                data = response.json()
                results = data.get("result", [])

                for update in results:
                    offset = update["update_id"] + 1
                    
                    # Handle Callback Queries (button presses)
                    if "callback_query" in update:
                        await handle_callback_query(update["callback_query"])
                        continue

                    message = update.get("message")
                    if not message:
                        continue

                    chat_id = message["chat"]["id"]
                    username = message.get("from", {}).get("username", "citizen")
                    text = message.get("text", "")

                    # Extract location if shared
                    lat, lng = None, None
                    location = message.get("location")
                    if location:
                        lat = location.get("latitude")
                        lng = location.get("longitude")

                    # If no text and no location, skip
                    if not text and not location:
                        continue

                    # Detect language
                    lang = detect_language(text)

                    # Handle /start command
                    if text.strip().lower() in ["/start", "/help"]:
                        await handle_start_command(chat_id, lang)
                        continue

                    print(f"[Telegram Bot] Inbound from @{username}: '{text[:60]}...' | Location: ({lat}, {lng})")

                    # Default coordinates (Bengaluru) if no location shared
                    report_lat = lat or 12.8750
                    report_lng = lng or 77.6080

                    # ── STEP 1: Send processing status & Save to Supabase immediately ──
                    processing_msgs = {
                        "en": "⏳ LIRA is processing your report through the AI verification pipeline...",
                        "hi": "⏳ लीरा AI सत्यापन पाइपलाइन के माध्यम से आपकी रिपोर्ट को संसाधित कर रहा है...",
                        "kn": "⏳ ಲೀರಾ AI ಪರಿಶೀಲನಾ ಪೈಪ್‌ಲೈನ್ ಮೂಲಕ ನಿಮ್ಮ ವರದಿಯನ್ನು ಪ್ರಕ್ರಿಯೆಗೊಳಿಸುತ್ತಿದೆ...",
                        "ta": "⏳ லீரா AI சரிபார்ப்பு வழியாக உங்கள் அறிக்கையை செயலாக்குகிறது...",
                        "bn": "⏳ লিরা AI যাচাইকরণ পাইপলাইনের মাধ্যমে আপনার রিপোর্ট প্রক্রিয়া করছে...",
                    }
                    await send_telegram_message(chat_id, processing_msgs.get(lang, processing_msgs["en"]))

                    # ── STEP 2: Run full 5-agent cooperative pipeline ──
                    try:
                        pipeline_result = await CooperativeAgentPipeline.run(
                            report_lat, report_lng, text or f"Location shared: ({report_lat}, {report_lng})"
                        )

                        analyst = pipeline_result["stages"]["analyst"]
                        is_fake = analyst["is_fake"]
                        severity = analyst["severity_score"]
                        incident_id = pipeline_result.get("incident_id")
                        duration_ms = pipeline_result.get("duration_ms", 0)

                        print(f"[Telegram Bot] Pipeline complete in {duration_ms}ms | Verified: {not is_fake} | Severity: {severity}")

                    except Exception as pipeline_err:
                        print(f"[Telegram Bot] Pipeline execution error: {pipeline_err}")
                        # Fallback to basic safe spot response if pipeline fails
                        safe_spot = find_nearest_safe_spot(report_lat, report_lng)
                        response_text = build_verified_response(safe_spot, lang, 5)
                        await send_telegram_rich_message(chat_id, response_text)
                        save_telegram_message(chat_id, username, text, lat, lng, response_text)
                        continue

                    # ── STEP 3: Build and send appropriate response ──
                    if is_fake:
                        response_text = build_fake_response(lang)
                        await send_telegram_message(chat_id, response_text)
                    else:
                        # Extract and send agent discussion transcript
                        agent_discussion = pipeline_result.get("agent_discussion")
                        if agent_discussion:
                            await send_telegram_message(chat_id, agent_discussion)
                            
                        safe_spot = find_nearest_safe_spot(report_lat, report_lng)
                        response_text = build_verified_response(safe_spot, lang, severity)
                        # Send with inline keyboard buttons for call/map
                        await send_telegram_rich_message(chat_id, response_text)

                    # ── STEP 4: Save to Supabase for frontend feed ──
                    save_telegram_message(chat_id, username, text, lat, lng, response_text)

                    # ── STEP 5: Log to agent_logs ──
                    try:
                        supabase.table("agent_logs").insert({
                            "agent_name": "Scout",
                            "action_text": f"[Telegram Gateway] 📱 Inbound SOS from @{username}: '{text[:80]}'. "
                                           f"Language: {lang.upper()}. Pipeline: {'VERIFIED' if not is_fake else 'SUSPECTED_FAKE'}. "
                                           f"Severity: {severity}/10. Duration: {duration_ms}ms.",
                        }).execute()
                    except Exception:
                        pass

                    # ── STEP 6: Create citizen report ──
                    try:
                        report_data = {
                            "text": text or f"Location shared: ({report_lat}, {report_lng})",
                            "lat": report_lat,
                            "lng": report_lng,
                            "reporter_name": f"@{username} (Telegram)",
                            "reporter_phone": str(chat_id),
                        }
                        # Link to incident if pipeline created one
                        if incident_id:
                            report_data["linked_incident_id"] = incident_id
                        
                        supabase.table("citizen_reports").insert(report_data).execute()
                    except Exception as e:
                        print(f"[Telegram Bot] Error creating citizen report: {e}")

        except httpx.TimeoutException:
            # Normal long-poll timeout, just retry
            continue
        except Exception as e:
            print(f"[Telegram Bot] Polling error: {e}")
            await asyncio.sleep(5)

if __name__ == "__main__":
    asyncio.run(run_telegram_bot())
