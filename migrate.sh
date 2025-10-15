#!/usr/bin/env bash
"""
Database initialization and migration script
Creates initial schema and sample data
"""

set -e

echo "Running database migrations..."

# Wait for database to be ready
echo "Waiting for database..."
until mysqladmin ping -h"${DATABASE_HOST:-db}" -u"${DATABASE_USER:-root}" -p"${DATABASE_PASSWORD}" --silent; do
  echo "Database not ready, waiting..."
  sleep 2
done

echo "Database is ready, applying migrations..."

# Connect and run migrations
mysql -h"${DATABASE_HOST:-db}" -u"${DATABASE_USER:-root}" -p"${DATABASE_PASSWORD}" "${DATABASE_NAME:-inception_db}" <<-EOSQL

-- Create users table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Create jobs table
CREATE TABLE IF NOT EXISTS jobs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    task_type VARCHAR(100) NOT NULL,
    payload JSON,
    status ENUM('pending', 'processing', 'completed', 'failed') DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_status (status),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Insert sample data
INSERT IGNORE INTO users (id, name, email) VALUES
(1, 'Alice', 'alice@example.com'),
(2, 'Bob', 'bob@example.com'),
(3, 'Charlie', 'charlie@example.com');

EOSQL

echo "Migrations completed successfully"
