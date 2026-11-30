
from pyspark.sql import SparkSession

spark = (
    SparkSession.builder
    .appName("KKT-Kafka-Test")
    .master("local[*]")
    .config(
        "spark.jars.packages",
        "org.apache.spark:spark-sql-kafka-0-10_2.13:4.3.0"
    )
    .getOrCreate()
)

print("Spark version:", spark.version)
print("Подключаемся к Kafka...")

kafka_stream = (
    spark.readStream
    .format("kafka")
    .option("kafka.bootstrap.servers", "localhost:9092")
    .option("subscribe", "valid-receipts-topic")
    .option("startingOffsets", "earliest")
    .load()
)

messages = kafka_stream.selectExpr(
    "CAST(value AS STRING) AS receipt_json"
)

query = (
    messages.writeStream
    .format("console")
    .outputMode("append")
    .trigger(availableNow=True)
    .start()
)

query.awaitTermination()

print("Подключение к Kafka успешно!")
spark.stop()
