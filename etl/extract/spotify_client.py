import requests
import os
import base64
import logging
from time import sleep
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class SpotifyClient:
    def __init__(self):
        self.client_id = os.getenv("CLIENT_ID_SPOTIFY")
        self.client_secret = os.getenv("CLIENT_SECRET_SPOTIFY")
        self.base_url = "https://api.spotify.com/v1"

        logger.info("Inicializando SpotifyClient")
        self.token = self._get_access_token()

    def _get_access_token(self):
        auth_url = "https://accounts.spotify.com/api/token"

        logger.info("Solicitando token de acceso a Spotify")

        auth_header = base64.b64encode(
            f"{self.client_id}:{self.client_secret}".encode()
        ).decode()

        headers = {
            "Authorization": f"Basic {auth_header}",
            "Content-Type": "application/x-www-form-urlencoded",
        }

        data = {
            "grant_type": "client_credentials"
        }

        response = requests.post(auth_url, headers=headers, data=data)

        if response.status_code != 200:
            logger.error(f"Error autenticando: {response.text}")
            raise Exception("No se pudo obtener token")

        logger.info("Token obtenido correctamente")
        return response.json()["access_token"]

    def _get_headers(self):
        return {
            "Authorization": f"Bearer {self.token}"
        }

    def _make_request(self, url, params=None, retries=3):
        for attempt in range(retries):
            logger.debug(f"Request a {url} con params {params} (intento {attempt+1})")

            response = requests.get(url, headers=self._get_headers(), params=params)

            if response.status_code == 200:
                return response.json()

            elif response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", 1))
                logger.warning(f"Rate limit alcanzado. Esperando {retry_after}s")
                sleep(retry_after)

            elif response.status_code >= 500:
                logger.warning(f"Error servidor {response.status_code}, retry...")
                sleep(2 * (attempt + 1))

            else:
                logger.error(f"Error {response.status_code}: {response.text}")
                break

        logger.error(f"Falló request a Spotify: {url}")
        raise Exception(f"Falló request a Spotify: {url}")

    def search_playlists(self, query="rock", limit_total=100):
        url = f"{self.base_url}/search"

        logger.info(f"Buscando playlists con query='{query}', total={limit_total}")

        all_playlists = []
        offset = 0
        limit = 50

        while len(all_playlists) < limit_total:
            params = {
                "q": query,
                "type": "playlist",
                "limit": limit,
                "offset": offset,
            }

            data = self._make_request(url, params)
            items = data.get("playlists", {}).get("items", [])

            logger.info(f"Playlists obtenidas en batch: {len(items)}")

            if not items:
                break

            all_playlists.extend(items)

            if len(items) < limit:
                break

            offset += limit

        logger.info(f"Total playlists recolectadas: {len(all_playlists)}")
        return all_playlists[:limit_total]

    def get_playlist_tracks(self, playlist_id):
        url = f"{self.base_url}/playlists/{playlist_id}/tracks"

        logger.info(f"Obteniendo tracks para playlist {playlist_id}")

        all_tracks = []
        offset = 0
        limit = 100

        while True:
            params = {
                "limit": limit,
                "offset": offset
            }

            data = self._make_request(url, params)
            items = data.get("items", [])

            logger.debug(f"Tracks obtenidos: {len(items)}")

            if not items:
                break

            all_tracks.extend(items)

            if len(items) < limit:
                break

            offset += limit

        logger.info(f"Total tracks obtenidos para {playlist_id}: {len(all_tracks)}")
        return all_tracks

    def get_artists(self, artist_ids):
        url = f"{self.base_url}/artists"

        logger.info(f"Obteniendo información de {len(artist_ids)} artistas")

        artists = []

        for i in range(0, len(artist_ids), 50):
            batch = artist_ids[i:i+50]

            params = {
                "ids": ",".join(batch)
            }

            data = self._make_request(url, params)
            batch_artists = data.get("artists", [])

            logger.debug(f"Batch artistas obtenido: {len(batch_artists)}")

            artists.extend(batch_artists)

        logger.info(f"Total artistas obtenidos: {len(artists)}")
        return artists
