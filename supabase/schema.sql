-- =============================================================================
-- LiRa — Learner Information and Registration Assistant
-- Supabase PostgreSQL Schema, Constraints, Indexes, and Row Level Security
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. Users & Profiles
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(180) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    role VARCHAR(30) NOT NULL CHECK (role IN ('STUDENT', 'ADMIN', 'COUNSELLOR')),
    account_status VARCHAR(30) NOT NULL DEFAULT 'ACTIVE' CHECK (account_status IN ('ACTIVE', 'SUSPENDED', 'PENDING_VERIFICATION')),
    consent_accepted BOOLEAN NOT NULL DEFAULT FALSE,
    ai_consent_accepted BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS student_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    phone VARCHAR(30),
    date_of_birth DATE,
    city VARCHAR(100),
    state VARCHAR(100),
    category_quota VARCHAR(50) NOT NULL DEFAULT 'GENERAL',
    preferred_admission_route VARCHAR(80) DEFAULT 'UG_ENGINEERING',
    preferred_locations VARCHAR(255),
    career_interests TEXT,
    privacy_notice_version VARCHAR(30),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS academic_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
    board_or_university VARCHAR(150) NOT NULL,
    qualification VARCHAR(100) NOT NULL,
    passing_year INTEGER NOT NULL CHECK (passing_year >= 1980 AND passing_year <= 2035),
    grading_scale VARCHAR(40) NOT NULL CHECK (grading_scale IN ('PERCENTAGE', 'CGPA_10', 'RANK', 'GRADE')),
    overall_score DOUBLE PRECISION,
    max_score DOUBLE PRECISION,
    rank_value INTEGER,
    result_status VARCHAR(30) NOT NULL DEFAULT 'PASSED' CHECK (result_status IN ('PASSED', 'APPEARING', 'COMPARTMENT', 'FAILED')),
    provenance VARCHAR(30) NOT NULL DEFAULT 'SELF_DECLARED' CHECK (provenance IN ('SELF_DECLARED', 'DOCUMENT_EXTRACTED', 'VERIFIED')),
    confirmed_by_student BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS subject_marks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    academic_record_id UUID NOT NULL REFERENCES academic_records(id) ON DELETE CASCADE,
    subject_name VARCHAR(120) NOT NULL,
    obtained_marks DOUBLE PRECISION,
    max_marks DOUBLE PRECISION NOT NULL CHECK (max_marks > 0),
    grade VARCHAR(20),
    provenance VARCHAR(30) NOT NULL DEFAULT 'SELF_DECLARED' CHECK (provenance IN ('SELF_DECLARED', 'DOCUMENT_EXTRACTED', 'VERIFIED'))
);

CREATE TABLE IF NOT EXISTS student_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
    document_type VARCHAR(50) NOT NULL CHECK (document_type IN ('MARKS_CARD', 'TRANSCRIPT', 'IDENTITY_PROOF', 'CATEGORY_CERTIFICATE', 'OTHER')),
    original_filename VARCHAR(255) NOT NULL,
    mime_type VARCHAR(120) NOT NULL,
    file_size_bytes BIGINT NOT NULL CHECK (file_size_bytes > 0),
    sha256_checksum VARCHAR(64),
    storage_reference VARCHAR(500) NOT NULL,
    verification_status VARCHAR(30) NOT NULL DEFAULT 'UPLOADED' CHECK (verification_status IN ('UPLOADED', 'PENDING_REVIEW', 'VERIFIED', 'REJECTED', 'MISMATCHED')),
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Domains, Colleges & Courses
CREATE TABLE IF NOT EXISTS domains (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(40) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    description TEXT,
    key_subjects VARCHAR(255),
    active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS colleges (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(40) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    campus VARCHAR(120),
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100) NOT NULL,
    institution_type VARCHAR(50) NOT NULL CHECK (institution_type IN ('GOVERNMENT', 'AUTONOMOUS', 'PRIVATE', 'DEEMED')),
    admission_authority VARCHAR(120) NOT NULL,
    official_website VARCHAR(300) NOT NULL,
    source_reference VARCHAR(200) NOT NULL,
    last_verified_at DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS courses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    college_id UUID NOT NULL REFERENCES colleges(id) ON DELETE CASCADE,
    domain_id UUID NOT NULL REFERENCES domains(id),
    code VARCHAR(50) NOT NULL,
    name VARCHAR(180) NOT NULL,
    degree_level VARCHAR(50) NOT NULL,
    admission_route VARCHAR(80) NOT NULL,
    min_percentage DOUBLE PRECISION,
    required_subjects VARCHAR(255),
    annual_fee_inr INTEGER,
    fee_verified BOOLEAN NOT NULL DEFAULT FALSE,
    official_course_url VARCHAR(300),
    last_verified_at DATE NOT NULL
);

-- 3. Assessments & Results
CREATE TABLE IF NOT EXISTS assessments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(180) NOT NULL,
    description TEXT,
    version VARCHAR(30) NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
    active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    assessment_id UUID NOT NULL REFERENCES assessments(id) ON DELETE CASCADE,
    domain_id UUID NOT NULL REFERENCES domains(id),
    section_name VARCHAR(100) NOT NULL,
    prompt TEXT NOT NULL,
    option_a VARCHAR(300) NOT NULL,
    option_b VARCHAR(300) NOT NULL,
    option_c VARCHAR(300) NOT NULL,
    option_d VARCHAR(300) NOT NULL,
    correct_option VARCHAR(1) NOT NULL CHECK (correct_option IN ('A', 'B', 'C', 'D')),
    marks INTEGER NOT NULL DEFAULT 1 CHECK (marks > 0),
    display_order INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS assessment_attempts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    assessment_id UUID NOT NULL REFERENCES assessments(id),
    student_id UUID NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
    status VARCHAR(30) NOT NULL DEFAULT 'IN_PROGRESS' CHECK (status IN ('IN_PROGRESS', 'SUBMITTED', 'EXPIRED')),
    idempotency_key VARCHAR(100) UNIQUE,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    submitted_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS answers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    attempt_id UUID NOT NULL REFERENCES assessment_attempts(id) ON DELETE CASCADE,
    question_id UUID NOT NULL REFERENCES questions(id),
    selected_option VARCHAR(1) CHECK (selected_option IN ('A', 'B', 'C', 'D')),
    UNIQUE (attempt_id, question_id)
);

CREATE TABLE IF NOT EXISTS assessment_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    attempt_id UUID NOT NULL UNIQUE REFERENCES assessment_attempts(id) ON DELETE CASCADE,
    total_score DOUBLE PRECISION NOT NULL,
    max_score DOUBLE PRECISION NOT NULL,
    percentage DOUBLE PRECISION NOT NULL,
    domain_scores_json TEXT NOT NULL,
    strengths_summary TEXT NOT NULL,
    improvement_areas TEXT NOT NULL,
    calculated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Cutoff Datasets & Records
CREATE TABLE IF NOT EXISTS cutoff_datasets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    version_label VARCHAR(60) NOT NULL UNIQUE,
    admission_authority VARCHAR(120) NOT NULL,
    academic_year INTEGER NOT NULL,
    source_name VARCHAR(200) NOT NULL,
    imported_by UUID REFERENCES users(id),
    imported_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS cutoff_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_id UUID NOT NULL REFERENCES cutoff_datasets(id) ON DELETE CASCADE,
    cutoff_year INTEGER NOT NULL,
    admission_authority VARCHAR(120) NOT NULL,
    round_name VARCHAR(60) NOT NULL,
    college_id UUID NOT NULL REFERENCES colleges(id),
    course_id UUID NOT NULL REFERENCES courses(id),
    category_quota VARCHAR(50) NOT NULL,
    score_type VARCHAR(30) NOT NULL CHECK (score_type IN ('PERCENTAGE', 'RANK', 'CGPA_10')),
    cutoff_value DOUBLE PRECISION NOT NULL,
    source_reference VARCHAR(200) NOT NULL,
    imported_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Recommendations & Shortlists
CREATE TABLE IF NOT EXISTS recommendations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
    ruleset_version VARCHAR(40) NOT NULL,
    cutoff_dataset_version VARCHAR(60),
    generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS recommendation_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    recommendation_id UUID NOT NULL REFERENCES recommendations(id) ON DELETE CASCADE,
    course_id UUID NOT NULL REFERENCES courses(id),
    eligibility_status VARCHAR(30) NOT NULL CHECK (eligibility_status IN ('MEETS', 'DOES_NOT_MEET', 'CANNOT_DETERMINE')),
    strength_alignment VARCHAR(30) NOT NULL CHECK (strength_alignment IN ('STRONG', 'MODERATE', 'DEVELOPING')),
    suitability_score DOUBLE PRECISION NOT NULL,
    cutoff_comparison VARCHAR(30) NOT NULL CHECK (cutoff_comparison IN ('ABOVE', 'NEAR', 'BELOW', 'NO_COMPARABLE_RECORD')),
    cutoff_context TEXT,
    explanation TEXT NOT NULL,
    missing_data_notes TEXT
);

CREATE TABLE IF NOT EXISTS shortlists (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL UNIQUE REFERENCES student_profiles(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS shortlist_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shortlist_id UUID NOT NULL REFERENCES shortlists(id) ON DELETE CASCADE,
    course_id UUID NOT NULL REFERENCES courses(id),
    priority_order INTEGER NOT NULL DEFAULT 1,
    notes VARCHAR(500),
    added_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (shortlist_id, course_id)
);

-- 6. Registration Applications & Checklists
CREATE TABLE IF NOT EXISTS registration_applications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
    course_id UUID NOT NULL REFERENCES courses(id),
    status VARCHAR(40) NOT NULL DEFAULT 'DRAFT' CHECK (status IN (
        'DRAFT', 'DETAILS_PENDING', 'DOCUMENTS_PENDING', 'READY_FOR_REVIEW',
        'SUBMITTED', 'UNDER_REVIEW', 'ACTION_REQUIRED', 'ACCEPTED', 'REJECTED', 'WITHDRAWN'
    )),
    student_confirmed_submission BOOLEAN NOT NULL DEFAULT FALSE,
    official_portal_url VARCHAR(300),
    counsellor_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS registration_tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    application_id UUID NOT NULL REFERENCES registration_applications(id) ON DELETE CASCADE,
    title VARCHAR(180) NOT NULL,
    description TEXT,
    required BOOLEAN NOT NULL DEFAULT TRUE,
    completed BOOLEAN NOT NULL DEFAULT FALSE,
    due_date DATE,
    completed_at TIMESTAMPTZ
);

-- 7. Audit & AI Assistant Logs
CREATE TABLE IF NOT EXISTS audit_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_email VARCHAR(180) NOT NULL,
    actor_role VARCHAR(30) NOT NULL,
    action VARCHAR(80) NOT NULL,
    entity_type VARCHAR(80) NOT NULL,
    entity_id VARCHAR(80) NOT NULL,
    details TEXT,
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ai_conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id UUID NOT NULL REFERENCES student_profiles(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ai_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES ai_conversations(id) ON DELETE CASCADE,
    sender VARCHAR(20) NOT NULL CHECK (sender IN ('USER', 'ASSISTANT')),
    content TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_academic_records_student ON academic_records(student_id);
CREATE INDEX IF NOT EXISTS idx_student_documents_student ON student_documents(student_id);
CREATE INDEX IF NOT EXISTS idx_cutoff_records_lookup ON cutoff_records(course_id, category_quota, score_type, cutoff_year);
CREATE INDEX IF NOT EXISTS idx_recommendations_student ON recommendations(student_id, generated_at DESC);
CREATE INDEX IF NOT EXISTS idx_registrations_student ON registration_applications(student_id);
CREATE INDEX IF NOT EXISTS idx_audit_events_occurred ON audit_events(occurred_at DESC);

-- =============================================================================
-- Row Level Security (Supabase)
-- =============================================================================
ALTER TABLE student_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE academic_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE subject_marks ENABLE ROW LEVEL SECURITY;
ALTER TABLE student_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE assessment_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE answers ENABLE ROW LEVEL SECURITY;
ALTER TABLE assessment_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE recommendations ENABLE ROW LEVEL SECURITY;
ALTER TABLE recommendation_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE shortlists ENABLE ROW LEVEL SECURITY;
ALTER TABLE shortlist_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE registration_applications ENABLE ROW LEVEL SECURITY;
ALTER TABLE registration_tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_messages ENABLE ROW LEVEL SECURITY;

-- Example RLS policies for Supabase authenticated JWTs (backend service-role bypasses RLS):
DROP POLICY IF EXISTS student_own_profile ON student_profiles;
CREATE POLICY student_own_profile ON student_profiles
    FOR ALL USING (user_id = auth.uid());

DROP POLICY IF EXISTS student_own_documents ON student_documents;
CREATE POLICY student_own_documents ON student_documents
    FOR ALL USING (student_id IN (SELECT id FROM student_profiles WHERE user_id = auth.uid()));
