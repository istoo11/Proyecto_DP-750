import argparse
import json
from datetime import datetime, timezone
from typing import Optional

from src.ingestion import config
from src.ingestion.spotify_auth import get_access_token
from src.ingestion.spotify_client import SpotifyClient
from src.ingestion.storage import LocalStorage, VolumeStorage

CURSOR_STATE_PATH = "_state/recently_played_cursor.json"
TIME_RANGES = ["short_term", "medium_term", "long_term"]


def build_storage(target: str):
    if target == "local":
        return LocalStorage(config.LOCAL_ROOT)
    return VolumeStorage(config.VOLUME_ROOT, config.DATABRICKS_HOST, config.DATABRICKS_TOKEN)


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def write_raw_file(storage, endpoint: str, payload: dict, params: Optional[dict] = None) -> None:
    extracted_at = now_utc()
    stamp = extracted_at.strftime("%Y%m%dT%H%M%SZ")

    envelope = {
        "endpoint": endpoint,
        "extracted_at": extracted_at.isoformat(),
        "params": params or {},
        "payload": payload,
    }
    relative_path = f"raw_events/{endpoint}/{endpoint}_{stamp}.json"
    saved_path = storage.write_text(relative_path, json.dumps(envelope, ensure_ascii=False))
    print(f"  guardado: {saved_path}")


def played_at_to_ms(played_at: str) -> int:
    parsed = datetime.fromisoformat(played_at.replace("Z", "+00:00"))
    return int(parsed.timestamp() * 1000)


def load_cursor(storage) -> Optional[int]:
    content = storage.read_text(CURSOR_STATE_PATH)
    if content is None:
        return None
    return json.loads(content)["after_ms"]


def save_cursor(storage, after_ms: int) -> None:
    storage.write_text(CURSOR_STATE_PATH, json.dumps({"after_ms": after_ms}))


def extract_recently_played(client: SpotifyClient, storage) -> None:
    print("recently-played")
    after_ms = load_cursor(storage)
    print(f"  cursor 'after' actual: {after_ms}")

    payload = client.get_recently_played(after_ms=after_ms)
    items = payload.get("items", [])

    if not items:
        print("  sin reproducciones nuevas, no se escribe nada")
        return

    if len(items) == 50 and after_ms is not None:
        print("  AVISO: 50 items devueltos; puede haber huecos si hubo más reproducciones")

    write_raw_file(storage, "recently_played", payload, params={"after": after_ms})

    newest_ms = max(played_at_to_ms(item["played_at"]) for item in items)
    save_cursor(storage, newest_ms)
    print(f"  {len(items)} reproducciones nuevas, nuevo cursor: {newest_ms}")


def extract_top_items(client: SpotifyClient, storage) -> None:
    for item_type in ["tracks", "artists"]:
        print(f"top_{item_type}")
        for time_range in TIME_RANGES:
            payload = client.get_top_items(item_type, time_range)
            write_raw_file(
                storage,
                f"top_{item_type}",
                payload,
                params={"time_range": time_range},
            )


def extract_playlists(client: SpotifyClient, storage) -> None:
    print("playlists")
    payload = client.get_playlists()
    write_raw_file(storage, "playlists", payload)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=["local", "volume"], default="local")
    args = parser.parse_args()

    access_token = get_access_token(config.SPOTIFY_CLIENT_ID, config.SPOTIFY_REFRESH_TOKEN)
    client = SpotifyClient(access_token)
    storage = build_storage(args.target)

    extract_recently_played(client, storage)
    extract_top_items(client, storage)
    extract_playlists(client, storage)
    print("Extracción terminada.")


if __name__ == "__main__":
    main()