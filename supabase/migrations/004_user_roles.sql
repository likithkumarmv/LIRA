-- ====================================================================
-- LIRA — Migration 004: User Roles Table
-- ====================================================================

DROP TABLE IF EXISTS user_roles CASCADE;

CREATE TABLE user_roles (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id UUID NOT NULL,
  role VARCHAR(20) NOT NULL CHECK (role IN ('OPERATOR', 'FIELD_RESPONDER', 'AGENCY_ADMIN')),
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable realtime for user roles audit
ALTER PUBLICATION supabase_realtime ADD TABLE user_roles;

-- RLS policy (allow select and insert)
ALTER TABLE user_roles ENABLE ROW LEVEL SECURITY;
CREATE POLICY "anyone can select user roles" ON user_roles FOR SELECT USING (true);
CREATE POLICY "anyone can insert user roles" ON user_roles FOR INSERT WITH CHECK (true);
