-- Create anonymous_chats table for storing individual chats without authentication
-- Run this script in your PostgreSQL database

CREATE TABLE IF NOT EXISTS anonymous_chats (
    id SERIAL PRIMARY KEY,
    chat_id VARCHAR(100) UNIQUE NOT NULL,
    query TEXT NOT NULL,
    route VARCHAR(50) NOT NULL,
    answer JSONB NOT NULL,
    evidence JSONB,
    sources JSONB,
    trace_id VARCHAR(100),
    duration_ms DOUBLE PRECISION,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ip_address VARCHAR(45),
    user_agent VARCHAR(500),
    pii_detected BOOLEAN DEFAULT FALSE,
    cached BOOLEAN DEFAULT FALSE
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_anonymous_chats_chat_id ON anonymous_chats(chat_id);
CREATE INDEX IF NOT EXISTS idx_anonymous_chats_trace_id ON anonymous_chats(trace_id);
CREATE INDEX IF NOT EXISTS idx_anonymous_chats_created_at ON anonymous_chats(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_anonymous_chats_route ON anonymous_chats(route);
CREATE INDEX IF NOT EXISTS idx_anonymous_chats_query ON anonymous_chats USING gin(to_tsvector('english', query));

-- Grant permissions (adjust role name as needed)
-- GRANT SELECT, INSERT, UPDATE, DELETE ON anonymous_chats TO irium;
-- GRANT USAGE, SELECT ON SEQUENCE anonymous_chats_id_seq TO irium;

COMMENT ON TABLE anonymous_chats IS 'Stores individual chat interactions without requiring user authentication';
COMMENT ON COLUMN anonymous_chats.chat_id IS 'Unique identifier for the chat';
COMMENT ON COLUMN anonymous_chats.query IS 'User query text';
COMMENT ON COLUMN anonymous_chats.route IS 'Research route used: SIMPLE, VERIFICATION, or COMPLEX';
COMMENT ON COLUMN anonymous_chats.answer IS 'Structured answer with sections (JSON)';
COMMENT ON COLUMN anonymous_chats.evidence IS 'Evidence items supporting the answer (JSON array)';
COMMENT ON COLUMN anonymous_chats.sources IS 'Source citations (JSON array)';
COMMENT ON COLUMN anonymous_chats.trace_id IS 'Trace ID for debugging and observability';
COMMENT ON COLUMN anonymous_chats.duration_ms IS 'Response generation time in milliseconds';
COMMENT ON COLUMN anonymous_chats.ip_address IS 'Optional IP address of the requester';
COMMENT ON COLUMN anonymous_chats.user_agent IS 'Optional browser user agent string';
COMMENT ON COLUMN anonymous_chats.pii_detected IS 'Whether PII was detected in the query';
COMMENT ON COLUMN anonymous_chats.cached IS 'Whether the response was served from cache';
