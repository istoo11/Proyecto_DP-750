from pyspark import pipelines as dp
from pyspark.sql import functions as F

LANDING_PATH = spark.conf.get("landing_path")

def read_raw_endpoint(endpoint_name):
    """Lee con Auto Loader la carpeta raw_events/<endpoint_name>/ y añade metadatos."""
    source_path = f"{LANDING_PATH}/raw_events/{endpoint_name}/"

    raw_df = (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "json")
        .option("cloudFiles.inferColumnTypes", "true")
        # 'rescue': el esquema no evoluciona; lo inesperado va a _rescued_data
        .option("cloudFiles.schemaEvolutionMode", "rescue")
        .load(source_path)
    )

    bronze_df = (
        raw_df
        .withColumn("_ingested_at", F.current_timestamp())
        .withColumn("_source_file", F.col("_metadata.file_path"))
        .withColumn("_source_file_modified_at", F.col("_metadata.file_modification_time"))
    )
    return bronze_df


@dp.table(
    name="bronze.recently_played",
    comment="Respuestas crudas de GET /me/player/recently-played, una fila por fichero.",
    table_properties={"quality": "bronze"},
)
def bronze_recently_played():
    return read_raw_endpoint("recently_played")


@dp.table(
    name="bronze.top_tracks",
    comment="Respuestas crudas de GET /me/top/tracks (params.time_range indica el rango).",
    table_properties={"quality": "bronze"},
)
def bronze_top_tracks():
    return read_raw_endpoint("top_tracks")


@dp.table(
    name="bronze.top_artists",
    comment="Respuestas crudas de GET /me/top/artists (params.time_range indica el rango).",
    table_properties={"quality": "bronze"},
)
def bronze_top_artists():
    return read_raw_endpoint("top_artists")


@dp.table(
    name="bronze.playlists",
    comment="Respuestas crudas de GET /me/playlists.",
    table_properties={"quality": "bronze"},
)
def bronze_playlists():
    return read_raw_endpoint("playlists")