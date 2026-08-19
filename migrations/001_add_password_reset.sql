-- Run this if mooc.sql was already applied without Password_Reset_Token
CREATE TABLE IF NOT EXISTS Password_Reset_Token (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL,
    user_id VARCHAR(50) NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('student', 'instructor')),
    token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
