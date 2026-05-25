import os
from dotenv import load_dotenv
from supabase import create_client, Client

# Load environment variables
load_dotenv()

supabase_url = os.environ.get("SUPABASE_URL", "")
supabase_service_key = os.environ.get("SUPABASE_SERVICE_KEY", "")

# Standard Singleton Supabase Client
supabase: Client = create_client(supabase_url, supabase_service_key)
