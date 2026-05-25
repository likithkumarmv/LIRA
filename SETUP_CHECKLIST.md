# LIRA Integration & Installation Checklist

Complete these configuration steps to verify LIRA's operations across all integrated platforms:

- [ ] **Supabase Setup**:
  * Create a new project on [supabase.com](https://supabase.com/).
  * Copy the contents of `supabase/migrations/001_initial_schema.sql`, open the **SQL Editor** in your Supabase Dashboard, paste the SQL script, and run it. This enables PostGIS, sets up tables, seeds initial resources/volunteers, sets up RLS policies, and registers tables in the Supabase Realtime publication.
  * Enable Supabase Realtime under Project Settings if not enabled automatically.
- [ ] **Gemini API Key**:
  * Get a free API key at [aistudio.google.com](https://aistudio.google.com/) (no credit card required) for multilingual translations and NLP disaster validation.
- [ ] **OpenWeatherMap Key**:
  * Sign up at [openweathermap.org](https://openweathermap.org/) and generate a free weather API key (Note: OWM free keys usually require up to 2 hours to activate after initial signup).
- [ ] **Twilio Account**:
  * Set up a free trial account at [twilio.com](https://www.twilio.com/).
  * Buy a trial virtual number and **verify your personal mobile phone number** as a verified Caller ID in the Twilio console.
- [ ] **Vapi VoIP Service**:
  * Sign up on [vapi.ai](https://vapi.ai/).
  * Register a phone number (free trial number), and copy your **Vapi Phone Number ID** (UUID) and **Vapi Private API Key** from the dashboard.
- [ ] **ngrok Webhook Hook**:
  * Start `ngrok http 8000` in a terminal window.
  * Copy the `https://...` forwarding address.
  * Navigate to your **Vapi dashboard → Phone Numbers**, click on your number, and paste the address into the **Server URL** textbox (e.g. `https://<ngrok-id>.ngrok-free.app/vox/webhook`).
- [ ] **Backend Credentials**:
  * Add all generated keys into your local `backend/.env` file.
- [ ] **Frontend Credentials**:
  * Paste your Supabase URL, Anon Key, API URL, and MapLibre style path inside `frontend/.env.local`.
- [ ] **Pre-populate Data**:
  * Ensure the Supabase migration SQL has been executed in the Supabase Dashboard SQL editor.
  * Execute `python demo_seed.py` inside the `backend` folder to clear any conflicts and pre-populate the dashboard map with 5 active incidents, 3 verified citizen report beacons, and 30 chronological historical logs.
- [ ] **Test Demo Loop**:
  * Click the **TRIGGER LEVEL 9 CYCLONE DEMO** button on the dashboard top header.
  * Observe the automated countdown (`3... 2... 1...`), the live MapLibre map tower extrusion, the real-time SSE logs compiling inside the terminal, and the matrix green Loop Complete flash overlay appearing at step 12.
- [ ] **Test VoIP Call Dispatch**:
  * Trigger a VoIP dispatch or select a critical incident and click **VOX CALL** to dial your verified mobile phone number, establishing a live spoken crisis assessment conversation with the AI emergency commander.
