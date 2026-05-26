import os
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import google.generativeai as genai
from twilio.rest import Client
from config.supabase_client import supabase

# Configure Gemini Generative AI client
api_key = os.getenv("GEMINI_API_KEY", "").strip()
if api_key:
    genai.configure(api_key=api_key)
else:
    print("[Herald] Warning: GEMINI_API_KEY is not configured in the environment.")

# Environment check for Twilio WhatsApp number
twilio_whatsapp_number = os.environ.get("TWILIO_WHATSAPP_NUMBER", "").strip()
if twilio_whatsapp_number and not twilio_whatsapp_number.startswith("whatsapp:"):
    print("[Herald Config Warning] TWILIO_WHATSAPP_NUMBER does not start with 'whatsapp:'. Sandbox alerts might fail.")

# Helper to clean markdown JSON blocks from Gemini responses
def clean_json_response(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        first_newline = cleaned.find("\n")
        if first_newline != -1:
            cleaned = cleaned[first_newline:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
    return cleaned.strip()

# 1. MAIN BROADCAST SAFETY INSTRUCTIONS FUNCTION
async def broadcast_safety_instructions(incident_id: str, incident_type: str, severity: int, location_name: str, channel: str = "both"):
    print(f"[Herald] Initiating multilingual broadcast for incident {incident_id} ({incident_type}) near {location_name}...")
    
    # 1a. FETCH GPS DATA FOR MAPS LINK
    incident_lat = 0.0
    incident_lng = 0.0
    try:
        res = supabase.table("incidents").select("lat, lng").eq("id", incident_id).execute()
        if res.data and len(res.data) > 0:
            incident_lat = res.data[0].get("lat", 0.0)
            incident_lng = res.data[0].get("lng", 0.0)
    except Exception as e:
        print(f"[Herald] Warning: Failed to fetch GPS for map link: {e}")
        
    maps_link = f"https://maps.google.com/?q={incident_lat},{incident_lng}"

    
    # 2. GEMINI MULTILINGUAL PROMPT
    prompt = f"""Generate emergency safety instructions for a {incident_type} of severity {severity}/10 near {location_name}, India.

Respond ONLY in this JSON (no markdown, no backticks, pure JSON):
{{
  "en": "English instructions in 3 sentences",
  "hi": "Hindi in Devanagari script",
  "kn": "Kannada in Kannada script",
  "ta": "Tamil in Tamil script",
  "bn": "Bengali in Bengali script"
}}"""

    translations = {
        "en": f"🚨 EMERGENCY ALERT: {incident_type.upper()} detected near {location_name}. Take immediate shelter.",
        "hi": "🚨 आपातकालीन चेतावनी: क्षेत्र में आपदा। तत्काल सुरक्षित स्थान पर जाएं।",
        "kn": "🚨 ತುರ್ತು ಎಚ್ಚರಿಕೆ: ಪ್ರದೇಶದಲ್ಲಿ ಅಪಾಯ. ತಕ್ಷಣ ಸುರಕ್ಷಿತ ಸ್ಥಳಕ್ಕೆ ತೆರಳಿ.",
        "ta": "🚨 அவசர எச்சரிக்கை: இப்பகுதியில் ஆபத்து. உடனடியாக பாதுகாப்பான இடத்திற்கு செல்லவும்.",
        "bn": "🚨 জরুরী সতর্কতা: এলাকায় বিপর্যয়। অবিলম্বে নিরাপদ আশ্রয়ে যান।"
    }

    try:
        model = genai.GenerativeModel("gemini-1.5-flash")
        gemini_res = model.generate_content(
            prompt,
            generation_config=genai.GenerationConfig(temperature=0.1)
        )
        
        raw_result = gemini_res.text
        cleaned_result = clean_json_response(raw_result)
        parsed_json = json.loads(cleaned_result)
        
        # Verify all translations exist
        for lang in ["en", "hi", "kn", "ta", "bn"]:
            if lang in parsed_json and parsed_json[lang]:
                translations[lang] = str(parsed_json[lang])
                
        print("[Herald] Gemini safety instructions successfully generated in 5 languages.")
        
    except Exception as e:
        print(f"[Herald] Gemini instruction generation failed/warned: {e}. Falling back to default warnings.")

    # 3. DISPATCH PHASES (SMS, WHATSAPP, EMAIL)
    sms_sent_count = 0
    whatsapp_sent_count = 0
    email_sent = False
    
    twilio_sid = os.environ.get("TWILIO_ACCOUNT_SID", "").strip()
    twilio_token = os.environ.get("TWILIO_AUTH_TOKEN", "").strip()
    twilio_number = os.environ.get("TWILIO_PHONE_NUMBER", "").strip()
    demo_number = os.environ.get("RECIPIENT_PHONE_NUMBER", "").strip()
    
    gmail_sender = os.environ.get("GMAIL_SENDER", "").strip()
    gmail_password = os.environ.get("GMAIL_APP_PASSWORD", "").strip()
    demo_email = os.environ.get("DEMO_EMAIL", "").strip()
    
    # Check if credentials are present
    has_twilio = bool(twilio_sid and twilio_token and demo_number)
    has_gmail = bool(gmail_sender and gmail_password and demo_email)
    
    # 3a. TWILIO SMS (independent try/catch)
    if has_twilio and twilio_number and (channel == "sms" or channel == "both" or channel == "all"):
        try:
            print(f"[Herald] Connecting to Twilio to dispatch SMS...")
            client = Client(twilio_sid, twilio_token)
            sms_body = f"🚨 LIRA ALERT: {translations['en']}\n📍 Map: {maps_link}"
            message = client.messages.create(
                body=sms_body,
                from_=os.environ.get("TWILIO_PHONE_NUMBER"),
                to=os.environ.get("RECIPIENT_PHONE_NUMBER")
            )
            sms_sent_count = 1
            print(f"[Herald] Twilio SMS successfully dispatched. Message SID: {message.sid}")
        except Exception as e:
            print(f"[Herald] Twilio SMS dispatch failed: {e}")
    elif not twilio_number and (channel in ["sms", "both", "all"]):
        print("[Herald] Skipping SMS: TWILIO_PHONE_NUMBER is missing.")
    elif not has_twilio and (channel in ["sms", "both", "all"]):
        print("[Herald] Skipping SMS: Twilio credentials or demo phone number are missing.")

    # 3b. TWILIO WHATSAPP (independent try/catch)
    if has_twilio and (channel == "whatsapp" or channel == "both" or channel == "all"):
        try:
            print(f"[Herald] Connecting to Twilio to dispatch WhatsApp alert...")
            client = Client(twilio_sid, twilio_token)
            
            # Format using WhatsApp markdown (* for bold, _ for italic, and structured emoji formatting)
            whatsapp_body = (
                f"🚨 *LIRA EMERGENCY ALERT*\n"
                f"_{incident_type.upper()} warning — {location_name}_\n\n"
                f"➡ {translations['en']}\n"
                f"➡ {translations['hi']}\n"
                f"📦 *Bring:* water, ID, medicine\n\n"
                f"📍 *Live Map:* {maps_link}"
            )
            
            message = client.messages.create(
                body=whatsapp_body,
                from_=os.environ.get("TWILIO_WHATSAPP_NUMBER"),
                to="whatsapp:" + os.environ.get("RECIPIENT_PHONE_NUMBER")
            )
            whatsapp_sent_count = 1
            print(f"[Herald] Twilio WhatsApp successfully dispatched. Message SID: {message.sid}")
        except Exception as e:
            print(f"[Herald] Twilio WhatsApp dispatch failed: {e}")
    elif not has_twilio and (channel in ["whatsapp", "both", "all"]):
        print("[Herald] Skipping WhatsApp: Twilio credentials or demo phone number are missing.")

    # 3c. EMAIL DISPATCH (SMTP)
    if has_gmail and (channel == "both" or channel == "all"):
        try:
            print(f"[Herald] Connecting to Gmail SMTP to dispatch Email alert to {demo_email}...")
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"🚨 LIRA EMERGENCY ALERT: {incident_type.upper()} near {location_name}"
            msg["From"] = gmail_sender
            msg["To"] = demo_email

            html_content = f"""
            <html>
              <body style="font-family: Arial, sans-serif; color: #333; max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 8px;">
                <h2 style="color: #d32f2f;">🚨 LIRA EMERGENCY ALERT</h2>
                <p><strong>Incident:</strong> {incident_type.upper()}</p>
                <p><strong>Severity:</strong> {severity}/10</p>
                <p><strong>Location:</strong> {location_name}</p>
                <hr style="border: 0; border-top: 1px solid #eee; margin: 20px 0;">
                <div style="background: #fff3f3; padding: 15px; border-left: 4px solid #d32f2f; border-radius: 4px;">
                    <p style="margin: 0 0 10px 0;"><strong>English:</strong> {translations.get('en', '')}</p>
                    <p style="margin: 0 0 10px 0;"><strong>Hindi:</strong> {translations.get('hi', '')}</p>
                    <p style="margin: 0 0 10px 0;"><strong>Kannada:</strong> {translations.get('kn', '')}</p>
                    <p style="margin: 0 0 10px 0;"><strong>Tamil:</strong> {translations.get('ta', '')}</p>
                    <p style="margin: 0;"><strong>Bengali:</strong> {translations.get('bn', '')}</p>
                </div>
                <div style="margin-top: 20px;">
                    <a href="{maps_link}" style="background-color: #007bff; color: white; padding: 10px 15px; text-decoration: none; border-radius: 4px; display: inline-block;">📍 View Exact Location on Google Maps</a>
                </div>
              </body>
            </html>
            """
            
            msg.attach(MIMEText(html_content, "html"))
            
            server = smtplib.SMTP("smtp.gmail.com", 587)
            server.starttls()
            server.login(gmail_sender, gmail_password)
            server.send_message(msg)
            server.quit()
            
            email_sent = True
            print(f"[Herald] Email successfully dispatched to {demo_email}")
        except Exception as e:
            print(f"[Herald] Email dispatch failed: {e}")
    elif not has_gmail and (channel == "both" or channel == "all"):
        print("[Herald] Skipping Email: Gmail credentials are missing.")

    # 4. SAVE TO BROADCASTS TABLE
    try:
        supabase.table("broadcasts").insert({
            "incident_id": incident_id,
            "message_en": translations["en"],
            "message_hi": translations["hi"],
            "message_kn": translations["kn"],
            "message_ta": translations["ta"],
            "message_bn": translations["bn"],
            "sms_sent_count": sms_sent_count,
            "whatsapp_sent_count": whatsapp_sent_count,
            "broadcast_channel": channel,
            "whatsapp_sent": bool(whatsapp_sent_count > 0)
        }).execute()
        print(f"[Herald] Saved emergency broadcasts to Supabase broadcasts table.")
    except Exception as e:
        print(f"[Herald] Failed saving to broadcasts table: {e}")

    # 5. LOG TO AGENT_LOGS TABLE
    email_status = "1" if email_sent else "0"
    log_text = f"[Herald] 🌐 Broadcast in EN/HI/KN/TA/BN dispatched via {channel.upper()}. SMS: {sms_sent_count}, WA: {whatsapp_sent_count}, Email: {email_status}."
    try:
        supabase.table("agent_logs").insert({
            "agent_name": "Herald",
            "action_text": log_text,
            "incident_id": incident_id,
            "metadata": {
                "translations": translations,
                "sms_sent_count": sms_sent_count,
                "whatsapp_sent_count": whatsapp_sent_count,
                "broadcast_channel": channel
            }
        }).execute()
        print(f"[Herald] Dispatched broadcast event successfully logged.")
    except Exception as e:
        print(f"[Herald] Failed logging to agent_logs table: {e}")

    # 6. RETURN TRANSLATIONS
    return translations
