import time
from typing import Optional

import requests

API_BASE = "https://api.spotify.com/v1"
MAX_RETRIES = 3


class SpotifyClient:
    def __init__(self, access_token: str):
        self.headers = {"Authorization": f"Bearer {access_token}"}

    def _get(self, path_or_url: str, params: Optional[dict] = None) -> dict:
        """GET con reintento si Spotify responde 429 (rate limit)."""
        if path_or_url.startswith("http"):
            url = path_or_url
        else:
            url = f"{API_BASE}{path_or_url}"

        for attempt in range(1, MAX_RETRIES + 1):
            response = requests.get(url, headers=self.headers, params=params, timeout=30)

            if response.status_code == 429:
                wait_seconds = int(response.headers.get("Retry-After", "5"))
                print(f"429 recibido, esperando {wait_seconds}s (intento {attempt})")
                time.sleep(wait_seconds)
                continue

            response.raise_for_status()
            return response.json()

        raise RuntimeError(f"Demasiados 429 seguidos en {url}")

    def get_recently_played(self, after_ms: Optional[int] = None) -> dict:
        """Máximo 50 reproducciones. 'after' = timestamp Unix en milisegundos."""
        params = {"limit": 50}
        if after_ms is not None:
            params["after"] = after_ms
        return self._get("/me/player/recently-played", params=params)

    def get_top_items(self, item_type: str, time_range: str) -> dict:
        """item_type: 'tracks' o 'artists'. time_range: short/medium/long_term."""
        params = {"limit": 50, "time_range": time_range}
        return self._get(f"/me/top/{item_type}", params=params)

    def get_playlists(self) -> dict:
        """Recorre todas las páginas siguiendo el campo 'next'."""
        all_items = []
        next_url = f"{API_BASE}/me/playlists?limit=50"

        while next_url:
            page = self._get(next_url)
            all_items.extend(page["items"])
            next_url = page.get("next")

        return {"items": all_items, "total": len(all_items)}