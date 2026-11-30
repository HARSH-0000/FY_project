-- Fix PostgreSQL password for irium user
-- Run this in pgAdmin Query Tool or psql

-- Option 1: Change password to 'root'
ALTER USER irium WITH PASSWORD 'root';

-- Option 2: If user doesn't exist, create it
-- CREATE USER irium WITH PASSWORD 'root';

-- Grant necessary privileges
GRANT ALL PRIVILEGES ON DATABASE irium_db TO irium;
GRANT ALL ON SCHEMA public TO irium;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO irium;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO irium;

-- Test the connection
SELECT 'Password updated successfully!' as message;
SELECT current_user, current_database();
