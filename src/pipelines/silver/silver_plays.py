from pyspark.sql import SparkSession
spark = SparkSession.builder.getOrCreate()

from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.temporary_view(name="plays_cleaned")
@dp.expect_or_drop("valid_played_at", "played_at IS NOT NULL")
@dp.expect_or_drop("valid_track_id", "track_id IS NOT NULL")   
@dp.expect_or_drop("valid_artist_id", "artist_id IS NOT NULL")
@dp.expect("positive_duration", "duration_ms > 0")       
def plays_cleaned():
    bronze_df = spark.readStream.table("bronze.recently_played")

    exploded_df = bronze_df.select(
        F.explode("payload.items").alias("item"),
        F.col("_ingested_at"),
        F.col("_source_file"),
    )

    plays_df = exploded_df.select(
        F.to_timestamp("item.played_at").alias("played_at"),
        F.to_date(F.to_timestamp("item.played_at")).alias("played_date"),
        F.col("item.track.id").alias("track_id"),
        F.col("item.track.name").alias("track_name"),
        F.col("item.track.duration_ms").cast("long").alias("duration_ms"),
        F.col("item.track.explicit").alias("is_explicit"),
        F.col("item.track.album.id").alias("album_id"),
        F.col("item.track.album.name").alias("album_name"),
        F.col("item.track.album.release_date").alias("album_release_date"),
        F.col("item.track.artists")[0]["id"].alias("artist_id"),
        F.col("item.track.artists")[0]["name"].alias("artist_name"),
        F.col("item.context.type").alias("context_type"),
        F.col("item.context.uri").alias("context_uri"),
        F.col("_ingested_at"),
        F.col("_source_file"),
    )
    return plays_df

dp.create_streaming_table(
    name="silver.plays",
    comment="Una fila por reproducción (played_at + track_id), sin duplicados.",
    cluster_by=["played_date", "artist_id"], 
    table_properties={
        "quality": "silver",
        "delta.enableDeletionVectors": "true",  
    },
)

dp.create_auto_cdc_flow(
    target="silver.plays",
    source="plays_cleaned",
    keys=["played_at", "track_id"],
    sequence_by=F.struct(F.col("_ingested_at"), F.col("_source_file")),
    stored_as_scd_type=1,
)

dp.create_streaming_table(
    name="silver.dim_track",
    comment="Una fila por pista, con los últimos atributos observados.",
    cluster_by=["track_id"],
    table_properties={"quality": "silver", "delta.enableDeletionVectors": "true"},
)

dp.create_auto_cdc_flow(
    target="silver.dim_track",
    source="plays_cleaned",
    keys=["track_id"],
    sequence_by=F.struct(F.col("_ingested_at"), F.col("_source_file")),
    column_list=[
        "track_id", "track_name", "duration_ms", "is_explicit",
        "album_id", "album_name", "album_release_date", "artist_id",
    ],
    stored_as_scd_type=1,
)

dp.create_streaming_table(
    name="silver.dim_artist",
    comment="Una fila por artista principal observado en las reproducciones.",
    cluster_by=["artist_id"],
    table_properties={"quality": "silver", "delta.enableDeletionVectors": "true"},
)

dp.create_auto_cdc_flow(
    target="silver.dim_artist",
    source="plays_cleaned",
    keys=["artist_id"],
    sequence_by=F.struct(F.col("_ingested_at"), F.col("_source_file")),
    column_list=["artist_id", "artist_name"],
    stored_as_scd_type=1,
)