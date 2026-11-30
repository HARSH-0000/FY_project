-- PostgreSQL Database Setup for Irium
-- Run this script as PostgreSQL superuser (postgres)
-- Usage: psql -U postgres -f setup_database.sql

-- Create database
CREATE DATABASE irium_db;

-- Create user with password
CREATE USER irium WITH PASSWORD 'root1234';

-- Grant all privileges
GRANT ALL PRIVILEGES ON DATABASE irium_db TO irium;

-- Connect to the new database
\c irium_db

-- Grant schema privileges
GRANT ALL ON SCHEMA public TO irium;

-- Display success message
\echo '✅ Database setup completed!'
\echo 'Database: irium_db'
\echo 'User: irium'
\echo 'Password: root1234'
\echo ''
\echo 'Next steps:'
\echo '1. Run: python scripts/init_db.py'
\echo '2. Restart the server'
