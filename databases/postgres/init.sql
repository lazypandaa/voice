-- Voice Assistant Database Initialization
-- This script sets up the initial database schema

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create users table
CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(255) PRIMARY KEY,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    language_preference VARCHAR(10) DEFAULT 'en',
    location_data JSONB,
    metadata JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT true
);

-- Create conversations table
CREATE TABLE IF NOT EXISTS conversations (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(255) REFERENCES users(user_id) ON DELETE CASCADE,
    session_id VARCHAR(255),
    user_text TEXT NOT NULL,
    assistant_text TEXT NOT NULL,
    intent VARCHAR(100),
    confidence FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    response_time_ms INTEGER,
    language VARCHAR(10) DEFAULT 'en',
    audio_url TEXT,
    processing_time_ms INTEGER
);

-- Create user feedback table
CREATE TABLE IF NOT EXISTS user_feedback (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR(255) REFERENCES users(user_id) ON DELETE CASCADE,
    conversation_id INTEGER REFERENCES conversations(id) ON DELETE CASCADE,
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    feedback_text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create system metrics table
CREATE TABLE IF NOT EXISTS system_metrics (
    id SERIAL PRIMARY KEY,
    metric_name VARCHAR(100) NOT NULL,
    metric_value FLOAT NOT NULL,
    metric_unit VARCHAR(20),
    tags JSONB DEFAULT '{}',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create government schemes table
CREATE TABLE IF NOT EXISTS government_schemes (
    id SERIAL PRIMARY KEY,
    scheme_name VARCHAR(255) NOT NULL,
    scheme_code VARCHAR(100) UNIQUE,
    description TEXT,
    eligibility_criteria TEXT,
    benefits TEXT,
    application_process TEXT,
    contact_info JSONB,
    official_website TEXT,
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT true,
    category VARCHAR(100),
    target_audience VARCHAR(255)
);

-- Create scheme documents table
CREATE TABLE IF NOT EXISTS scheme_documents (
    id SERIAL PRIMARY KEY,
    scheme_id INTEGER REFERENCES government_schemes(id) ON DELETE CASCADE,
    document_type VARCHAR(100),
    document_url TEXT,
    document_content TEXT,
    language VARCHAR(10) DEFAULT 'en',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_conversations_user_id ON conversations(user_id);
CREATE INDEX IF NOT EXISTS idx_conversations_created_at ON conversations(created_at);
CREATE INDEX IF NOT EXISTS idx_conversations_intent ON conversations(intent);
CREATE INDEX IF NOT EXISTS idx_conversations_session_id ON conversations(session_id);

CREATE INDEX IF NOT EXISTS idx_system_metrics_name_created ON system_metrics(metric_name, created_at);
CREATE INDEX IF NOT EXISTS idx_system_metrics_created_at ON system_metrics(created_at);

CREATE INDEX IF NOT EXISTS idx_government_schemes_category ON government_schemes(category);
CREATE INDEX IF NOT EXISTS idx_government_schemes_active ON government_schemes(is_active);
CREATE INDEX IF NOT EXISTS idx_government_schemes_name_trgm ON government_schemes USING gin(scheme_name gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_scheme_documents_scheme_id ON scheme_documents(scheme_id);
CREATE INDEX IF NOT EXISTS idx_scheme_documents_language ON scheme_documents(language);

-- Create full-text search indexes
CREATE INDEX IF NOT EXISTS idx_conversations_user_text_fts ON conversations USING gin(to_tsvector('english', user_text));
CREATE INDEX IF NOT EXISTS idx_conversations_assistant_text_fts ON conversations USING gin(to_tsvector('english', assistant_text));

CREATE INDEX IF NOT EXISTS idx_government_schemes_description_fts ON government_schemes USING gin(to_tsvector('english', description));
CREATE INDEX IF NOT EXISTS idx_government_schemes_benefits_fts ON government_schemes USING gin(to_tsvector('english', benefits));

-- Insert sample government schemes
INSERT INTO government_schemes (scheme_name, scheme_code, description, eligibility_criteria, benefits, application_process, category, target_audience) VALUES
('Pradhan Mantri Kisan Samman Nidhi', 'PM_KISAN', 'Income support scheme for farmers', 'Small and marginal farmers with landholding up to 2 hectares', 'Rs. 6,000 per year in three equal installments', 'Online registration through PM Kisan portal or visit local agriculture office', 'Agriculture', 'Small and marginal farmers'),
('Ayushman Bharat Pradhan Mantri Jan Arogya Yojana', 'AB_PMJAY', 'Health insurance scheme for poor and vulnerable families', 'Families identified in SECC database', 'Health insurance coverage up to Rs. 5 lakh per family per year', 'Check eligibility on Ayushman Bharat website or call 14555', 'Health', 'Poor and vulnerable families'),
('Mahatma Gandhi National Rural Employment Guarantee Act', 'MGNREGA', 'Employment guarantee scheme for rural households', 'Adult members of rural households willing to do unskilled manual work', '100 days of wage employment per year', 'Register at local Gram Panchayat to get job card', 'Employment', 'Rural households'),
('Pradhan Mantri Mudra Yojana', 'PM_MUDRA', 'Micro finance scheme for small businesses', 'Non-corporate, non-farm small/micro enterprises', 'Loans up to Rs. 10 lakh without collateral', 'Apply through participating banks, NBFCs, or MFIs', 'Financial Services', 'Small and micro enterprises'),
('Pradhan Mantri Jan Dhan Yojana', 'PM_JDY', 'Financial inclusion scheme', 'All Indian citizens above 10 years of age', 'Zero balance savings account, overdraft facility, insurance', 'Visit any bank branch with required documents', 'Financial Services', 'Unbanked population'),
('Pradhan Mantri Fasal Bima Yojana', 'PM_FBY', 'Crop insurance scheme', 'All farmers growing notified crops', 'Comprehensive crop insurance with affordable premium', 'Apply through Common Service Centres or online portal', 'Agriculture', 'All farmers'),
('Soil Health Card Scheme', 'SHC', 'Soil testing and recommendation scheme', 'All farmers', 'Soil health card with nutrient status and recommendations', 'Contact local agriculture department or soil testing lab', 'Agriculture', 'All farmers'),
('Pradhan Mantri Poshan Shakti Nirman', 'PM_POSHAN', 'Nutrition scheme for school children', 'Children studying in government and government-aided schools', 'Hot cooked meal and take-home rations', 'Automatic enrollment for eligible children', 'Education', 'School children'),
('Digital India', 'DIGITAL_INDIA', 'Digital transformation initiative', 'All Indian citizens', 'Digital services, infrastructure, and literacy', 'Access through various digital platforms and centers', 'Education', 'All citizens'),
('Skill India Mission', 'SKILL_INDIA', 'Skill development and training program', 'Youth and working professionals', 'Skill training, certification, and placement assistance', 'Register through Skill India portal or training centers', 'Employment', 'Youth and professionals')
ON CONFLICT (scheme_code) DO NOTHING;

-- Create views for common queries
CREATE OR REPLACE VIEW conversation_summary AS
SELECT 
    c.user_id,
    COUNT(*) as total_conversations,
    COUNT(DISTINCT c.session_id) as total_sessions,
    AVG(c.confidence) as avg_confidence,
    AVG(c.response_time_ms) as avg_response_time,
    COUNT(DISTINCT c.intent) as unique_intents,
    MAX(c.created_at) as last_conversation
FROM conversations c
GROUP BY c.user_id;

CREATE OR REPLACE VIEW popular_intents AS
SELECT 
    intent,
    COUNT(*) as usage_count,
    AVG(confidence) as avg_confidence
FROM conversations 
WHERE intent IS NOT NULL
GROUP BY intent
ORDER BY usage_count DESC;

-- Create functions for common operations
CREATE OR REPLACE FUNCTION update_user_last_active(p_user_id VARCHAR)
RETURNS VOID AS $$
BEGIN
    UPDATE users 
    SET last_active = CURRENT_TIMESTAMP 
    WHERE user_id = p_user_id;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION get_user_conversation_stats(p_user_id VARCHAR)
RETURNS TABLE(
    total_conversations BIGINT,
    total_sessions BIGINT,
    avg_confidence NUMERIC,
    avg_response_time NUMERIC,
    unique_intents BIGINT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        COUNT(*) as total_conversations,
        COUNT(DISTINCT session_id) as total_sessions,
        AVG(confidence) as avg_confidence,
        AVG(response_time_ms) as avg_response_time,
        COUNT(DISTINCT intent) as unique_intents
    FROM conversations 
    WHERE user_id = p_user_id;
END;
$$ LANGUAGE plpgsql;

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO voice_user;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO voice_user;
GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA public TO voice_user;
