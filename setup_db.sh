#!/bin/bash

# Update package list
sudo apt-get update

# Install PostgreSQL if not already installed
if ! command -v psql &> /dev/null; then
    echo "Installing PostgreSQL..."
    sudo apt-get install -y postgresql postgresql-contrib
fi

# Start PostgreSQL service
sudo systemctl start postgresql
sudo systemctl enable postgresql

# Create database and user
sudo -u postgres psql << EOF
-- Create database if not exists
SELECT 'CREATE DATABASE michelanglodatabase'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'michelanglodatabase')\gexec

-- Create user if not exists
DO \$\$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_user WHERE usename = 'aitechnotech') THEN
    CREATE USER aitechnotech WITH PASSWORD 'TECH@#aitechnotech2020';
  END IF;
END
\$\$;

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE michelanglodatabase TO aitechnotech;

-- Connect to the database and grant schema privileges
\c michelanglodatabase
GRANT ALL ON SCHEMA public TO aitechnotech;
GRANT ALL ON ALL TABLES IN SCHEMA public TO aitechnotech;
GRANT ALL ON ALL SEQUENCES IN SCHEMA public TO aitechnotech;
GRANT ALL ON ALL FUNCTIONS IN SCHEMA public TO aitechnotech;

-- Set up extensions if needed
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
EOF

# Verify database creation
echo "Verifying database setup..."
sudo -u postgres psql -c "\l" | grep michelanglodatabase
sudo -u postgres psql -c "\du" | grep aitechnotech

# Install Python dependencies if not already installed
if ! command -v pip3 &> /dev/null; then
    echo "Installing pip..."
    sudo apt-get install -y python3-pip
fi

# Install required Python packages
pip3 install sqlalchemy psycopg2-binary

# Run the Python setup script
python3 setup_db.py

echo "Database setup completed!"
echo "Database Name: michelanglodatabase"
echo "Database User: aitechnotech"
echo "Database Password: TECH@#aitechnotech2020"
echo "Host: localhost"
echo "Port: 5432" 