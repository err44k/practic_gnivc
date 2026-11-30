
import json
import time

from kafka import KafkaProducer
from database import get_connection


producer = KafkaProducer(
    bootstrap_servers="localhost:9092",
    value_serializer=lambda value: json.dumps(
        value,
        ensure_ascii=False
    ).encode("utf-8")
)


def publish_pending_receipts():
    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute(
                """
                SELECT outbox_id, check_id, payload
                FROM receipt_outbox
                WHERE published_at IS NULL
                ORDER BY outbox_id
                LIMIT 100
                """
            )

            events = cursor.fetchall()

    for outbox_id, check_id, payload in events:
        try:
            producer.send(
                "valid-receipts-topic",
                value=payload
            ).get(timeout=10)

            with get_connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        UPDATE receipt_outbox
                        SET published_at = NOW()
                        WHERE outbox_id = %s
                          AND published_at IS NULL
                        """,
                        (outbox_id,)
                    )

            print(f"Чек {check_id} опубликован в Kafka")

        except Exception as error:
            print(f"Ошибка публикации чека {check_id}: {error}")


if __name__ == "__main__":
    print("Outbox Publisher запущен")

    try:
        while True:
            publish_pending_receipts()
            time.sleep(5)

    except KeyboardInterrupt:
        print("\nOutbox Publisher остановлен")

    finally:
        producer.close()
