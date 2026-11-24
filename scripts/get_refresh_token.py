import base64
import hashlib
import os
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

import requests
from dotenv import load_dotenv

AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
API_BASE = "https://api.spotify.com/v1"

SCOPES = [
    "user-read-recently-played",   # GET /me/player/recently-played
    "user-top-read",               # GET /me/top/tracks y /me/top/artists
    "playlist-read-private",       # GET /me/playlists
    "playlist-read-collaborative", # playlists colaborativas
]

CALLBACK_TIMEOUT_SECONDS = 180


def generate_code_verifier() -> str:
    return secrets.token_urlsafe(64)


def generate_code_challenge(code_verifier: str) -> str:
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    encoded = base64.urlsafe_b64encode(digest).decode("ascii")
    return encoded.rstrip("=")


class CallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_url = urlparse(self.path)

        if parsed_url.path != "/callback":
            self.send_response(404)
            self.end_headers()
            return

        query_params = parse_qs(parsed_url.query)
        self.server.auth_result = {
            "code": query_params.get("code", [None])[0],
            "state": query_params.get("state", [None])[0],
            "error": query_params.get("error", [None])[0],
        }

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(
            "<h2>Autorización recibida.</h2>"
            "<p>Ya puedes cerrar esta pestaña y volver a la terminal.</p>".encode("utf-8")
        )

    def log_message(self, format, *args):
        pass


def wait_for_authorization_code(redirect_uri: str) -> dict:
    parsed_redirect = urlparse(redirect_uri)
    host = parsed_redirect.hostname
    port = parsed_redirect.port

    server = HTTPServer((host, port), CallbackHandler)
    server.timeout = CALLBACK_TIMEOUT_SECONDS
    server.auth_result = None

    server.handle_request() 
    server.server_close()

    return server.auth_result


def exchange_code_for_tokens(
    client_id: str, redirect_uri: str, code: str, code_verifier: str
) -> dict:
    response = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri,
            "client_id": client_id,
            "code_verifier": code_verifier,
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def verify_access(access_token: str) -> None:
    response = requests.get(
        f"{API_BASE}/me/player/recently-played",
        headers={"Authorization": f"Bearer {access_token}"},
        params={"limit": 1},
        timeout=30,
    )
    print(f"Verificación recently-played -> HTTP {response.status_code}")
    if response.status_code != 200:
        print(response.text)


def main() -> None:
    load_dotenv()
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI")

    if not client_id or not redirect_uri:
        raise SystemExit("Faltan SPOTIFY_CLIENT_ID o SPOTIFY_REDIRECT_URI en el .env")

    code_verifier = generate_code_verifier()
    code_challenge = generate_code_challenge(code_verifier)
    state = secrets.token_urlsafe(16)

    authorize_params = {
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "scope": " ".join(SCOPES),
        "state": state,
        "code_challenge_method": "S256",
        "code_challenge": code_challenge,
    }
    authorize_url = f"{AUTH_URL}?{urlencode(authorize_params)}"

    print("Abriendo el navegador para autorizar la app...")
    print(f"Si no se abre, copia esta URL:\n{authorize_url}\n")
    webbrowser.open(authorize_url)

    auth_result = wait_for_authorization_code(redirect_uri)

    if auth_result is None:
        raise SystemExit("Tiempo agotado: no se recibió ninguna respuesta de Spotify.")
    if auth_result["error"]:
        raise SystemExit(f"Spotify devolvió un error: {auth_result['error']}")
    if auth_result["state"] != state:
        raise SystemExit("El 'state' no coincide: posible CSRF, abortando.")
    if not auth_result["code"]:
        raise SystemExit("No se recibió el 'code' de autorización.")

    tokens = exchange_code_for_tokens(
        client_id, redirect_uri, auth_result["code"], code_verifier
    )

    verify_access(tokens["access_token"])

    print("\n" + "=" * 60)
    print("Copia esta línea en tu archivo .env (NO la subas a GitHub):\n")
    print(f"SPOTIFY_REFRESH_TOKEN={tokens['refresh_token']}")
    print("=" * 60)


if __name__ == "__main__":
    main()
import base64
import hashlib
import os
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

import requests
from dotenv import load_dotenv

AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
API_BASE = "https://api.spotify.com/v1"

SCOPES = [
    "user-read-recently-played",   # GET /me/player/recently-played
    "user-top-read",               # GET /me/top/tracks y /me/top/artists
    "playlist-read-private",       # GET /me/playlists
    "playlist-read-collaborative", # playlists colaborativas
]

CALLBACK_TIMEOUT_SECONDS = 180


def generate_code_verifier() -> str:
    return secrets.token_urlsafe(64)


def generate_code_challenge(code_verifier: str) -> str:
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    encoded = base64.urlsafe_b64encode(digest).decode("ascii")
    return encoded.rstrip("=")


class CallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_url = urlparse(self.path)

        if parsed_url.path != "/callback":
            self.send_response(404)
            self.end_headers()
            return

        query_params = parse_qs(parsed_url.query)
        self.server.auth_result = {
            "code": query_params.get("code", [None])[0],
            "state": query_params.get("state", [None])[0],
            "error": query_params.get("error", [None])[0],
        }

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(
            "<h2>Autorización recibida.</h2>"
            "<p>Ya puedes cerrar esta pestaña y volver a la terminal.</p>".encode("utf-8")
        )

    def log_message(self, format, *args):
        pass


def wait_for_authorization_code(redirect_uri: str) -> dict:
    parsed_redirect = urlparse(redirect_uri)
    host = parsed_redirect.hostname
    port = parsed_redirect.port

    server = HTTPServer((host, port), CallbackHandler)
    server.timeout = CALLBACK_TIMEOUT_SECONDS
    server.auth_result = None

    server.handle_request() 
    server.server_close()

    return server.auth_result


def exchange_code_for_tokens(
    client_id: str, redirect_uri: str, code: str, code_verifier: str
) -> dict:
    response = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": redirect_uri,
            "client_id": client_id,
            "code_verifier": code_verifier,
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def verify_access(access_token: str) -> None:
    response = requests.get(
        f"{API_BASE}/me/player/recently-played",
        headers={"Authorization": f"Bearer {access_token}"},
        params={"limit": 1},
        timeout=30,
    )
    print(f"Verificación recently-played -> HTTP {response.status_code}")
    if response.status_code != 200:
        print(response.text)


def main() -> None:
    load_dotenv()
    client_id = os.getenv("SPOTIFY_CLIENT_ID")
    redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI")

    if not client_id or not redirect_uri:
        raise SystemExit("Faltan SPOTIFY_CLIENT_ID o SPOTIFY_REDIRECT_URI en el .env")

    code_verifier = generate_code_verifier()
    code_challenge = generate_code_challenge(code_verifier)
    state = secrets.token_urlsafe(16)

    authorize_params = {
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "scope": " ".join(SCOPES),
        "state": state,
        "code_challenge_method": "S256",
        "code_challenge": code_challenge,
    }
    authorize_url = f"{AUTH_URL}?{urlencode(authorize_params)}"

    print("Abriendo el navegador para autorizar la app...")
    print(f"Si no se abre, copia esta URL:\n{authorize_url}\n")
    webbrowser.open(authorize_url)

    auth_result = wait_for_authorization_code(redirect_uri)

    if auth_result is None:
        raise SystemExit("Tiempo agotado: no se recibió ninguna respuesta de Spotify.")
    if auth_result["error"]:
        raise SystemExit(f"Spotify devolvió un error: {auth_result['error']}")
    if auth_result["state"] != state:
        raise SystemExit("El 'state' no coincide: posible CSRF, abortando.")
    if not auth_result["code"]:
        raise SystemExit("No se recibió el 'code' de autorización.")

    tokens = exchange_code_for_tokens(
        client_id, redirect_uri, auth_result["code"], code_verifier
    )

    verify_access(tokens["access_token"])

    print("\n" + "=" * 60)
    print("Copia esta línea en tu archivo .env (NO la subas a GitHub):\n")
    print(f"SPOTIFY_REFRESH_TOKEN={tokens['refresh_token']}")
    print("=" * 60)


if __name__ == "__main__":
    main()