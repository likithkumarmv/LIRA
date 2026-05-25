-- ====================================================================
-- LIRA — Migration 002: Volunteer Coordination System
-- Run this in Supabase Dashboard → SQL Editor
-- ====================================================================

-- Drop existing tables (if re-seeding)
DROP TABLE IF EXISTS tasks CASCADE;
DROP TABLE IF EXISTS volunteers CASCADE;

-- ── VOLUNTEERS TABLE ────────────────────────────────────────────────
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE TABLE volunteers (
  id           UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  name         TEXT NOT NULL,
  phone        TEXT,
  skills       TEXT[] DEFAULT '{}',
  lat          DOUBLE PRECISION NOT NULL,
  lng          DOUBLE PRECISION NOT NULL,
  location     GEOGRAPHY(POINT, 4326),
  status       TEXT DEFAULT 'available'
                 CHECK (status IN ('available', 'assigned', 'unavailable')),
  current_task_id UUID,  -- FK added after tasks table exists
  language     TEXT DEFAULT 'en',
  joined_at    TIMESTAMPTZ DEFAULT NOW()
);

-- ── TASKS TABLE ─────────────────────────────────────────────────────
CREATE TABLE tasks (
  id                   UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  incident_id UUID,   -- FK will be added later after the incidents table exists

  title                TEXT NOT NULL,
  description          TEXT,
  required_skills      TEXT[] DEFAULT '{}',
  assigned_volunteer_id UUID REFERENCES volunteers(id) ON DELETE SET NULL,
  status               TEXT DEFAULT 'open'
                         CHECK (status IN ('open', 'assigned', 'complete')),
  priority             INTEGER DEFAULT 3 CHECK (priority BETWEEN 1 AND 5),
  lat                  DOUBLE PRECISION,
  lng                  DOUBLE PRECISION,
  location             GEOGRAPHY(POINT, 4326),
  created_at           TIMESTAMPTZ DEFAULT NOW(),
  completed_at         TIMESTAMPTZ
);

-- Add FK from volunteers.current_task_id → tasks.id now that tasks exists
ALTER TABLE volunteers
  ADD CONSTRAINT fk_current_task
  FOREIGN KEY (current_task_id) REFERENCES tasks(id) ON DELETE SET NULL;

-- ── RLS ─────────────────────────────────────────────────────────────
ALTER TABLE volunteers ENABLE ROW LEVEL SECURITY;
ALTER TABLE tasks      ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Allow all" ON volunteers FOR ALL USING (true);
CREATE POLICY "Allow all" ON tasks      FOR ALL USING (true);

-- ── REALTIME ────────────────────────────────────────────────────────
ALTER PUBLICATION supabase_realtime ADD TABLE volunteers;
ALTER PUBLICATION supabase_realtime ADD TABLE tasks;

-- ── SEED: 15 Realistic Volunteers Across India ──────────────────────
INSERT INTO volunteers (name, phone, skills, lat, lng, language, status) VALUES
  -- Medical (4)
  ('Dr. Anjali Menon',      '+919447001001', ARRAY['medical','first_aid'],                     8.5241, 76.9366, 'ml', 'available'),
  ('Suresh Babu',           '+919447001002', ARRAY['medical','communication'],                 13.0827, 80.2707, 'ta', 'available'),
  ('Priya Sharma',          '+919876543211', ARRAY['medical','coordination'],                  12.9716, 77.5946, 'kn', 'available'),
  ('Dr. Kavita Rao',        '+919447001003', ARRAY['medical','search_rescue'],                 17.3850, 78.4867, 'te', 'available'),
  -- Search & Rescue (3)
  ('Arjun Singh',           '+919447001004', ARRAY['search_rescue','driving'],                 28.6139, 77.2090, 'hi', 'available'),
  ('Sneha Mohanty',         '+919447001005', ARRAY['search_rescue','communication'],           20.2961, 85.8245, 'or', 'available'),
  ('Rajesh Gupta',          '+919447001006', ARRAY['search_rescue','logistics'],               26.1445, 91.7362, 'as', 'available'),
  -- Logistics (3)
  ('Ravi Kumar',            '+919876543210', ARRAY['logistics','driving'],                     12.9352, 77.6245, 'kn', 'available'),
  ('Mohammed Iqbal',        '+919447001007', ARRAY['logistics','communication'],               19.0760, 72.8777, 'hi', 'available'),
  ('Fatima Shaikh',         '+919447001008', ARRAY['logistics','driving'],                     23.0225, 72.5714, 'gu', 'available'),
  -- Communication (2)
  ('Ananya Bose',           '+919447001009', ARRAY['communication','coordination'],            22.5726, 88.3639, 'bn', 'available'),
  ('Vikram Nair',           '+919447001010', ARRAY['communication','first_aid'],               9.9312,  76.2673, 'ml', 'available'),
  -- Driving / Multi-skilled (3)
  ('Arjun Nair',            '+919876543212', ARRAY['logistics','driving'],                     13.0827, 80.2707, 'ta', 'available'),
  ('Deepa Pillai',          '+919447001011', ARRAY['driving','search_rescue','medical'],       10.8505, 76.2711, 'ml', 'available'),
  ('Karthik Sundaram',      '+919447001012', ARRAY['driving','logistics','communication'],     11.0168, 76.9558, 'ta', 'available')
;

-- Update location geometry for all volunteers
UPDATE volunteers SET location = ST_SetSRID(ST_MakePoint(lng, lat), 4326)::geography
WHERE location IS NULL;

-- ── SEED: 8 Starter Tasks linked to incidents ────────────────────────
-- These will be linked dynamically when demo_seed.py creates incidents.
-- We insert placeholder tasks with priority ordering for demo visibility.
INSERT INTO tasks (title, description, required_skills, status, priority, lat, lng) VALUES
  ('Medical Triage Camp Setup',     'Establish 50-bed triage unit at forward command post', ARRAY['medical','first_aid'],       'open', 5, 20.2961, 85.8245),
  ('Evacuation Route Clearing',     'Clear debris from NH16 to enable evacuation transport',ARRAY['search_rescue','driving'],   'open', 5, 20.5200, 86.0100),
  ('Food Depot Supply Run',         'Transport food rations from Bhubaneswar depot to camp', ARRAY['logistics','driving'],     'open', 4, 20.2961, 85.8245),
  ('Flood Victim Search Operation', 'Search flooded villages in Guwahati outskirts',        ARRAY['search_rescue'],            'open', 5, 26.1445, 91.7362),
  ('Emergency Radio Setup',         'Establish comms relay for field teams in Assam zone',  ARRAY['communication'],            'open', 3, 26.1500, 91.7500),
  ('Shelter Registration',          'Register evacuees at Chennai Stadium relief camp',      ARRAY['coordination'],             'open', 3, 13.0600, 80.2500),
  ('Medicine Distribution',         'Distribute ORS and fever medication in Kerala zones',  ARRAY['medical'],                  'open', 4, 9.9312,  76.2673),
  ('Volunteer Coordination Hub',    'Manage volunteer dispatch from central command',        ARRAY['coordination','communication'],'open',2,12.9716,77.5946)
;

-- Update location geometry for tasks
UPDATE tasks SET location = ST_SetSRID(ST_MakePoint(lng, lat), 4326)::geography
WHERE location IS NULL AND lat IS NOT NULL AND lng IS NOT NULL;
