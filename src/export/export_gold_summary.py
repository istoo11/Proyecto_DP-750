import json
import os
from datetime import datetime, timezone

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

CATALOG = "spotify_lakehouse"
OUTPUT_PATH = f"/Volumes/{CATALOG}/raw/landing/exports/gold_summary.json"
TOP_N_ARTISTS = 10

spark = SparkSession.builder.getOrCreate()


def rows_to_dicts(dataframe):
    return [row.asDict() for row in dataframe.collect()]


def build_by_hour():
    hourly_df = spark.read.table(f"{CATALOG}.gold.listening_by_hour")
    by_hour_df = (
        hourly_df.groupBy("local_hour", "time_slot")
        .agg(
            F.sum("n_plays").alias("n_plays"),
            F.sum("minutes_listened").alias("minutes_listened"),
        )
        .orderBy("local_hour")
        .select(
            F.col("local_hour").alias("hour"),
            "time_slot",
            "n_plays",
            F.round("minutes_listened", 1).alias("minutes_listened"),
        )
    )
    return rows_to_dicts(by_hour_df)


def build_daily():
    daily_df = (
        spark.read.table(f"{CATALOG}.gold.repeat_vs_discovery")
        .orderBy("local_date")
        .select(
            F.col("local_date").cast("string").alias("date"),
            "n_plays",
            "n_discovery_plays",
            "n_repeat_plays",
            "minutes_listened",
        )
    )
    return rows_to_dicts(daily_df)


def build_top_artists():
    artists_df = (
        spark.read.table(f"{CATALOG}.gold.minutes_by_artist")
        .orderBy("rank")
        .limit(TOP_N_ARTISTS)
        .select("rank", "artist_name", "n_plays", "minutes_listened")
    )
    return rows_to_dicts(artists_df)


def main():
    by_hour = build_by_hour()
    daily = build_daily()
    top_artists = build_top_artists()
    distinct_artists = spark.read.table(f"{CATALOG}.gold.minutes_by_artist").count()

    total_plays = sum(row["n_plays"] for row in daily)
    total_discovery = sum(row["n_discovery_plays"] for row in daily)
    total_minutes = sum(row["minutes_listened"] for row in daily)

    if total_plays > 0:
        discovery_rate = round(total_discovery / total_plays, 4)
    else:
        discovery_rate = 0.0

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "kpis": {
            "total_plays": total_plays,
            "total_minutes": round(total_minutes, 1),
            "distinct_artists": distinct_artists,
            "discovery_rate": discovery_rate,
        },
        "by_hour": by_hour,
        "daily": daily,
        "top_artists": top_artists,
    }

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as output_file:
        json.dump(summary, output_file, ensure_ascii=False, indent=2)

    print(f"Resumen escrito en {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
