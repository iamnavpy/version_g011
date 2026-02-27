-- ============================================
-- HMDA System Database Setup Script
-- ============================================
-- This script creates all necessary database tables and default users
-- Run this script as a PostgreSQL superuser

-- Create schema if it doesn't exist
CREATE SCHEMA IF NOT EXISTS SMA_TABLES;

-- ============================================
-- Table: HMDA_form_tab
-- Purpose: Store HMDA form data with change history
-- ============================================
CREATE TABLE IF NOT EXISTS SMA_TABLES.HMDA_form_tab (
    id SERIAL PRIMARY KEY,
    field_label VARCHAR(255),
    data_field_number VARCHAR(100),
    encapture_extraction_field_code VARCHAR(100),
    loan_originated VARCHAR(10) DEFAULT 'No',
    denied VARCHAR(10) DEFAULT 'No',
    withdrawn VARCHAR(10) DEFAULT 'No',
    file_closed_for_incompleteness VARCHAR(10) DEFAULT 'No',
    approved_not_accepted VARCHAR(10) DEFAULT 'No',
    comments TEXT,
    change_log TEXT,
    record_update_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create index on data_field_number for faster lookups
CREATE INDEX IF NOT EXISTS idx_hmda_data_field_number 
ON SMA_TABLES.HMDA_form_tab (data_field_number);

-- ============================================
-- Table: customer_login_credential
-- Purpose: Store user authentication data in JSON format
-- ============================================
CREATE TABLE IF NOT EXISTS SMA_TABLES.customer_login_credential (
    id SERIAL PRIMARY KEY,
    user_data JSONB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create GIN index for faster JSON queries
CREATE INDEX IF NOT EXISTS idx_customer_login_username 
ON SMA_TABLES.customer_login_credential 
USING gin ((user_data->'username'));

CREATE INDEX IF NOT EXISTS idx_customer_login_role 
ON SMA_TABLES.customer_login_credential 
USING gin ((user_data->'role'));

-- ============================================
-- Insert Default Users
-- ============================================
-- Note: Passwords are bcrypt hashed
-- Default Admin: username=admin, password=admin123
-- Default Customer: username=customer, password=customer123

-- Insert Admin User
INSERT INTO SMA_TABLES.customer_login_credential (user_data)
SELECT '{"username": "admin", "password": "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYIoILLXFvq", "role": "Admin", "email": "admin@example.com", "full_name": "System Administrator"}'::jsonb
WHERE NOT EXISTS (
    SELECT 1 FROM SMA_TABLES.customer_login_credential 
    WHERE user_data->>'username' = 'admin'
);

-- Insert Customer User
INSERT INTO SMA_TABLES.customer_login_credential (user_data)
SELECT '{"username": "customer", "password": "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYIoILLXFvq", "role": "Customer", "email": "customer@example.com", "full_name": "Sample Customer"}'::jsonb
WHERE NOT EXISTS (
    SELECT 1 FROM SMA_TABLES.customer_login_credential 
    WHERE user_data->>'username' = 'customer'
);

-- ============================================
-- Insert Sample HMDA Data (Optional)
-- ============================================
-- Uncomment below to add sample data for testing

/*
INSERT INTO SMA_TABLES.HMDA_form_tab (
    field_label, 
    data_field_number, 
    encapture_extraction_field_code,
    loan_originated,
    denied,
    withdrawn,
    file_closed_for_incompleteness,
    approved_not_accepted,
    comments,
    change_log
) VALUES 
(
    'Application Date',
    'Magnolia',
    'APP_DATE_001',
    'Yes',
    'No',
    'No',
    'No',
    'No',
    '[2024-01-15 10:30:00] Record created',
    '[2024-01-15 10:30:00] Record created'
),
(
    'Loan Amount',
    'Magnolia',
    'LOAN_AMT_002',
    'Yes',
    'No',
    'No',
    'No',
    'No',
    '[2024-01-15 10:31:00] Record created',
    '[2024-01-15 10:31:00] Record created'
),
(
    'Property Type',
    'Magnolia',
    'PROP_TYPE_003',
    'Yes',
    'No',
    'No',
    'No',
    'No',
    '[2024-01-15 10:32:00] Record created',
    '[2024-01-15 10:32:00] Record created'
);
*/

-- ============================================
-- Grant Permissions (if needed)
-- ============================================
-- Grant permissions to application user if using a separate database user
-- GRANT ALL PRIVILEGES ON SCHEMA SMA_TABLES TO your_app_user;
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA SMA_TABLES TO your_app_user;
-- GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA SMA_TABLES TO your_app_user;

-- ============================================
-- Verification Queries
-- ============================================
-- Run these to verify the setup

-- Check if tables were created
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'SMA_TABLES';

-- Check default users
SELECT 
    id,
    user_data->>'username' as username,
    user_data->>'role' as role,
    user_data->>'email' as email,
    created_at
FROM SMA_TABLES.customer_login_credential;

-- Check HMDA data count
SELECT COUNT(*) as record_count 
FROM SMA_TABLES.HMDA_form_tab;

-- ============================================
-- Useful Queries for User Management
-- ============================================

-- View all users
-- SELECT 
--     id,
--     user_data->>'username' as username,
--     user_data->>'role' as role,
--     user_data->>'email' as email,
--     user_data->>'full_name' as full_name,
--     created_at
-- FROM SMA_TABLES.customer_login_credential
-- ORDER BY created_at DESC;

-- Add a new user (update the password hash)
-- INSERT INTO SMA_TABLES.customer_login_credential (user_data)
-- VALUES ('{"username": "newuser", "password": "$2b$12$HASH_HERE", "role": "Customer", "email": "newuser@example.com", "full_name": "New User"}'::jsonb);

-- Delete a user
-- DELETE FROM SMA_TABLES.customer_login_credential 
-- WHERE user_data->>'username' = 'username_to_delete';

-- Update user role
-- UPDATE SMA_TABLES.customer_login_credential
-- SET user_data = jsonb_set(user_data, '{role}', '"Admin"')
-- WHERE user_data->>'username' = 'username_here';

-- ============================================
-- End of Setup Script
-- ============================================