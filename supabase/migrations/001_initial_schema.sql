-- Enable PostGIS extension
CREATE EXTENSION IF NOT EXISTS postgis;

-- Drop existing tables to allow clean re-runs
DROP TABLE IF EXISTS broadcasts CASCADE;
DROP TABLE IF EXISTS agent_logs CASCADE;
DROP TABLE IF EXISTS citizen_reports CASCADE;
DROP TABLE IF EXISTS resources CASCADE;
DROP TABLE IF EXISTS incidents CASCADE;
DROP TABLE IF EXISTS volunteers CASCADE;

-- INCIDENTS TABLE
CREATE TABLE incidents (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  type TEXT NOT NULL,
  title TEXT NOT NULL,
  description TEXT,
  severity_score INTEGER CHECK (severity_score BETWEEN 1 AND 10),
  lat DOUBLE PRECISION NOT NULL,
  lng DOUBLE PRECISION NOT NULL,
  location GEOGRAPHY(POINT, 4326),
  is_fake BOOLEAN DEFAULT FALSE,
  fake_confidence FLOAT DEFAULT 0,
  -- NLP Verification fields (populated by Analyst agent)
  verification_confidence FLOAT DEFAULT NULL,
  verification_label TEXT DEFAULT NULL CHECK (verification_label IN ('VERIFIED', 'SUSPECTED_FAKE', 'UNVERIFIED')),
  verification_reason TEXT DEFAULT NULL,
  weather_match BOOLEAN DEFAULT NULL,
  cross_source_count INTEGER DEFAULT NULL,
  status TEXT DEFAULT 'active' CHECK (status IN ('active', 'resolved', 'monitoring')),
  source TEXT DEFAULT 'citizen',
  reasoning_chain TEXT,
  district TEXT,
  state TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- RESOURCES TABLE
CREATE TABLE resources (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  name TEXT NOT NULL,
  type TEXT CHECK (type IN ('medical', 'food', 'shelter', 'ndrf', 'ambulance')),
  capacity INTEGER DEFAULT 0,
  available INTEGER DEFAULT 0,
  lat DOUBLE PRECISION NOT NULL,
  lng DOUBLE PRECISION NOT NULL,
  location GEOGRAPHY(POINT, 4326),
  district TEXT,
  state TEXT DEFAULT 'Karnataka',
  is_deployed BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- CITIZEN REPORTS TABLE
CREATE TABLE citizen_reports (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  text TEXT NOT NULL,
  lat DOUBLE PRECISION NOT NULL,
  lng DOUBLE PRECISION NOT NULL,
  location GEOGRAPHY(POINT, 4326),
  nlp_verified BOOLEAN DEFAULT FALSE,
  is_fake BOOLEAN DEFAULT FALSE,
  linked_incident_id UUID REFERENCES incidents(id),
  reporter_name TEXT,
  reporter_phone TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- AGENT LOGS TABLE
CREATE TABLE agent_logs (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  agent_name TEXT NOT NULL CHECK (agent_name IN ('Scout', 'Analyst', 'Commander', 'Herald', 'Vox')),
  action_text TEXT NOT NULL,
  metadata JSONB,
  incident_id UUID REFERENCES incidents(id),
  timestamp TIMESTAMPTZ DEFAULT NOW()
);

-- VOLUNTEERS TABLE
CREATE TABLE volunteers (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  name TEXT NOT NULL,
  phone TEXT,
  lat DOUBLE PRECISION NOT NULL,
  lng DOUBLE PRECISION NOT NULL,
  skills TEXT[],
  assigned_task TEXT,
  is_available BOOLEAN DEFAULT TRUE,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- BROADCASTS TABLE
CREATE TABLE broadcasts (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  incident_id UUID REFERENCES incidents(id),
  message_en TEXT,
  message_hi TEXT,
  message_kn TEXT,
  message_ta TEXT,
  message_bn TEXT,
  sms_sent_count INTEGER DEFAULT 0,
  whatsapp_sent_count INTEGER DEFAULT 0,
  broadcast_channel TEXT DEFAULT 'both' CHECK (broadcast_channel IN ('sms', 'whatsapp', 'both')),
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- TELEGRAM MESSAGES TABLE (Recent Inbound stream logs)
CREATE TABLE telegram_messages (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  chat_id TEXT NOT NULL,
  username TEXT DEFAULT 'anonymous',
  message_text TEXT NOT NULL,
  lat DOUBLE PRECISION,
  lng DOUBLE PRECISION,
  bot_response TEXT,
  status TEXT DEFAULT 'processed',
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- INCIDENT CHAT HISTORY TABLE (AI chatbot logs)
CREATE TABLE incident_chat_history (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  chat_id TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('user', 'bot', 'system')),
  message TEXT NOT NULL,
  language_code TEXT DEFAULT 'en',
  incident_id UUID REFERENCES incidents(id) ON DELETE CASCADE,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable Row Level Security (open for hackathon)
ALTER TABLE incidents ENABLE ROW LEVEL SECURITY;
ALTER TABLE resources ENABLE ROW LEVEL SECURITY;
ALTER TABLE citizen_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE volunteers ENABLE ROW LEVEL SECURITY;
ALTER TABLE broadcasts ENABLE ROW LEVEL SECURITY;
ALTER TABLE telegram_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE incident_chat_history ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Allow all" ON incidents FOR ALL USING (true);
CREATE POLICY "Allow all" ON resources FOR ALL USING (true);
CREATE POLICY "Allow all" ON citizen_reports FOR ALL USING (true);
CREATE POLICY "Allow all" ON agent_logs FOR ALL USING (true);
CREATE POLICY "Allow all" ON volunteers FOR ALL USING (true);
CREATE POLICY "Allow all" ON broadcasts FOR ALL USING (true);
CREATE POLICY "Allow all" ON telegram_messages FOR ALL USING (true);
CREATE POLICY "Allow all" ON incident_chat_history FOR ALL USING (true);

-- Enable Realtime on all tables (safe check and recreation)
DROP PUBLICATION IF EXISTS supabase_realtime;
CREATE PUBLICATION supabase_realtime FOR TABLE incidents, resources, agent_logs, citizen_reports, broadcasts, telegram_messages, incident_chat_history;

-- MIGRATION: Add NLP verification columns if running against an existing DB
-- (Safe to run multiple times; IF NOT EXISTS guards are idempotent)
ALTER TABLE incidents
  ADD COLUMN IF NOT EXISTS verification_confidence FLOAT DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS verification_label TEXT DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS verification_reason TEXT DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS weather_match BOOLEAN DEFAULT NULL,
  ADD COLUMN IF NOT EXISTS cross_source_count INTEGER DEFAULT NULL;

-- MIGRATION: Add WhatsApp broadcast columns if running against an existing DB
ALTER TABLE broadcasts
  ADD COLUMN IF NOT EXISTS whatsapp_sent_count INTEGER DEFAULT 0,
  ADD COLUMN IF NOT EXISTS broadcast_channel TEXT DEFAULT 'both';

-- SEED: Insert resource nodes across India
INSERT INTO resources (name, type, capacity, available, lat, lng, district, state) VALUES
('NDRF Battalion 4', 'ndrf', 200, 200, 28.6139, 77.2090, 'New Delhi', 'Delhi'),
('NDRF Battalion 6', 'ndrf', 150, 150, 22.5726, 88.3639, 'Kolkata', 'West Bengal'),
('Victoria Hospital', 'medical', 500, 340, 12.9716, 77.5946, 'Bengaluru', 'Karnataka'),
('Central Food Depot Mumbai', 'food', 10000, 8500, 19.0760, 72.8777, 'Mumbai', 'Maharashtra'),
('Chennai Shelter Camp 1', 'shelter', 2000, 1800, 13.0827, 80.2707, 'Chennai', 'Tamil Nadu'),
('Hyderabad Medical Camp', 'medical', 300, 250, 17.3850, 78.4867, 'Hyderabad', 'Telangana'),
('Bhubaneswar NDRF', 'ndrf', 180, 180, 20.2961, 85.8245, 'Bhubaneswar', 'Odisha'),
('Ahmedabad Food Bank', 'food', 5000, 4200, 23.0225, 72.5714, 'Ahmedabad', 'Gujarat');

-- SEED: Volunteers
INSERT INTO volunteers (name, phone, lat, lng, skills) VALUES
('Ravi Kumar', '+919876543210', 12.9352, 77.6245, ARRAY['first_aid', 'driving']),
('Priya Sharma', '+919876543211', 12.9716, 77.5946, ARRAY['medical', 'coordination']),
('Arjun Nair', '+919876543212', 13.0827, 80.2707, ARRAY['logistics', 'driving']);
