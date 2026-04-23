from etl.extract.spotify_client import SpotifyClient
from etl.load.load_raw import RawLoader
from etl.load.load_artists_raw import ArtistLoader
from etl.transform.playlist_transform import PlaylistTransform
from etl.transform.mart_transform import MartTransform
from db.init_db import init_db
from etl.utils.logger import setup_logger

logger = setup_logger()


def run_etl():
    logger = setup_logger()

    logger.info("Logger inicializado correctamente")


    logger.info("Inicializando base de datos")
    init_db()

    logger.info("Inicializando cliente Spotify")
    client = SpotifyClient()

    loader = RawLoader()
    artist_loader = ArtistLoader()

    logger.info("Iniciando ETL")

    playlists = client.search_playlists("rock", limit_total=50)

    playlists = [
        p for p in playlists
        if p and p.get("id")
    ]

    logger.info(f"Cantidad de playlists a procesar: {len(playlists)}")

    for p in playlists:
        logger.info(f"Procesando playlist: {p['name']}")

        loader.insert_playlist(p)

        tracks = client.get_playlist_tracks(p["id"])

        artist_ids = set()

        for t in tracks:
            track = t.get("track")

            if not track:
                continue

            track_id = track.get("id")
            artists = track.get("artists")

            if not track_id or not artists:
                continue

            loader.insert_track(p["id"], t)

            artist_id = artists[0].get("id")
            if artist_id:
                artist_ids.add(artist_id)

        if artist_ids:
            logger.info(f"Obteniendo {len(artist_ids)} artistas")

            artists_data = client.get_artists(list(artist_ids))

            for a in artists_data:
                if a and a.get("id"):
                    artist_loader.insert_artist(a)

    logger.info("Guardando datos en RAW")

    loader.commit()
    artist_loader.commit()

    loader.close()
    artist_loader.close()

    logger.info("LOAD terminado")

    logger.info("Iniciando transformación STAGING")

    transform = PlaylistTransform()
    transform.run()

    logger.info("Iniciando carga MART")

    mart = MartTransform()
    mart.run()

    logger.info("ETL COMPLETO")


if __name__ == "__main__":
    run_etl()
