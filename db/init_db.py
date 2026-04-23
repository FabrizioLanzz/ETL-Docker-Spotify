import psycopg2
import os
import logging
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)


def init_db():
    try:
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
        )

        conn.autocommit = True
        cursor = conn.cursor()

        #  SCHEMAS
        cursor.execute("""
            CREATE SCHEMA IF NOT EXISTS raw;
            CREATE SCHEMA IF NOT EXISTS staging;
            CREATE SCHEMA IF NOT EXISTS mart;
        """)

        logging.info("✅ Schemas OK")

        #  TABLAS RAW
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS raw.playlists (
                playlist_id TEXT,
                data JSONB,
                ingestion_time TIMESTAMP DEFAULT NOW()
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS raw.tracks (
                id SERIAL PRIMARY KEY,
                playlist_id TEXT,
                track_id TEXT,
                data JSONB,
                ingestion_time TIMESTAMP DEFAULT NOW()
            );
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS raw.artists (
                artist_id TEXT,
                data JSONB,
                ingestion_time TIMESTAMP DEFAULT NOW(),
                PRIMARY KEY (artist_id, ingestion_time)
            );
            """)


        logging.info(" Tablas RAW OK")

        cursor.close()
        conn.close()

    except Exception as e:
        logging.error(f" Error inicializando DB: {e}")
        raise


if __name__ == "__main__":
    init_db()
