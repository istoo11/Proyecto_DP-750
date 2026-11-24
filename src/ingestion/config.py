import os

from dotenv import load_dotenv

load_dotenv()

SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_REFRESH_TOKEN = os.getenv("SPOTIFY_REFRESH_TOKEN")

DATABRICKS_HOST = os.getenv("DATABRICKS_HOST")
DATABRICKS_TOKEN = os.getenv("DATABRICKS_TOKEN")

CATALOG = os.getenv("DATABRICKS_CATALOG", "spotify_lakehouse")
SCHEMA = os.getenv("DATABRICKS_SCHEMA", "raw")
VOLUME = os.getenv("DATABRICKS_VOLUME", "landing")

VOLUME_ROOT = f"/Volumes/{CATALOG}/{SCHEMA}/{VOLUME}"
LOCAL_ROOT = "landing_local"