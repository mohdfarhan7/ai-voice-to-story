-- =====================================================
-- MICHELANGLO COMPLETE DATABASE SETUP
-- Based on app.py models and existing migrations
-- =====================================================

-- Database: michelanglodatabase
-- User: aitechnotech
-- Password: TECH@#aitechnotech2020

-- =====================================================
-- 1. CREATE DATABASE AND USER (Run as PostgreSQL superuser)
-- =====================================================

-- Create database
CREATE DATABASE michelanglodatabase;

-- Create user
CREATE USER aitechnotech WITH PASSWORD 'TECH@#aitechnotech2020';

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE michelanglodatabase TO aitechnotech;
GRANT CREATE ON DATABASE michelanglodatabase TO aitechnotech;

-- Connect to the database
\c michelanglodatabase;

-- =====================================================
-- 2. CREATE TABLES
-- =====================================================

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    user_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    mobile VARCHAR(20) UNIQUE,
    password VARCHAR(100) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    is_admin BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    otp VARCHAR(6),
    otp_expiration TIMESTAMP,
    country_code VARCHAR(10),
    fcm_token VARCHAR(255),
    profile_photo VARCHAR(255)
);

-- Audio files table
CREATE TABLE IF NOT EXISTS audio_files (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    file_name VARCHAR(255) NOT NULL,
    file_path VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    audio_id VARCHAR(255) NOT NULL,
    is_combined BOOLEAN DEFAULT FALSE,
    expires_at TIMESTAMP,
    original_audio_ids VARCHAR(255),
    new_title VARCHAR(255)
);

-- Audio transcriptions table
CREATE TABLE IF NOT EXISTS audio_transcriptions (
    id SERIAL PRIMARY KEY,
    audio_file_id INTEGER UNIQUE REFERENCES audio_files(id) ON DELETE CASCADE,
    transcription TEXT,
    screenplay TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Drafts table
CREATE TABLE IF NOT EXISTS drafts (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    subtitle VARCHAR(255),
    content TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Finished stories table
CREATE TABLE IF NOT EXISTS finished_stories (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    audio_id INTEGER REFERENCES audio_files(id) ON DELETE SET NULL,
    title VARCHAR(255) NOT NULL,
    subtitle VARCHAR(255),
    transcription TEXT NOT NULL,
    screenplay TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Support requests table
CREATE TABLE IF NOT EXISTS support_requests (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL,
    details TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) DEFAULT 'pending'
);

-- Scene creations table
CREATE TABLE IF NOT EXISTS scene_creations (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    audio_id INTEGER NOT NULL REFERENCES audio_files(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    ai_generated_title VARCHAR(255) NOT NULL,
    transcription TEXT NOT NULL,
    screenplay TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Subscriptions table
CREATE TABLE IF NOT EXISTS subscriptions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan_type VARCHAR(50) NOT NULL,
    price INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    features TEXT NOT NULL,
    start_date TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    end_date TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Notifications table
CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    body TEXT NOT NULL,
    sent_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) DEFAULT 'sent'
);

-- Payments table
CREATE TABLE IF NOT EXISTS payments (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    payment_intent_id VARCHAR(255) UNIQUE NOT NULL,
    amount INTEGER NOT NULL,
    currency VARCHAR(10) NOT NULL,
    status VARCHAR(50) NOT NULL,
    created TIMESTAMP NOT NULL,
    receipt_url VARCHAR(255),
    subscription_type VARCHAR(50),
    payment_method VARCHAR(100),
    stripe_customer_id VARCHAR(255),
    subscription_id VARCHAR(255)
);

-- =====================================================
-- 3. CREATE INDEXES FOR PERFORMANCE
-- =====================================================

-- Users table indexes
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_mobile ON users(mobile);
CREATE INDEX IF NOT EXISTS idx_users_created_at ON users(created_at);
CREATE INDEX IF NOT EXISTS idx_users_is_active ON users(is_active);
CREATE INDEX IF NOT EXISTS idx_users_is_admin ON users(is_admin);

-- Audio files table indexes
CREATE INDEX IF NOT EXISTS idx_audio_files_user_id ON audio_files(user_id);
CREATE INDEX IF NOT EXISTS idx_audio_files_created_at ON audio_files(created_at);
CREATE INDEX IF NOT EXISTS idx_audio_files_audio_id ON audio_files(audio_id);
CREATE INDEX IF NOT EXISTS idx_audio_files_is_combined ON audio_files(is_combined);
CREATE INDEX IF NOT EXISTS idx_audio_files_expires_at ON audio_files(expires_at);

-- Audio transcriptions table indexes
CREATE INDEX IF NOT EXISTS idx_audio_transcriptions_audio_file_id ON audio_transcriptions(audio_file_id);
CREATE INDEX IF NOT EXISTS idx_audio_transcriptions_created_at ON audio_transcriptions(created_at);
CREATE INDEX IF NOT EXISTS idx_audio_transcriptions_updated_at ON audio_transcriptions(updated_at);

-- Drafts table indexes
CREATE INDEX IF NOT EXISTS idx_drafts_user_id ON drafts(user_id);
CREATE INDEX IF NOT EXISTS idx_drafts_created_at ON drafts(created_at);
CREATE INDEX IF NOT EXISTS idx_drafts_updated_at ON drafts(updated_at);

-- Finished stories table indexes
CREATE INDEX IF NOT EXISTS idx_finished_stories_user_id ON finished_stories(user_id);
CREATE INDEX IF NOT EXISTS idx_finished_stories_audio_id ON finished_stories(audio_id);
CREATE INDEX IF NOT EXISTS idx_finished_stories_created_at ON finished_stories(created_at);
CREATE INDEX IF NOT EXISTS idx_finished_stories_updated_at ON finished_stories(updated_at);

-- Support requests table indexes
CREATE INDEX IF NOT EXISTS idx_support_requests_user_id ON support_requests(user_id);
CREATE INDEX IF NOT EXISTS idx_support_requests_created_at ON support_requests(created_at);
CREATE INDEX IF NOT EXISTS idx_support_requests_status ON support_requests(status);

-- Scene creations table indexes
CREATE INDEX IF NOT EXISTS idx_scene_creations_user_id ON scene_creations(user_id);
CREATE INDEX IF NOT EXISTS idx_scene_creations_audio_id ON scene_creations(audio_id);
CREATE INDEX IF NOT EXISTS idx_scene_creations_created_at ON scene_creations(created_at);
CREATE INDEX IF NOT EXISTS idx_scene_creations_updated_at ON scene_creations(updated_at);

-- Subscriptions table indexes
CREATE INDEX IF NOT EXISTS idx_subscriptions_user_id ON subscriptions(user_id);
CREATE INDEX IF NOT EXISTS idx_subscriptions_status ON subscriptions(status);
CREATE INDEX IF NOT EXISTS idx_subscriptions_plan_type ON subscriptions(plan_type);
CREATE INDEX IF NOT EXISTS idx_subscriptions_start_date ON subscriptions(start_date);
CREATE INDEX IF NOT EXISTS idx_subscriptions_end_date ON subscriptions(end_date);

-- Notifications table indexes
CREATE INDEX IF NOT EXISTS idx_notifications_user_id ON notifications(user_id);
CREATE INDEX IF NOT EXISTS idx_notifications_sent_at ON notifications(sent_at);
CREATE INDEX IF NOT EXISTS idx_notifications_status ON notifications(status);

-- Payments table indexes
CREATE INDEX IF NOT EXISTS idx_payments_user_id ON payments(user_id);
CREATE INDEX IF NOT EXISTS idx_payments_payment_intent_id ON payments(payment_intent_id);
CREATE INDEX IF NOT EXISTS idx_payments_status ON payments(status);
CREATE INDEX IF NOT EXISTS idx_payments_created ON payments(created);
CREATE INDEX IF NOT EXISTS idx_payments_subscription_type ON payments(subscription_type);

-- =====================================================
-- 4. CREATE CONSTRAINTS
-- =====================================================

-- Add constraints for valid status values
ALTER TABLE support_requests ADD CONSTRAINT valid_support_status 
    CHECK (status IN ('pending', 'in_progress', 'resolved', 'closed'));

ALTER TABLE subscriptions ADD CONSTRAINT valid_subscription_status 
    CHECK (status IN ('active', 'inactive', 'cancelled', 'expired'));

ALTER TABLE notifications ADD CONSTRAINT valid_notification_status 
    CHECK (status IN ('pending', 'sent', 'failed'));

-- Add constraints for valid plan types
ALTER TABLE subscriptions ADD CONSTRAINT valid_plan_type 
    CHECK (plan_type IN ('monthly', 'yearly'));

-- Add constraints for valid prices
ALTER TABLE subscriptions ADD CONSTRAINT valid_price 
    CHECK (price IN (10, 100));

-- =====================================================
-- 5. CREATE TRIGGERS FOR UPDATED_AT COLUMNS
-- =====================================================

-- Function to update updated_at column
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create triggers for tables with updated_at columns
CREATE TRIGGER update_audio_transcriptions_updated_at 
    BEFORE UPDATE ON audio_transcriptions 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_drafts_updated_at 
    BEFORE UPDATE ON drafts 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_finished_stories_updated_at 
    BEFORE UPDATE ON finished_stories 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_scene_creations_updated_at 
    BEFORE UPDATE ON scene_creations 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_subscriptions_updated_at 
    BEFORE UPDATE ON subscriptions 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- =====================================================
-- 6. CREATE VIEWS FOR COMMON QUERIES
-- =====================================================

-- View for user statistics
CREATE OR REPLACE VIEW user_statistics AS
SELECT 
    u.id,
    u.user_name,
    u.email,
    COUNT(DISTINCT af.id) as total_audio_files,
    COUNT(DISTINCT fs.id) as total_finished_stories,
    COUNT(DISTINCT sc.id) as total_scene_creations,
    COUNT(DISTINCT s.id) as total_subscriptions,
    u.created_at as user_created_at
FROM users u
LEFT JOIN audio_files af ON u.id = af.user_id
LEFT JOIN finished_stories fs ON u.id = fs.user_id
LEFT JOIN scene_creations sc ON u.id = sc.user_id
LEFT JOIN subscriptions s ON u.id = s.user_id
GROUP BY u.id, u.user_name, u.email, u.created_at;

-- View for active subscriptions
CREATE OR REPLACE VIEW active_subscriptions AS
SELECT 
    s.id,
    s.user_id,
    u.user_name,
    u.email,
    s.plan_type,
    s.price,
    s.status,
    s.start_date,
    s.end_date,
    s.features
FROM subscriptions s
JOIN users u ON s.user_id = u.id
WHERE s.status = 'active' AND s.end_date > CURRENT_TIMESTAMP;

-- View for recent activities
CREATE OR REPLACE VIEW recent_activities AS
SELECT 
    'audio_upload' as activity_type,
    af.id as item_id,
    af.user_id,
    u.user_name,
    af.file_name as title,
    af.created_at as activity_date
FROM audio_files af
JOIN users u ON af.user_id = u.id
UNION ALL
SELECT 
    'finished_story' as activity_type,
    fs.id as item_id,
    fs.user_id,
    u.user_name,
    fs.title,
    fs.created_at as activity_date
FROM finished_stories fs
JOIN users u ON fs.user_id = u.id
UNION ALL
SELECT 
    'scene_creation' as activity_type,
    sc.id as item_id,
    sc.user_id,
    u.user_name,
    sc.title,
    sc.created_at as activity_date
FROM scene_creations sc
JOIN users u ON sc.user_id = u.id
ORDER BY activity_date DESC;

-- =====================================================
-- 7. GRANT PERMISSIONS
-- =====================================================

-- Grant all permissions to the application user
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO aitechnotech;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO aitechnotech;
GRANT ALL PRIVILEGES ON ALL FUNCTIONS IN SCHEMA public TO aitechnotech;
GRANT USAGE ON SCHEMA public TO aitechnotech;

-- Grant permissions on views
GRANT SELECT ON user_statistics TO aitechnotech;
GRANT SELECT ON active_subscriptions TO aitechnotech;
GRANT SELECT ON recent_activities TO aitechnotech;

-- =====================================================
-- 8. INSERT INITIAL DATA (OPTIONAL)
-- =====================================================

-- Insert admin user (password: admin123 - you should change this)
INSERT INTO users (user_name, email, password, is_admin, is_active) 
VALUES ('Admin', 'admin@michelangelo.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj3bp.gS8O.m', TRUE, TRUE)
ON CONFLICT (email) DO NOTHING;

-- Insert sample subscription plans
INSERT INTO subscriptions (user_id, plan_type, price, status, features, end_date) 
VALUES 
(1, 'monthly', 10, 'active', '{"max_audio_files": 50, "max_stories": 100, "priority_support": true}', CURRENT_TIMESTAMP + INTERVAL '1 month'),
(1, 'yearly', 100, 'active', '{"max_audio_files": 500, "max_stories": 1000, "priority_support": true, "advanced_features": true}', CURRENT_TIMESTAMP + INTERVAL '1 year')
ON CONFLICT DO NOTHING;

-- =====================================================
-- 9. CREATE CLEANUP FUNCTIONS
-- =====================================================

-- Function to cleanup expired combined audio files
CREATE OR REPLACE FUNCTION cleanup_expired_audio_files()
RETURNS void AS $$
BEGIN
    DELETE FROM audio_files 
    WHERE is_combined = TRUE 
    AND expires_at IS NOT NULL 
    AND expires_at < CURRENT_TIMESTAMP;
END;
$$ LANGUAGE plpgsql;

-- Function to cleanup old notifications
CREATE OR REPLACE FUNCTION cleanup_old_notifications()
RETURNS void AS $$
BEGIN
    DELETE FROM notifications 
    WHERE sent_at < CURRENT_TIMESTAMP - INTERVAL '90 days';
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- 10. CREATE MAINTENANCE PROCEDURES
-- =====================================================

-- Procedure to update user statistics
CREATE OR REPLACE PROCEDURE update_user_statistics()
LANGUAGE plpgsql
AS $$
BEGIN
    -- This procedure can be called periodically to update statistics
    -- Currently using views, but can be extended for materialized views
    COMMIT;
END;
$$;

-- =====================================================
-- 11. VERIFICATION QUERIES
-- =====================================================

-- Check if all tables were created successfully
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public' 
AND table_type = 'BASE TABLE'
ORDER BY table_name;

-- Check if all indexes were created successfully
SELECT indexname, tablename 
FROM pg_indexes 
WHERE schemaname = 'public'
ORDER BY tablename, indexname;

-- Check if all constraints were created successfully
SELECT conname, conrelid::regclass, contype
FROM pg_constraint
WHERE connamespace = 'public'::regnamespace
ORDER BY conrelid::regclass, conname;

-- =====================================================
-- END OF DATABASE SETUP
-- =====================================================

-- To run this file:
-- 1. Connect as PostgreSQL superuser: psql -U postgres
-- 2. Run: \i complete_database_setup.sql
-- 3. Or run: psql -U postgres -f complete_database_setup.sql

-- To verify the setup:
-- 1. Connect to the database: psql -U aitechnotech -d michelanglodatabase
-- 2. Run the verification queries at the end of this file 