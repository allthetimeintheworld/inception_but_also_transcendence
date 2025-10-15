#!/usr/bin/env python3
"""
Example background worker
Processes tasks from a queue or runs scheduled jobs
"""

import os
import time
import logging
import mysql.connector
from typing import Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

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
                wait_time = min(2 ** attempt, 30)
                time.sleep(wait_time)
            else:
                logger.error("Failed to connect to database after all retries")
                raise
    return None


def process_jobs():
    """
    Main worker loop - process jobs from database queue
    """
    logger.info("Worker starting...")
    
    # Ensure initial connection
    conn = get_db_connection()
    if conn:
        logger.info("Initial database connection successful")
        conn.close()
    
    while True:
        try:
            conn = get_db_connection(max_retries=3)
            cursor = conn.cursor(dictionary=True)
            
            # Example: fetch pending jobs
            cursor.execute("""
                SELECT id, task_type, payload 
                FROM jobs 
                WHERE status = 'pending' 
                LIMIT 1 
                FOR UPDATE
            """)
            
            job = cursor.fetchone()
            
            if job:
                logger.info(f"Processing job {job['id']}: {job['task_type']}")
                
                # Process job here
                # ...
                
                # Mark as completed
                cursor.execute(
                    "UPDATE jobs SET status = 'completed' WHERE id = %s",
                    (job['id'],)
                )
                conn.commit()
                logger.info(f"Job {job['id']} completed")
            else:
                # No jobs, sleep
                time.sleep(5)
            
            cursor.close()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error processing jobs: {e}")
            time.sleep(10)  # Back off on error


if __name__ == '__main__':
    process_jobs()
