#!/usr/bin/env python3
"""
Example Flask application with DB connection handling
"""

from flask import Flask, jsonify
import mysql.connector
import os
import time
import logging
from typing import Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Database configuration
DB_CONFIG = {
    'host': os.getenv('DATABASE_HOST', 'db'),
    'port': int(os.getenv('DATABASE_PORT', 3306)),
    'user': os.getenv('DATABASE_USER', 'root'),
    'password': os.getenv('DATABASE_PASSWORD', ''),
    'database': os.getenv('DATABASE_NAME', 'inception_db'),
}


def get_db_connection(max_retries: int = 10) -> Optional[mysql.connector.MySQLConnection]:
    """
    Get database connection with retry logic
    """
    for attempt in range(max_retries):
        try:
            conn = mysql.connector.connect(**DB_CONFIG)
            logger.info("Successfully connected to database")
            return conn
        except mysql.connector.Error as err:
            logger.warning(
                f"Database connection failed (attempt {attempt + 1}/{max_retries}): {err}"
            )
            if attempt < max_retries - 1:
                wait_time = min(2 ** attempt, 30)  # Exponential backoff, max 30s
                logger.info(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
            else:
                logger.error("Failed to connect to database after all retries")
                raise
    return None


@app.route('/health')
def health():
    """
    Health check endpoint
    Returns 200 if app and DB are healthy
    """
    try:
        conn = get_db_connection(max_retries=3)
        if conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
            conn.close()
            return jsonify({
                'status': 'healthy',
                'database': 'connected'
            }), 200
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({
            'status': 'unhealthy',
            'database': 'disconnected',
            'error': str(e)
        }), 503


@app.route('/')
def index():
    """
    Root endpoint
    """
    return jsonify({
        'message': 'Inception API v1.1',
        'status': 'running'
    })


@app.route('/api/users')
def get_users():
    """
    Example endpoint that queries database
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        cursor.execute("SELECT id, name, email FROM users LIMIT 10")
        users = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'users': users,
            'count': len(users)
        })
    except Exception as e:
        logger.error(f"Error fetching users: {e}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


if __name__ == '__main__':
    # Ensure DB is ready on startup
    logger.info("Starting application...")
    logger.info(f"Connecting to database at {DB_CONFIG['host']}:{DB_CONFIG['port']}")
    
    conn = get_db_connection()
    if conn:
        logger.info("Initial database connection successful")
        conn.close()
    
    # Start Flask app
    port = int(os.getenv('APP_PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=os.getenv('FLASK_DEBUG', '0') == '1')
