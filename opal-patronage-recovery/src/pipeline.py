"""Clean the Opal trip files with PySpark into bronze, silver and gold Parquet layers, then answer the
questions in sql/ with Spark SQL.

Usage:
    python src/pipeline.py

Reads data/raw/<mode>.csv and writes:
- data/bronze: every raw row as text, plus its mode. Nothing is dropped.
- data/silver: typed and cleaned rows (month, mode, line, card type and group, trips), one row per
  month, mode, line and card type. Rows that break a rule are counted by reason and left out.
- data/gold: monthly trips by mode and card group. Line names change too often over ten years
  (T1 was split in 2017 and merged again in 2024) to compare lines, so gold is kept at mode level.

Then runs every check in sql/checks/ (each must return 0 rows), writes outputs/data_quality.json,
and saves the result of each sql/0*.sql query to outputs/<query name>.csv.
"""

import glob
import json
import os
from functools import reduce

from pyspark.sql import Column, DataFrame, SparkSession
from pyspark.sql import functions as F

ROOT = os.path.join(os.path.dirname(__file__), "..")
MODES = {"train": "Train", "metro": "Metro", "bus": "Bus", "ferry": "Ferry", "lightrail": "Light rail"}
# First match wins, so Child/Youth single tickets and day passes are not counted as Adult.
# CTP is contactless payment (a bank card or phone tapped on), which is always charged the adult fare.
CARD_GROUPS = [
    ("Child/Youth", "Child/Youth"),
    ("Adult", "Adult|^Day Pass without SAF$|^CTP$"),
    ("Concession", "^Concession$"),
    ("Senior/Pensioner", "^Senior/Pensioner$"),
    ("School Student", "^School Student$"),
]


def spark_session() -> SparkSession:
    return (
        SparkSession.builder.master("local[*]")
        .appName("opal-patronage-recovery")
        .config("spark.ui.enabled", "false")
        .config("spark.sql.shuffle.partitions", "8")  # small data: the default 200 only adds overhead
        .getOrCreate()
    )


def bronze(spark: SparkSession, raw_dir: str) -> DataFrame:
    """Every row of every file as text. Column 3 is 'Line' or, for bus, 'Contract_region'."""
    frames = [
        spark.read.csv(os.path.join(raw_dir, f"{mode}.csv"), header=True)
        .toDF("year_month", "card_type", "line", "trips")
        .withColumn("mode", F.lit(label))
        for mode, label in MODES.items()
    ]
    return reduce(DataFrame.unionByName, frames)


def card_group(card_type: Column) -> Column:
    groups = F.lit("Other")
    for group, pattern in reversed(CARD_GROUPS):
        groups = F.when(card_type.rlike(pattern), group).otherwise(groups)
    return groups


def silver(raw: DataFrame) -> tuple[DataFrame, dict[str, int]]:
    """Type and clean the bronze rows. Returns the clean rows and how many were rejected by each rule."""
    typed = raw.select(
        # Months come as 'Jul-16' or 'Jul-2016'.
        F.to_date(F.regexp_replace(F.trim("year_month"), r"-(\d{2})$", "-20$1"), "MMM-yyyy").alias("month"),
        "mode",
        F.trim("line").alias("line"),
        F.trim("card_type").alias("card_type"),
        F.round(F.trim("trips").cast("double")).cast("long").alias("trips"),  # metro counts are estimates
    ).withColumn("card_group", card_group(F.col("card_type")))
    rules = {
        "bad_month": F.col("month").isNull(),
        "missing_line_or_card": F.col("line").isNull() | F.col("card_type").isNull(),
        "bad_trips": F.col("trips").isNull() | (F.col("trips") < 0),
    }
    rejected = F.lit(None).cast("string")
    for reason, broken in reversed(rules.items()):
        rejected = F.when(broken, reason).otherwise(rejected)
    typed = typed.withColumn("rejected", rejected).cache()
    found = typed.where("rejected is not null").groupBy("rejected").count().collect()
    counts = {reason: 0 for reason in rules} | {r["rejected"]: r["count"] for r in found}
    # Light rail has one row per tap-on station but no station column, so rows are summed, never deduplicated.
    clean = (
        typed.where("rejected is null")
        .groupBy("month", "mode", "line", "card_type", "card_group")
        .agg(F.sum("trips").alias("trips"))
    )
    return clean, counts


def gold(clean: DataFrame) -> DataFrame:
    """Monthly trips by mode and card group."""
    return clean.groupBy("month", "mode", "card_group").agg(F.sum("trips").alias("trips"))


def run_sql(spark: SparkSession, pattern: str) -> dict[str, DataFrame]:
    results = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "sql", pattern))):
        with open(path) as f:
            results[os.path.splitext(os.path.basename(path))[0]] = spark.sql(f.read())
    return results


def main() -> None:
    spark = spark_session()
    data, out = os.path.join(ROOT, "data"), os.path.join(ROOT, "outputs")
    os.makedirs(out, exist_ok=True)

    bronze(spark, os.path.join(data, "raw")).write.mode("overwrite").parquet(os.path.join(data, "bronze"))
    raw = spark.read.parquet(os.path.join(data, "bronze"))
    clean, rejected = silver(raw)
    clean.write.mode("overwrite").partitionBy("mode").parquet(os.path.join(data, "silver"))
    spark.read.parquet(os.path.join(data, "silver")).createOrReplaceTempView("silver")
    gold(spark.table("silver")).write.mode("overwrite").parquet(os.path.join(data, "gold"))
    spark.read.parquet(os.path.join(data, "gold")).createOrReplaceTempView("gold_monthly")

    failed = {name: df.count() for name, df in run_sql(spark, "checks/*.sql").items()}
    quality = {
        "bronze_rows": raw.count(),
        "rejected": rejected,
        "silver_rows": spark.table("silver").count(),
        "gold_rows": spark.table("gold_monthly").count(),
        "checks_failed": {k: v for k, v in failed.items() if v},
        "checks_run": sorted(failed),
    }
    with open(os.path.join(out, "data_quality.json"), "w") as f:
        json.dump(quality, f, indent=2)
    if quality["checks_failed"]:
        raise SystemExit(f"data quality checks failed: {quality['checks_failed']}")

    for name, df in run_sql(spark, "0*.sql").items():
        result = df.toPandas()
        result.to_csv(os.path.join(out, f"{name}.csv"), index=False)
        print(f"\n== {name} ==\n{result.to_string(index=False)}")
    spark.stop()


if __name__ == "__main__":
    main()
