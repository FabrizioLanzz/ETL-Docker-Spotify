import psycopg2
import os
import json
import logging
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class ArtistLoader:
    def __init__(self):
        logger.info("Inicializando conexión a base de datos para artistas")

        self.conn = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
        )
        self.cursor = self.conn.cursor()

    def insert_artist(self, artist):
        query = """
        INSERT INTO raw.artists (artist_id, data, ingestion_time)
        VALUES (%s, %s, NOW())
        ON CONFLICT DO NOTHING
        """

        try:
            self.cursor.execute(
                query,
                (
                    artist.get("id"),
                    json.dumps(artist)
                )
            )
        except Exception as e:
            logger.error(f"Error insertando artista {artist.get('id')}: {e}")
            raise

    def commit(self):
        logger.info("Commit de artistas en base de datos")
        self.conn.commit()

    def close(self):
        logger.info("Cerrando conexión de artistas")
        self.cursor.close()
        self.conn.close()
