import psycopg2
import os
import logging
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class PlaylistTransform:
    def __init__(self):
        logger.info("Inicializando conexión para transformación")

        self.conn = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
        )
        self.cursor = self.conn.cursor()

    def run(self):
        logger.info("Iniciando proceso de transformación")

        try:
            self.create_staging_tables()
            self.transform_playlists()
            self.transform_tracks()
            self.transform_artists()

            self.conn.commit()
            logger.info("Transformación completada correctamente")

        except Exception as e:
            logger.error(f"Error en transformación: {e}")
            self.conn.rollback()
            raise

        finally:
            self.cursor.close()
            self.conn.close()
            logger.info("Conexión de transformación cerrada")

    def create_staging_tables(self):
        logger.info("Verificando/creando tablas de staging")

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS staging.playlists (
            playlist_id TEXT PRIMARY KEY,
            name TEXT,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS staging.tracks (
            playlist_id TEXT,
            track_id TEXT,
            track_name TEXT,
            artist_name TEXT,
            artist_id TEXT,
            popularity_track INTEGER,
            PRIMARY KEY (playlist_id, track_id)
        );

        CREATE TABLE IF NOT EXISTS staging.artists (
            artist_id TEXT PRIMARY KEY,
            name TEXT,
            popularity INTEGER,
            genres JSONB
        );
        """)

    def transform_playlists(self):
        logger.info("Transformando playlists")

        query = """
        INSERT INTO staging.playlists (playlist_id, name, description)
        SELECT DISTINCT ON (playlist_id)
            playlist_id,
            data->>'name' as name,
            data->>'description' as description
        FROM raw.playlists
        ORDER BY playlist_id, ingestion_time DESC
        ON CONFLICT (playlist_id) DO UPDATE
        SET name = EXCLUDED.name,
            description = EXCLUDED.description;
        """

        self.cursor.execute(query)
        logger.info("Playlists transformadas")

    def transform_tracks(self):
        logger.info("Transformando tracks")

        query = """
        INSERT INTO staging.tracks (
            playlist_id,
            track_id,
            track_name,
            artist_name,
            artist_id,
            popularity_track
        )
        SELECT DISTINCT ON (t.playlist_id, t.track_id)
            t.playlist_id,
            t.track_id,
            t.data->'track'->>'name' as track_name,
            t.data->'track'->'artists'->0->>'name' as artist_name,
            t.data->'track'->'artists'->0->>'id' as artist_id,
            (t.data->'track'->>'popularity')::INTEGER as popularity_track
        FROM raw.tracks t
        ORDER BY t.playlist_id, t.track_id, t.ingestion_time DESC
        ON CONFLICT (playlist_id, track_id) DO UPDATE
        SET track_name = EXCLUDED.track_name,
            artist_name = EXCLUDED.artist_name,
            artist_id = EXCLUDED.artist_id,
            popularity_track = EXCLUDED.popularity_track;
        """

        self.cursor.execute(query)
        logger.info("Tracks transformados")

    def transform_artists(self):
        logger.info("Transformando artistas")

        query = """
        INSERT INTO staging.artists (artist_id, name, popularity, genres)
        SELECT DISTINCT ON (artist_id)
            artist_id,
            data->>'name' as name,
            (data->>'popularity')::INTEGER as popularity,
            data->'genres' as genres
        FROM raw.artists
        ORDER BY artist_id, ingestion_time DESC
        ON CONFLICT (artist_id) DO UPDATE
        SET name = EXCLUDED.name,
            popularity = EXCLUDED.popularity,
            genres = EXCLUDED.genres;
        """

        self.cursor.execute(query)
        logger.info("Artistas transformados")
