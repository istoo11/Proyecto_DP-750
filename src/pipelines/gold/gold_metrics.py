from pyspark import pipelines as dp
from pyspark.sql import functions as F
from pyspark.sql.window import Window

TIME_ZONE = spark.conf.get("time_zone", "Europe/Madrid")


def read_plays_with_local_time():
    """Lee silver.plays y añade fecha, hora y día de la semana en hora local."""
    plays_df = spark.read.table("silver.plays")

    played_at_local = F.from_utc_timestamp(F.col("played_at"), TIME_ZONE)

    local_df = plays_df.withColumn("played_at_local", played_at_local)
    local_df = local_df.withColumn("local_date", F.to_date(F.col("played_at_local")))
    local_df = local_df.withColumn("local_hour", F.hour(F.col("played_at_local")))
    local_df = local_df.withColumn("local_day_of_week", F.dayofweek(F.col("played_at_local")))
    return local_df

@dp.materialized_view(
    name="gold.listening_by_hour",
    comment="Reproducciones y minutos por hora local, franja del día y tipo de día.",
    table_properties={"quality": "gold"},
)
def listening_by_hour():
    plays_df = read_plays_with_local_time()

    day_type_col = (
        F.when(F.col("local_day_of_week").isin(1, 7), "weekend")
        .otherwise("weekday")
    )
    time_slot_col = (
        F.when(F.col("local_hour") < 6, "night")
        .when(F.col("local_hour") < 12, "morning")
        .when(F.col("local_hour") < 18, "afternoon")
        .otherwise("evening")
    )

    classified_df = plays_df.withColumn("day_type", day_type_col)
    classified_df = classified_df.withColumn("time_slot", time_slot_col)

    result_df = classified_df.groupBy("day_type", "time_slot", "local_hour").agg(
        F.count("*").alias("n_plays"),
        F.round(F.sum("duration_ms") / 60000, 2).alias("minutes_listened"),
        F.countDistinct("track_id").alias("distinct_tracks"),
        F.countDistinct("artist_id").alias("distinct_artists"),
    )
    return result_df

@dp.materialized_view(
    name="gold.repeat_vs_discovery",
    comment="Por día local: reproducciones de pistas nuevas (descubrimiento) frente a repetidas.",
    table_properties={"quality": "gold"},
)
def repeat_vs_discovery():
    plays_df = read_plays_with_local_time()

    track_window = Window.partitionBy("track_id").orderBy("played_at")
    numbered_df = plays_df.withColumn("play_number", F.row_number().over(track_window))
    flagged_df = numbered_df.withColumn("is_discovery", F.col("play_number") == 1)

    daily_df = flagged_df.groupBy("local_date").agg(
        F.count("*").alias("n_plays"),
        F.sum(F.when(F.col("is_discovery"), 1).otherwise(0)).alias("n_discovery_plays"),
        F.round(F.sum("duration_ms") / 60000, 2).alias("minutes_listened"),
    )

    result_df = daily_df.withColumn(
        "n_repeat_plays", F.col("n_plays") - F.col("n_discovery_plays")
    )
    result_df = result_df.withColumn(
        "discovery_rate", F.round(F.col("n_discovery_plays") / F.col("n_plays"), 4)
    )
    result_df = result_df.withColumn(
        "repeat_rate", F.round(F.col("n_repeat_plays") / F.col("n_plays"), 4)
    )
    return result_df

@dp.materialized_view(
    name="gold.minutes_by_artist",
    comment="Ranking de artistas por minutos escuchados (artista principal de cada pista).",
    table_properties={"quality": "gold"},
)

@dp.expect("positive_minutes", "minutes_listened > 0")
def minutes_by_artist():
    plays_df = spark.read.table("silver.plays").drop("artist_name")
    artists_df = spark.read.table("silver.dim_artist").select("artist_id", "artist_name")

    joined_df = plays_df.join(artists_df, on="artist_id", how="inner")

    totals_df = joined_df.groupBy("artist_id", "artist_name").agg(
        F.count("*").alias("n_plays"),
        F.round(F.sum("duration_ms") / 60000, 2).alias("minutes_listened"),
        F.countDistinct("track_id").alias("distinct_tracks"),
        F.min("played_at").alias("first_played_at"),
        F.max("played_at").alias("last_played_at"),
    )

    ranking_window = Window.orderBy(F.desc("minutes_listened"))
    result_df = totals_df.withColumn("rank", F.dense_rank().over(ranking_window))
    return result_df