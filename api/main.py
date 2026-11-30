import os
from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware
from datetime import date

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from psycopg.rows import dict_row


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

app = FastAPI(
    title="KKT Analytics API",
    description="API аналитической системы обработки данных ККТ",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        row_factory=dict_row
    )


@app.get("/")
def home():
    return {"message": "KKT Analytics API работает"}


@app.get("/analytics/summary")
def get_analytics_summary():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM analytics_summary WHERE id = 1")
            result = cursor.fetchone()

    return result or {}


@app.get("/analytics/products")
def get_product_sales():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT product_name, total_quantity, total_sales
                FROM product_sales
                ORDER BY total_sales DESC
            """)
            return cursor.fetchall()


@app.get("/analytics/revenue")
def get_revenue_history():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    DATE(created_at) AS date,
                    SUM(check_sum) AS revenue
                FROM checks
                GROUP BY DATE(created_at)
                ORDER BY date
            """)
            return cursor.fetchall()



@app.get("/checks")
def get_checks():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    c.check_id,
                    c.created_at,
                    c.check_sum,
                    o.org_name
                FROM checks c
                LEFT JOIN organizations o ON c.org_id = o.org_id
                ORDER BY c.created_at DESC
                LIMIT 100
            """)
            return cursor.fetchall()


@app.get("/checks/invalid")
def get_invalid_checks():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT check_id, processed_at, validation_message
                FROM processed_receipts
                WHERE is_valid = FALSE
                ORDER BY processed_at DESC
            """)
            return cursor.fetchall()


@app.get("/checks/search")
def search_checks(
    org_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    c.check_id,
                    c.created_at,
                    c.check_sum,
                    c.org_id,
                    o.org_name
                FROM checks c
                LEFT JOIN organizations o
                    ON c.org_id = o.org_id
                WHERE (%s::integer IS NULL OR c.org_id = %s::integer)
                AND (%s::date IS NULL OR c.created_at::date >= %s::date)
                AND (%s::date IS NULL OR c.created_at::date <= %s::date)
                ORDER BY c.created_at DESC
                LIMIT 100
                """,
                (
                    org_id, org_id,
                    date_from, date_from,
                    date_to, date_to,
                )
            )
            return cursor.fetchall()


@app.get("/checks/{check_id}")
def get_check_details(check_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT check_id, created_at, check_sum, user_id, org_id
                FROM checks
                WHERE check_id = %s
            """, (check_id,))
            check = cursor.fetchone()

            if check is None:
                raise HTTPException(
                    status_code=404,
                    detail="Чек не найден"
                )

            cursor.execute("""
                SELECT item_name, item_price, item_type,
                       item_quantity, item_sum
                FROM items
                WHERE check_id = %s
            """, (check_id,))
            check["items"] = cursor.fetchall()

    return check


@app.get("/organizations")
def get_organizations():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    o.org_id,
                    o.org_name,
                    o.legal_form,
                    COUNT(c.check_id) AS check_count
                FROM organizations o
                LEFT JOIN checks c
                    ON o.org_id = c.org_id
                GROUP BY
                    o.org_id,
                    o.org_name,
                    o.legal_form
                ORDER BY o.org_id
            """)
            return cursor.fetchall()
