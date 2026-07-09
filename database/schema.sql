-- SignTalk AI — PostgreSQL Database Schema
-- Version: 1.0.0

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================
-- Users (optional auth)
-- ============================================================
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email           VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name       VARCHAR(255),
    is_active       BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- User Settings
-- ============================================================
CREATE TABLE user_settings (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id                 UUID REFERENCES users(id) ON DELETE CASCADE,
    default_language        VARCHAR(10) DEFAULT 'en',
    tts_engine              VARCHAR(20) DEFAULT 'gtts',
    offline_mode            BOOLEAN DEFAULT FALSE,
    emergency_mode_enabled  BOOLEAN DEFAULT TRUE,
    created_at              TIMESTAMPTZ DEFAULT NOW(),
    updated_at              TIMESTAMPTZ DEFAULT NOW()
);

-- ============================================================
-- Detection Sessions
-- ============================================================
CREATE TABLE sessions (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID REFERENCES users(id) ON DELETE SET NULL,
    camera_source   VARCHAR(50),
    camera_type     VARCHAR(20) DEFAULT 'webcam',
    camera_url      TEXT,
    status          VARCHAR(20) DEFAULT 'active',
    started_at      TIMESTAMPTZ DEFAULT NOW(),
    ended_at        TIMESTAMPTZ
);

CREATE INDEX idx_sessions_user_id ON sessions(user_id);
CREATE INDEX idx_sessions_status ON sessions(status);

-- ============================================================
-- Conversation History
-- ============================================================
CREATE TABLE conversation_history (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id          UUID REFERENCES sessions(id) ON DELETE SET NULL,
    user_id             UUID REFERENCES users(id) ON DELETE SET NULL,
    timestamp           TIMESTAMPTZ DEFAULT NOW(),
    detected_words      TEXT[] NOT NULL,
    raw_sequence        TEXT NOT NULL,
    generated_sentence  TEXT NOT NULL,
    translated_sentence TEXT,
    language            VARCHAR(10) DEFAULT 'en',
    confidence_avg      FLOAT,
    audio_file_path     TEXT,
    is_emergency        BOOLEAN DEFAULT FALSE,
    created_at          TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_history_session_id ON conversation_history(session_id);
CREATE INDEX idx_history_user_id ON conversation_history(user_id);
CREATE INDEX idx_history_timestamp ON conversation_history(timestamp DESC);
CREATE INDEX idx_history_language ON conversation_history(language);

-- ============================================================
-- Video Processing Jobs
-- ============================================================
CREATE TABLE video_jobs (
    id                          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id                     UUID REFERENCES users(id) ON DELETE SET NULL,
    original_filename           VARCHAR(500) NOT NULL,
    file_path                   TEXT NOT NULL,
    status                      VARCHAR(20) DEFAULT 'pending',
    language                    VARCHAR(10) DEFAULT 'en',
    results                     JSONB,
    error_message               TEXT,
    estimated_duration_seconds  INTEGER,
    created_at                  TIMESTAMPTZ DEFAULT NOW(),
    completed_at                TIMESTAMPTZ
);

CREATE INDEX idx_video_jobs_status ON video_jobs(status);
CREATE INDEX idx_video_jobs_user_id ON video_jobs(user_id);

-- ============================================================
-- Emergency Alerts
-- ============================================================
CREATE TABLE emergency_alerts (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id          UUID REFERENCES sessions(id) ON DELETE SET NULL,
    user_id             UUID REFERENCES users(id) ON DELETE SET NULL,
    alert_type          VARCHAR(50) NOT NULL,
    gesture_sequence    TEXT[] NOT NULL,
    message             TEXT,
    location_lat        DOUBLE PRECISION,
    location_lng        DOUBLE PRECISION,
    status              VARCHAR(20) DEFAULT 'active',
    notified_contacts   TEXT[],
    created_at          TIMESTAMPTZ DEFAULT NOW(),
    resolved_at         TIMESTAMPTZ
);

CREATE INDEX idx_emergency_status ON emergency_alerts(status);
CREATE INDEX idx_emergency_created ON emergency_alerts(created_at DESC);

-- ============================================================
-- Emergency Gesture Definitions
-- ============================================================
CREATE TABLE emergency_gestures (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    gesture_sequence TEXT[] NOT NULL,
    alert_type      VARCHAR(50) NOT NULL,
    message_template TEXT NOT NULL,
    is_active       BOOLEAN DEFAULT TRUE
);

INSERT INTO emergency_gestures (name, gesture_sequence, alert_type, message_template) VALUES
    ('General Emergency', ARRAY['HELP', 'HELP', 'HELP'], 'general_emergency', 'Emergency alert: User needs immediate help'),
    ('Medical Emergency', ARRAY['DOCTOR', 'QUICK'], 'medical_emergency', 'Medical emergency: User needs a doctor immediately'),
    ('Security Alert', ARRAY['POLICE', 'HELP'], 'security_alert', 'Security alert: User needs police assistance');

-- ============================================================
-- TTS Audio Cache
-- ============================================================
CREATE TABLE tts_audio_cache (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    text_hash       VARCHAR(64) NOT NULL,
    language        VARCHAR(10) NOT NULL,
    engine          VARCHAR(20) NOT NULL,
    file_path       TEXT NOT NULL,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(text_hash, language, engine)
);

CREATE INDEX idx_tts_cache_hash ON tts_audio_cache(text_hash);

-- ============================================================
-- Sign Vocabulary (ISL)
-- ============================================================
CREATE TABLE sign_vocabulary (
    id              SERIAL PRIMARY KEY,
    sign_name       VARCHAR(100) NOT NULL UNIQUE,
    category        VARCHAR(50) NOT NULL,
    description     TEXT,
    is_emergency    BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

INSERT INTO sign_vocabulary (sign_name, category) VALUES
    ('A', 'alphabet'), ('B', 'alphabet'), ('C', 'alphabet'),
    ('D', 'alphabet'), ('E', 'alphabet'), ('F', 'alphabet'),
    ('G', 'alphabet'), ('H', 'alphabet'), ('I', 'alphabet'),
    ('J', 'alphabet'), ('K', 'alphabet'), ('L', 'alphabet'),
    ('M', 'alphabet'), ('N', 'alphabet'), ('O', 'alphabet'),
    ('P', 'alphabet'), ('Q', 'alphabet'), ('R', 'alphabet'),
    ('S', 'alphabet'), ('T', 'alphabet'), ('U', 'alphabet'),
    ('V', 'alphabet'), ('W', 'alphabet'), ('X', 'alphabet'),
    ('Y', 'alphabet'), ('Z', 'alphabet'),
    ('WATER', 'word'), ('HELP', 'word'), ('DOCTOR', 'word'),
    ('FOOD', 'word'), ('YES', 'word'), ('NO', 'word'),
    ('THANK_YOU', 'word'), ('PLEASE', 'word'), ('SORRY', 'word'),
    ('HELLO', 'word'), ('GOODBYE', 'word'), ('NEED', 'word'),
    ('WANT', 'word'), ('PAIN', 'word'), ('QUICK', 'word'),
    ('POLICE', 'word'), ('HUNGRY', 'word'), ('TIRED', 'word');

-- ============================================================
-- Updated_at trigger
-- ============================================================
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();

CREATE TRIGGER trg_user_settings_updated_at
    BEFORE UPDATE ON user_settings
    FOR EACH ROW EXECUTE FUNCTION update_updated_at();
