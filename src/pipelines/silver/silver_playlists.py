from pyspark.sql import SparkSession
spark = SparkSession.builder.getOrCreate()

from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.temporary_view(name="playlists_cleaned")
@dp.expect_or_drop("valid_playlist_id", "playlist_id IS NOT NULL")
@dp.expect("has_name", "playlist_name IS NOT NULL")
def playlists_cleaned():
    bronze_df = spark.readStream.table("bronze.playlists")

    exploded_df = bronze_df.select(
        F.explode("payload.items").alias("item"),
        F.to_timestamp("extracted_at").alias("extracted_at"),
    )

    playlists_df = exploded_df.select(
        F.col("item.id").alias("playlist_id"),
        F.col("item.name").alias("playlist_name"),
        F.col("item.description").alias("playlist_description"),
        F.col("item.public").alias("is_public"),
        F.col("item.collaborative").alias("is_collaborative"),
        F.col("item.snapshot_id").alias("snapshot_id"),
        F.col("item.owner.id").alias("owner_id"),
        F.col("extracted_at"),
    )
    return playlists_df


dp.create_streaming_table(
    name="silver.dim_playlist",
    comment="Playlists con historial de cambios (SCD Type 2).",
    cluster_by=["playlist_id"],
    table_properties={"quality": "silver", "delta.enableDeletionVectors": "true"},
)

dp.create_auto_cdc_flow(
    target="silver.dim_playlist",
    source="playlists_cleaned",
    keys=["playlist_id"],
    sequence_by=F.col("extracted_at"),
    stored_as_scd_type=2,
    track_history_column_list=[
        "playlist_name", "playlist_description", "is_public", "is_collaborative",
    ],
)