import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    avg,
    col,
    count,
    explode,
    sum as spark_sum,
)
from pyspark.sql.types import (
    StructType,
    StructField,
    StringType,
    IntegerType,
    DoubleType,
    ArrayType,
)


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)


def get_db_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
    )


item_schema = StructType([
    StructField("item_name", StringType(), True),
    StructField("item_price", DoubleType(), True),
    StructField("item_type", IntegerType(), True),
    StructField("item_quantity", DoubleType(), True),
    StructField("item_sum", DoubleType(), True),
])

receipt_schema = StructType([
    StructField("check_id", IntegerType(), True),
    StructField("created_at", StringType(), True),
    StructField("org_id", IntegerType(), True),
    StructField("check_sum", DoubleType(), True),
    StructField("items", ArrayType(item_schema), True),
])


def save_analytics(batch_id, revenue, receipt_count, products):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute(
                """
                INSERT INTO spark_processed_batches (batch_id)
                VALUES (%s)
                ON CONFLICT (batch_id) DO NOTHING
                RETURNING batch_id
                """,
                (batch_id,)
            )

            if cursor.fetchone() is None:
                print(f"Пакет {batch_id} уже записан. Пропускаем.")
                return

            cursor.execute(
                """
                UPDATE analytics_summary
                SET
                    total_revenue = total_revenue + %s,
                    receipt_count = receipt_count + %s,
                    average_receipt =
                        (total_revenue + %s) /
                        (receipt_count + %s),
                    updated_at = NOW()
                WHERE id = 1
                """,
                (revenue, receipt_count, revenue, receipt_count)
            )

            cursor.executemany(
                """
                INSERT INTO product_sales (
                    product_name,
                    total_quantity,
                    total_sales
                )
                VALUES (%s, %s, %s)
                ON CONFLICT (product_name)
                DO UPDATE SET
                    total_quantity =
                        product_sales.total_quantity +
                        EXCLUDED.total_quantity,
                    total_sales =
                        product_sales.total_sales +
                        EXCLUDED.total_sales
                """,
                products
            )

    print("Аналитика успешно сохранена в PostgreSQL!")


spark = (
    SparkSession.builder
    .appName("KKT-Analytics")
    .master("local[*]")
    .config(
        "spark.jars.packages",
        "org.apache.spark:spark-sql-kafka-0-10_2.13:4.3.0"
    )
    .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")


kafka_stream = (
    spark.readStream
    .format("kafka")
    .option("kafka.bootstrap.servers", "localhost:9092")
    .option("subscribe", "valid-receipts-topic")
    .option("startingOffsets", "earliest")
    .load()
)


parsed_stream = (
    kafka_stream
    .select(
        col("value").cast("string").alias("receipt_json")
    )
    .selectExpr(
        "from_json(receipt_json, '" +
        receipt_schema.simpleString() +
        "') AS receipt"
    )
    .select("receipt.*")
    .filter(col("check_id").isNotNull())
    .dropDuplicates(["check_id"])
)


def process_batch(batch_df, batch_id):
    print(f"\n========== Пакет {batch_id} ==========")

    if batch_df.isEmpty():
        print("Новых чеков нет")
        return

    print("\nПолученные чеки:")
    batch_df.select(
        "check_id",
        "created_at",
        "check_sum"
    ).show(truncate=False)

    analytics = batch_df.agg(
        spark_sum("check_sum").alias("total_revenue"),
        count("check_id").alias("receipt_count"),
        avg("check_sum").alias("average_receipt")
    ).first()

    revenue = float(analytics["total_revenue"])
    receipt_count = int(analytics["receipt_count"])

    print("\nОбщая аналитика:")
    print(f"Выручка: {revenue}")
    print(f"Количество чеков: {receipt_count}")
    print(f"Средний чек: {analytics['average_receipt']}")

    products_df = (
        batch_df
        .select(explode("items").alias("item"))
        .groupBy(col("item.item_name").alias("item_name"))
        .agg(
            spark_sum("item.item_quantity").alias("total_quantity"),
            spark_sum("item.item_sum").alias("total_sales")
        )
    )

    products = [
        (
            row["item_name"],
            float(row["total_quantity"]),
            float(row["total_sales"])
        )
        for row in products_df.collect()
    ]

    print("\nПродажи по товарам:")
    products_df.orderBy(
        col("total_quantity").desc()
    ).show(truncate=False)

    save_analytics(
        batch_id,
        revenue,
        receipt_count,
        products
    )


checkpoint_path = (
    BASE_DIR
    / "spark-analytics"
    / "checkpoints"
    / "kkt-analytics"
)

query = (
    parsed_stream.writeStream
    .foreachBatch(process_batch)
    .outputMode("append")
    .option("checkpointLocation", str(checkpoint_path))
    .trigger(availableNow=True)
    .start()
)

query.awaitTermination()

print("\nАналитика завершена!")

spark.stop()
