import psycopg2
import os
import logging
from dotenv import load_dotenv

load_dotenv()


class MartTransform:
    def __init__(self):
        logging.info("Inicializando MartTransform")

        self.conn = psycopg2.connect(
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
        )
        self.cursor = self.conn.cursor()

    def run(self):
        logging.info("Inicio de construcción de MART")

        try:
            self.create_tables()
            self.load_dim_playlists()
            self.load_dim_artists()
            self.load_dim_tracks()
            self.load_fact_table()

            self.conn.commit()
            logging.info("MART construido correctamente")

        except Exception as e:
            self.conn.rollback()
            logging.error(f"Error en MART: {e}")
            raise

        finally:
            self.cursor.close()
            self.conn.close()
            logging.info("Conexión a base de datos cerrada (MART)")

    # Crear tablas
    def create_tables(self):
        logging.info("Creando tablas MART si no existen")

        self.cursor.execute("""
        CREATE TABLE IF NOT EXISTS mart.dim_playlists (
            playlist_id TEXT PRIMARY KEY,
            name TEXT,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS mart.dim_artists (
            artist_id TEXT PRIMARY KEY,
            name TEXT,
            popularity INTEGER,
            genres TEXT
        );

        CREATE TABLE IF NOT EXISTS mart.dim_tracks (
            track_id TEXT PRIMARY KEY,
            track_name TEXT,
            popularity_track INTEGER,
            artist_id TEXT
        );

        CREATE TABLE IF NOT EXISTS mart.fact_playlist_tracks (
            playlist_id TEXT,
            track_id TEXT,
            artist_id TEXT,
            PRIMARY KEY (playlist_id, track_id)
        );
        """)

    # DIM PLAYLISTS
    def load_dim_playlists(self):
        logging.info("Cargando dimensión playlists")

        self.cursor.execute("""
        INSERT INTO mart.dim_playlists
        SELECT *
        FROM staging.playlists
        ON CONFLICT (playlist_id) DO UPDATE
        SET name = EXCLUDED.name,
            description = EXCLUDED.description;
        """)

    # DIM ARTISTS
    def load_dim_artists(self):
        logging.info("Cargando dimensión artists")

        self.cursor.execute("""
        INSERT INTO mart.dim_artists (artist_id, name, popularity, genres)
        SELECT DISTINCT
            artist_id,
            name,
            popularity,
            genres
        FROM staging.artists
        ON CONFLICT (artist_id) DO UPDATE
        SET name = EXCLUDED.name,
            popularity = EXCLUDED.popularity,
            genres = EXCLUDED.genres;
        """)

    # DIM TRACKS
    def load_dim_tracks(self):
        logging.info("Cargando dimensión tracks")

        self.cursor.execute("""
        INSERT INTO mart.dim_tracks (track_id, track_name, popularity_track, artist_id)
        SELECT DISTINCT
            track_id,
            track_name,
            popularity_track,
            artist_id
        FROM staging.tracks
        ON CONFLICT (track_id) DO UPDATE
        SET track_name = EXCLUDED.track_name,
            popularity_track = EXCLUDED.popularity_track,
            artist_id = EXCLUDED.artist_id;
        """)

    # FACT TABLE
    def load_fact_table(self):
        logging.info("Cargando tabla de hechos")

        self.cursor.execute("""
        INSERT INTO mart.fact_playlist_tracks (playlist_id, track_id, artist_id)
        SELECT
            playlist_id,
            track_id,
            artist_id
        FROM staging.tracks
        ON CONFLICT (playlist_id, track_id) DO NOTHING;
        """)
