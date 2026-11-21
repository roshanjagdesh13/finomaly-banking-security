-- PostgreSQL Initialization Script
-- Creates database extensions and initial configurations

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For similarity searches
CREATE EXTENSION IF NOT EXISTS "btree_gin"; -- For better indexing

-- Set timezone
SET timezone = 'UTC';

-- Create custom types if needed
-- (Will be created by Alembic migrations)

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE bankshield_db TO bankshield;
