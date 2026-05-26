import os
from dotenv import load_dotenv
from twilio.rest import Client

# Load environment variables
load_dotenv()

_client = None

def get_twilio_client() -> Client:
    """
    Initializes and returns a singleton Twilio Client.
    """
    global _client
    if _client is None:
        account_sid = os.environ.get("TWILIO_ACCOUNT_SID")
        auth_token = os.environ.get("TWILIO_AUTH_TOKEN")
        if not account_sid or not auth_token:
            # Fallback for testing or missing credentials
            print("[Twilio Config Warning] TWILIO_ACCOUNT_SID or TWILIO_AUTH_TOKEN not found in .env")
        _client = Client(account_sid, auth_token)
    return _client
