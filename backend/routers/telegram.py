"""
Telegram Messages Router (Enhanced with Language Switching + AI Chat)
----------------------------------------------------------------------
Serves the frontend Telegram Inbound Stream panel with recent messages.
Handles webhook-based Telegram updates with Gemini-powered AI chat,
language switching, and callback buttons for voice calls and maps.
"""
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import httpx
import os
import asyncio
import google.generativeai as genai
from fastapi import APIRouter, Request, BackgroundTasks
from fastapi.responses import StreamingResponse
from config.supabase_client import supabase
from datetime import datetime, timezone

router = APIRouter()

api_key = os.getenv("GEMINI_API_KEY", "").strip()
if api_key:
    genai.configure(api_key=api_key)
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

# ── Language switching keywords ────────────────────────────────────────
LANGUAGE_KEYWORDS = {
    # English keywords
    "hindi": "hi", "speak hindi": "hi", "in hindi": "hi",
    "kannada": "kn", "speak kannada": "kn", "in kannada": "kn",
    "tamil": "ta", "speak tamil": "ta", "in tamil": "ta",
    "bengali": "bn", "speak bengali": "bn", "in bengali": "bn",
    "english": "en", "speak english": "en", "in english": "en",
    # Native script keywords
    "हिंदी": "hi", "हिन्दी": "hi",
    "ಕನ್ನಡ": "kn",
    "தமிழ்": "ta",
    "বাংলা": "bn",
    # Trigger for language picker
    "change language": "switch", "switch language": "switch",
    "language": "switch", "भाषा बदलें": "switch", "ಭಾಷೆ ಬದಲಿಸಿ": "switch",
}

LANGUAGE_NAMES = {
    "en": "English", "hi": "हिंदी (Hindi)", "kn": "ಕನ್ನಡ (Kannada)",
    "ta": "தமிழ் (Tamil)", "bn": "বাংলা (Bengali)"
}


@router.get("/messages")
async def get_telegram_messages(limit: int = 50):
    """Returns recent inbound Telegram messages for the dashboard feed."""
    try:
        res = supabase.table("telegram_messages") \
            .select("*") \
            .order("created_at", desc=True) \
            .limit(limit) \
            .execute()
        return res.data if res.data else []
    except Exception as e:
        # Table may not exist yet — return empty gracefully
        print(f"[Telegram Router] Error fetching messages: {e}")
        return []


async def telegram_stream_generator(request: Request):
    """SSE generator for real-time Telegram message streaming."""
    last_timestamp = datetime.now(timezone.utc).isoformat()
    while True:
        if await request.is_disconnected():
            break
        try:
            res = supabase.table("telegram_messages") \
                .select("*") \
                .gt("created_at", last_timestamp) \
                .order("created_at", desc=False) \
                .execute()

            if res.data:
                for msg in res.data:
                    yield f"data: {json.dumps(msg)}\n\n"
                    last_timestamp = msg.get("created_at", last_timestamp)
        except Exception as e:
            print(f"[Telegram Router] SSE error: {e}")

        await asyncio.sleep(2.0)


@router.get("/messages/stream")
async def stream_telegram_messages(request: Request):
    """SSE endpoint for real-time Telegram inbound stream."""
    return StreamingResponse(telegram_stream_generator(request), media_type="text/event-stream")


# ── Send language picker via Telegram inline keyboard ──────────────────
async def send_language_picker(chat_id: int):
    """Sends an inline keyboard with language options."""
    if not TELEGRAM_BOT_TOKEN:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": "🗣️ Select your preferred language / अपनी भाषा चुनें / ನಿಮ್ಮ ಭಾಷೆ ಆಯ್ಕೆಮಾಡಿ:",
        "reply_markup": {
            "inline_keyboard": [
                [
                    {"text": "🇬🇧 English", "callback_data": "lang_en"},
                    {"text": "🇮🇳 हिंदी", "callback_data": "lang_hi"},
                ],
                [
                    {"text": "🇮🇳 ಕನ್ನಡ", "callback_data": "lang_kn"},
                    {"text": "🇮🇳 தமிழ்", "callback_data": "lang_ta"},
                ],
                [
                    {"text": "🇮🇳 বাংলা", "callback_data": "lang_bn"},
                ]
            ]
        }
    }
    async with httpx.AsyncClient() as client:
        try:
            await client.post(url, json=payload, timeout=10.0)
        except Exception as e:
            print(f"[Telegram] Error sending language picker: {e}")


async def process_telegram_update(update: dict):
    # Handle button presses (callbacks)
    if "callback_query" in update:
        query = update["callback_query"]
        chat_id = query.get("message", {}).get("chat", {}).get("id")
        data = query.get("data", "")
        
        if not chat_id:
            return

        # ── Handle language selection from picker ──
        if data.startswith("lang_"):
            selected_lang = data.replace("lang_", "")
            lang_name = LANGUAGE_NAMES.get(selected_lang, "English")
            
            # Store language preference
            try:
                supabase.table("incident_chat_history").insert({
                    "chat_id": str(chat_id),
                    "role": "system",
                    "message": f"Language changed to {selected_lang}",
                    "language_code": selected_lang,
                    "created_at": datetime.now(timezone.utc).isoformat()
                }).execute()
            except Exception:
                pass
            
            # Confirm in selected language
            confirmations = {
                "en": f"✅ Language set to {lang_name}. I'll respond in English from now on.",
                "hi": f"✅ भाषा {lang_name} पर सेट की गई। अब मैं हिंदी में जवाब दूंगा।",
                "kn": f"✅ ಭಾಷೆ {lang_name} ಗೆ ಬದಲಾಯಿಸಲಾಗಿದೆ. ಇನ್ನು ಮುಂದೆ ಕನ್ನಡದಲ್ಲಿ ಉತ್ತರಿಸುತ್ತೇನೆ.",
                "ta": f"✅ மொழி {lang_name} என மாற்றப்பட்டது. இனி தமிழில் பதிலளிப்பேன்.",
                "bn": f"✅ ভাষা {lang_name} তে সেট করা হয়েছে। এখন থেকে বাংলায় উত্তর দেব।",
            }
            msg = confirmations.get(selected_lang, confirmations["en"])
            
            if TELEGRAM_BOT_TOKEN:
                url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
                async with httpx.AsyncClient() as client:
                    await client.post(url, json={"chat_id": chat_id, "text": msg}, timeout=10.0)

            # Answer callback query
            if "id" in query:
                url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/answerCallbackQuery"
                async with httpx.AsyncClient() as client:
                    try:
                        await client.post(url, json={"callback_query_id": query["id"]})
                    except Exception:
                        pass
            return

        # ── Handle voice call request ──
        if data == "/api/voice/request-citizen-call":
            # Trigger Citizen Vapi Call
            try:
                res = supabase.table("citizen_reports").select("*").eq("telegram_chat_id", str(chat_id)).order("created_at", desc=True).limit(1).execute()
                if res.data:
                    report = res.data[0]
                    citizen_phone = report.get("reporter_phone")
                    if not citizen_phone:
                        citizen_phone = os.environ.get("RECIPIENT_PHONE_NUMBER")
                        
                    if citizen_phone:
                        vapi_key = os.getenv("VAPI_API_KEY", "")
                        if vapi_key:
                            # Use Twilio credentials if available, else default
                            body = {
                                "phoneNumber": {
                                    "twilioPhoneNumber": os.environ.get("TWILIO_PHONE_NUMBER"),
                                    "twilioAccountSid": os.environ.get("TWILIO_ACCOUNT_SID"),
                                    "twilioAuthToken": os.environ.get("TWILIO_AUTH_TOKEN")
                                },
                                "customer": {"number": citizen_phone},
                                "assistantId": os.getenv("VAPI_CITIZEN_ASSISTANT_ID", "09c648d8-0fe6-4fa6-b47f-609381b6bca8")
                            }
                            async with httpx.AsyncClient() as client:
                                await client.post("https://api.vapi.ai/call", headers={"Authorization": f"Bearer {vapi_key}"}, json=body, timeout=10.0)
                            
                            # Confirm to user
                            url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
                            async with httpx.AsyncClient() as client:
                                await client.post(url, json={
                                    "chat_id": chat_id,
                                    "text": "📞 Voice call initiated! You will receive a call from LIRA AI shortly. Please answer the incoming call."
                                }, timeout=10.0)
            except Exception as e:
                print(f"[Telegram] Error triggering citizen call: {e}")

        elif data == "/api/maps/offline-download":
            # Send offline maps link
            if TELEGRAM_BOT_TOKEN:
                try:
                    res = supabase.table("citizen_reports").select("lat, lng").eq("telegram_chat_id", str(chat_id)).order("created_at", desc=True).limit(1).execute()
                    if res.data:
                        lat, lng = res.data[0].get("lat"), res.data[0].get("lng")
                        map_link = f"https://www.google.com/maps/dir/current+location/{lat},{lng}"
                        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
                        payload = {"chat_id": chat_id, "text": f"🗺️ Offline Map Navigation URL:\n{map_link}\n\nOpen this link — it works even with limited connectivity."}
                        async with httpx.AsyncClient() as client:
                            await client.post(url, json=payload)
                except Exception as e:
                    print(f"[Telegram] Error sending maps: {e}")

        # Answer the callback query to stop loading spinner on user's phone
        if TELEGRAM_BOT_TOKEN and "id" in query:
            url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/answerCallbackQuery"
            async with httpx.AsyncClient() as client:
                try:
                    await client.post(url, json={"callback_query_id": query["id"]})
                except Exception:
                    pass
        return

    if "message" not in update:
        return
        
    msg = update["message"]
    chat_id = msg.get("chat", {}).get("id")
    text = msg.get("text", "").strip()
    language_code = msg.get("from", {}).get("language_code", "en")
    
    if not chat_id or not text:
        return

    # ── Handle /start command ──
    if text.lower() in ["/start", "/help"]:
        if TELEGRAM_BOT_TOKEN:
            welcome = (
                "🛡️ <b>LIRA — Autonomous Crisis Intelligence Network</b>\n\n"
                "I'm your AI-powered disaster response assistant.\n\n"
                "📍 <b>Report a disaster</b> — Describe the situation or share your location\n"
                "✅ <b>Verification</b> — I verify reports using satellite + weather data\n"
                "🏥 <b>Safe spots</b> — I find nearest shelters/hospitals\n"
                "📞 <b>Voice call</b> — Request live AI voice guidance\n"
                "🗣️ <b>Language</b> — Say 'change language' to switch\n\n"
                "Send a message to get started!"
            )
            url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
            async with httpx.AsyncClient() as client:
                await client.post(url, json={"chat_id": chat_id, "text": welcome, "parse_mode": "HTML"}, timeout=10.0)
        return

    # ── Check for language switching keywords ──
    text_lower = text.lower()
    detected_switch = None
    for keyword, code in LANGUAGE_KEYWORDS.items():
        if keyword in text_lower:
            detected_switch = code
            break
    
    if detected_switch == "switch":
        await send_language_picker(chat_id)
        return
    elif detected_switch and detected_switch != "switch":
        language_code = detected_switch

    # 1. Store incoming message in telegram_messages (for dashboard)
    try:
        supabase.table("telegram_messages").insert({
            "chat_id": str(chat_id),
            "text": text,
            "language_code": language_code,
            "created_at": datetime.now(timezone.utc).isoformat()
        }).execute()
    except Exception as e:
        print(f"[Telegram] Warning: Could not log to telegram_messages: {e}")

    # 2. Retrieve stored language preference from chat history
    try:
        lang_res = supabase.table("incident_chat_history") \
            .select("language_code") \
            .eq("chat_id", str(chat_id)) \
            .eq("role", "system") \
            .order("created_at", desc=True) \
            .limit(1) \
            .execute()
        if lang_res.data and lang_res.data[0].get("language_code"):
            language_code = lang_res.data[0]["language_code"]
    except Exception:
        pass

    # 3. Check for active incident for this chat_id
    incident_context = "No active incident associated with this user."
    safe_spot_info = ""
    try:
        res = supabase.table("citizen_reports").select("*").eq("telegram_chat_id", str(chat_id)).order("created_at", desc=True).limit(1).execute()
        if res.data:
            report = res.data[0]
            linked_id = report.get("linked_incident_id")
            if linked_id:
                inc_res = supabase.table("incidents").select("*").eq("id", linked_id).limit(1).execute()
                if inc_res.data:
                    incident = inc_res.data[0]
                    incident_context = (
                        f"Active Incident: {incident.get('title', 'Unknown')} — "
                        f"Type: {incident.get('type', 'Unknown')}. "
                        f"Severity: {incident.get('severity_score', 'Unknown')}/10. "
                        f"Status: {incident.get('status', 'Active')}. "
                        f"Verification: {incident.get('nlp_label', 'PENDING')}."
                    )
            
            # Get nearest safe spot for context
            lat = report.get("lat")
            lng = report.get("lng")
            if lat and lng:
                from agents.telegram_bot import find_nearest_safe_spot
                safe_spot = find_nearest_safe_spot(lat, lng)
                if safe_spot:
                    safe_spot_info = f"Nearest safe spot: {safe_spot['name']} ({safe_spot['distance_km']}km away). "
    except Exception as e:
        print(f"[Telegram] Warning: Incident context lookup failed: {e}")
        
    # 4. Append to incident_chat_history
    try:
        supabase.table("incident_chat_history").insert({
            "chat_id": str(chat_id),
            "role": "user",
            "message": text,
            "language_code": language_code,
            "created_at": datetime.now(timezone.utc).isoformat()
        }).execute()
    except Exception as e:
        print(f"[Telegram] Warning: incident_chat_history insert failed: {e}")

    # 5. Generate AI Reply using Gemini
    lang_name = LANGUAGE_NAMES.get(language_code, "English")
    reply_text = "Message received. We are processing your request."
    if api_key:
        try:
            model = genai.GenerativeModel("gemini-2.0-flash")
            prompt = (
                f"You are LIRA, an AI disaster response assistant. "
                f"Respond in {lang_name} language (language code: {language_code}). "
                f"Context: {incident_context} {safe_spot_info}"
                f"User message: '{text}'. "
                f"Generate a brief, empathetic response (max 3 sentences) in {lang_name}. "
                f"If they ask about safety, give clear instructions. "
                f"If they want to change language, tell them to type 'change language'. "
                f"Be calm, reassuring, and helpful."
            )
            response = model.generate_content(prompt)
            if response.text:
                reply_text = response.text.strip()
        except Exception as e:
            print(f"[Telegram] Gemini Error: {e}")
            
    # Save bot reply to history
    try:
        supabase.table("incident_chat_history").insert({
            "chat_id": str(chat_id),
            "role": "bot",
            "message": reply_text,
            "language_code": language_code,
            "created_at": datetime.now(timezone.utc).isoformat()
        }).execute()
    except Exception:
        pass

    # 6. Dispatch via httpx
    if not TELEGRAM_BOT_TOKEN:
        print("[Telegram] Skipping sending message because TELEGRAM_BOT_TOKEN is not set.")
        return

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    
    payload = {
        "chat_id": chat_id,
        "text": reply_text,
        "reply_markup": {
            "inline_keyboard": [
                [
                    {"text": "📞 Call Me Now (Voice Guide)", "callback_data": "/api/voice/request-citizen-call"}
                ],
                [
                    {"text": "📍 Send Offline Map Pack", "callback_data": "/api/maps/offline-download"}
                ],
                [
                    {"text": "🗣️ Change Language", "callback_data": "lang_switch_picker"}
                ]
            ]
        }
    }
    
    async with httpx.AsyncClient() as client:
        try:
            r = await client.post(url, json=payload, timeout=10.0)
            r.raise_for_status()
        except Exception as e:
            print(f"[Telegram] Error sending message: {e}")


@router.post("/webhook")
async def telegram_webhook(request: Request, background_tasks: BackgroundTasks):
    """Receives Telegram Webhook updates and processes them asynchronously."""
    try:
        update = await request.json()
        
        # Handle language picker callback specially
        if "callback_query" in update:
            cb_data = update["callback_query"].get("data", "")
            if cb_data == "lang_switch_picker":
                chat_id = update["callback_query"].get("message", {}).get("chat", {}).get("id")
                if chat_id:
                    background_tasks.add_task(send_language_picker, chat_id)
                    # Answer callback
                    if TELEGRAM_BOT_TOKEN and "id" in update["callback_query"]:
                        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/answerCallbackQuery"
                        async with httpx.AsyncClient() as client:
                            try:
                                await client.post(url, json={"callback_query_id": update["callback_query"]["id"]})
                            except Exception:
                                pass
                return {"status": "ok"}
        
        background_tasks.add_task(process_telegram_update, update)
        return {"status": "ok"}
    except Exception as e:
        print(f"[Telegram Webhook] Error: {e}")
        return {"status": "error"}
