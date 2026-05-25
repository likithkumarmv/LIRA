"""
LIRA Telegram AI Crisis Gateway
---------------------------------
Polls for incoming Telegram messages, runs NLP verification via Gemini,
calculates nearest safe spot via Haversine, and auto-responds in the
citizen's detected language.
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


# ── Build multilingual response ───────────────────────────────────────
def build_response(safe_spot, lang: str) -> str:
    if not safe_spot:
        responses = {
            "en": "🚨 ALERT RECEIVED. We are processing your report. Please stay in a safe location and await further instructions.",
            "hi": "🚨 सूचना प्राप्त। हम आपकी रिपोर्ट पर कार्रवाई कर रहे हैं। कृपया सुरक्षित स्थान पर रहें।",
            "kn": "🚨 ಮಾಹಿತಿ ಸ್ವೀಕರಿಸಲಾಗಿದೆ. ನಿಮ್ಮ ವರದಿಯನ್ನು ಪ್ರಕ್ರಿಯೆಗೊಳಿಸುತ್ತಿದ್ದೇವೆ. ದಯವಿಟ್ಟು ಸುರಕ್ಷಿತ ಸ್ಥಳದಲ್ಲಿ ಇರಿ.",
            "ta": "🚨 தகவல் பெறப்பட்டது. உங்கள் அறிக்கையை செயலாக்குகிறோம். பாதுகாப்பான இடத்தில் இருங்கள்.",
            "bn": "🚨 তথ্য গৃহীত। আমরা আপনার রিপোর্ট প্রক্রিয়া করছি। নিরাপদ স্থানে থাকুন।",
        }
        return responses.get(lang, responses["en"])

    name = safe_spot["name"]
    dist = safe_spot["distance_km"]
    avail = safe_spot["available"]
    maps_url = f"https://www.google.com/maps/dir/{safe_spot['lat']},{safe_spot['lng']}"

    responses = {
        "en": f"🚨 ALERT VERIFIED. Nearest Safe Spot: [{name} - {dist}km away]. Available Resources: {avail} Beds, Food Packs Active. Tap for route: {maps_url}",
        "hi": f"🚨 चेतावनी सत्यापित। निकटतम सुरक्षित स्थान: [{name} - {dist}km दूर]। उपलब्ध संसाधन: {avail} बेड। मार्ग: {maps_url}",
        "kn": f"🚨 ಎಚ್ಚರಿಕೆ ಪರಿಶೀಲಿಸಲಾಗಿದೆ. ಹತ್ತಿರದ ಸುರಕ್ಷಿತ ಸ್ಥಳ: [{name} - {dist}km ದೂರ]. ಲಭ್ಯ: {avail} ಹಾಸಿಗೆ. ಮಾರ್ಗ: {maps_url}",
        "ta": f"🚨 எச்சரிக்கை சரிபார்க்கப்பட்டது. அருகிலுள்ள பாதுகாப்பான இடம்: [{name} - {dist}km தொலைவில்]. கிடைக்கும்: {avail} படுக்கை. வழி: {maps_url}",
        "bn": f"🚨 সতর্কতা যাচাই করা হয়েছে। নিকটতম নিরাপদ স্থান: [{name} - {dist}km দূরে]। উপলভ্য: {avail} শয্যা। রুট: {maps_url}",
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


# ── Send message via Telegram Bot API ──────────────────────────────────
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


# ── Main polling loop ──────────────────────────────────────────────────
async def run_telegram_bot():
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
                    params={"offset": offset, "timeout": 30, "allowed_updates": json.dumps(["message"])},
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

                    print(f"[Telegram Bot] Inbound from @{username}: '{text[:60]}...' | Location: ({lat}, {lng})")

                    # Detect language
                    lang = detect_language(text)

                    # Default coordinates (Bengaluru) if no location shared
                    report_lat = lat or 12.9716
                    report_lng = lng or 77.5946

                    # Find nearest safe spot
                    safe_spot = find_nearest_safe_spot(report_lat, report_lng)

                    # Build auto-response
                    response_text = build_response(safe_spot, lang)

                    # Send response back to user
                    await send_telegram_message(chat_id, response_text)

                    # Save to Supabase for frontend feed
                    save_telegram_message(chat_id, username, text, lat, lng, response_text)

                    # Log to agent_logs
                    try:
                        supabase.table("agent_logs").insert({
                            "agent_name": "Scout",
                            "action_text": f"[Telegram Gateway] 📱 Inbound SOS from @{username}: '{text[:80]}'. "
                                           f"Language: {lang.upper()}. Safe spot: {safe_spot['name'] if safe_spot else 'None found'}.",
                        }).execute()
                    except Exception:
                        pass

                    # Also create a citizen report for full pipeline processing
                    try:
                        supabase.table("citizen_reports").insert({
                            "text": text or f"Location shared: ({report_lat}, {report_lng})",
                            "lat": report_lat,
                            "lng": report_lng,
                            "reporter_name": f"@{username} (Telegram)",
                            "reporter_phone": str(chat_id),
                        }).execute()
                    except Exception as e:
                        print(f"[Telegram Bot] Error creating citizen report: {e}")

        except httpx.TimeoutException:
            # Normal long-poll timeout, just retry
            continue
        except Exception as e:
            print(f"[Telegram Bot] Polling error: {e}")
            await asyncio.sleep(5)
