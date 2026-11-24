import requests

TOKEN_URL = "https://accounts.spotify.com/api/token"


def get_access_token(client_id: str, refresh_token: str) -> str:
    response = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": client_id,
        },
        timeout=30,
    )
    response.raise_for_status()
    token_data = response.json()

    new_refresh_token = token_data.get("refresh_token")
    if new_refresh_token and new_refresh_token != refresh_token:
        print("AVISO: Spotify ha emitido un refresh_token nuevo. Actualiza tu .env:")
        print(f"SPOTIFY_REFRESH_TOKEN={new_refresh_token}")

    return token_data["access_token"]