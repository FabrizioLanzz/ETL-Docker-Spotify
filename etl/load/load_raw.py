import psycopg2
import os
import json
import logging
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class RawLoader:
    def __init__(self):
        logger.info("Inicializando conexión a base de datos para RAW")

        self.conn = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
        )
        self.cursor = self.conn.cursor()

        self.ingestion_time = datetime.utcnow()

    def insert_playlist(self, playlist):
        query = """
        INSERT INTO raw.playlists (playlist_id, data, ingestion_time)
        VALUES (%s, %s, %s)
        """

        try:
            self.cursor.execute(
                query,
                (
                    playlist.get("id"),
                    json.dumps(playlist),
                    self.ingestion_time
                )
            )
        except Exception as e:
            logger.error(f"Error insertando playlist {playlist.get('id')}: {e}")
            raise

    def insert_track(self, playlist_id, track):
        query = """
        INSERT INTO raw.tracks (playlist_id, track_id, data, ingestion_time)
        VALUES (%s, %s, %s, %s)
        """

        try:
            self.cursor.execute(
                query,
                (
                    playlist_id,
                    track["track"].get("id"),
                    json.dumps(track),
                    self.ingestion_time
                )
            )
        except Exception as e:
            logger.error(
                f"Error insertando track {track.get('track', {}).get('id')} en playlist {playlist_id}: {e}"
            )
            raise

    def commit(self):
        logger.info("Commit de datos RAW en base de datos")
        self.conn.commit()

    def close(self):
        logger.info("Cerrando conexión RAW")
        self.cursor.close()
        self.conn.close()
