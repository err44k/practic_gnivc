import os
from psycopg.types.json import Jsonb
from pathlib import Path

import psycopg
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)


def get_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )

def is_receipt_processed(check_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM processed_receipts
                    WHERE check_id = %s
                )
                """,
                (check_id,)
            )
            return cursor.fetchone()[0]


def save_processing_result(check_id, is_valid, message):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO processed_receipts
                    (check_id, is_valid, validation_message)
                VALUES (%s, %s, %s)
                """,
                (check_id, is_valid, message)
            )

def save_receipt(receipt, validation_message):
    with get_connection() as connection:
        with connection.cursor() as cursor:

            cursor.execute(
                """
                INSERT INTO checks (
                    check_id,
                    created_at,
                    check_sum,
                    org_id
                )
                VALUES (%s, %s, %s, %s)
                """,
                (
                    receipt["check_id"],
                    receipt["created_at"],
                    receipt["check_sum"],
                    receipt["org_id"]
                )
            )

            for item in receipt["items"]:
                cursor.execute(
                    """
                    INSERT INTO items (
                        item_name,
                        item_price,
                        item_type,
                        item_quantity,
                        item_sum,
                        check_id
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        item["item_name"],
                        item["item_price"],
                        item["item_type"],
                        item["item_quantity"],
                        item["item_sum"],
                        receipt["check_id"]
                    )
                )

            cursor.execute(
                """
                INSERT INTO processed_receipts (
                    check_id,
                    is_valid,
                    validation_message
                )
                VALUES (%s, %s, %s)
                """,
                (
                    receipt["check_id"],
                    True,
                    validation_message
                )
            )

            cursor.execute(
                """
                INSERT INTO receipt_outbox (check_id, payload)
                VALUES (%s, %s)
                """,
                (
                    receipt["check_id"],
                    Jsonb(receipt)
                )
            )
