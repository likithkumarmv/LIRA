-- ====================================================================
-- LIRA — Migration 003: Citizen Feedback Table
-- ====================================================================

-- Drop table if re-running (optional)
DROP TABLE IF EXISTS citizen_feedback CASCADE;

CREATE TABLE citizen_feedback (
  id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
  report_id UUID NOT NULL REFERENCES citizen_reports(id) ON DELETE CASCADE,
  was_helpful BOOLEAN NOT NULL,
  response_rating INTEGER CHECK (response_rating >= 1 AND response_rating <= 5),
  comment TEXT,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable realtime for feedback (optional, for admin dashboards)
ALTER PUBLICATION supabase_realtime ADD TABLE citizen_feedback;

-- RLS policy (allow the report owner to insert feedback)
ALTER TABLE citizen_feedback ENABLE ROW LEVEL SECURITY;
CREATE POLICY "owner can insert feedback" ON citizen_feedback FOR INSERT WITH CHECK (true);
