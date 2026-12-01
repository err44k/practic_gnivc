import os
from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware
from datetime import date

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from psycopg.errors import ForeignKeyViolation
from psycopg.rows import dict_row


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

app = FastAPI(
    title="KKT Analytics API",
    description="API Р°РЅР°Р»РёС‚РёС‡РµСЃРєРѕР№ СЃРёСЃС‚РµРјС‹ РѕР±СЂР°Р±РѕС‚РєРё РґР°РЅРЅС‹С… РљРљРў",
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
    return {"message": "KKT Analytics API СЂР°Р±РѕС‚Р°РµС‚"}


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

@app.get("/checks/export")
def export_checks():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    c.check_id,
                    c.created_at,
                    c.check_sum,
                    c.user_id,
                    c.org_id,
                    o.org_name,
                    o.legal_form,
                    c.invoice_id,
                    c.invoice_type,
                    c.invoice_sum,
                    c.payment_type,
                    COALESCE(
                        jsonb_agg(
                            jsonb_build_object(
                                'item_id', i.item_id,
                                'item_name', i.item_name,
                                'item_price', i.item_price,
                                'item_type', i.item_type,
                                'product_type', i.product_type,
                                'item_quantity', i.item_quantity,
                                'item_sum', i.item_sum
                            ) ORDER BY i.item_id
                        ) FILTER (WHERE i.item_id IS NOT NULL),
                        '[]'::jsonb
                    ) AS items
                FROM checks c
                LEFT JOIN organizations o
                    ON c.org_id = o.org_id
                LEFT JOIN items i
                    ON c.check_id = i.check_id
                GROUP BY c.check_id, o.org_name, o.legal_form
                ORDER BY c.created_at DESC
            """)
            return cursor.fetchall()

@app.get("/checks/{check_id}")
def get_check_details(check_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    c.check_id,
                    c.created_at,
                    c.check_sum,
                    c.user_id,
                    c.org_id,
                    o.org_name,
                    o.legal_form,
                    c.invoice_id,
                    c.invoice_type,
                    c.invoice_sum,
                    c.payment_type
                FROM checks c
                LEFT JOIN organizations o
                    ON c.org_id = o.org_id
                WHERE c.check_id = %s
            """, (check_id,))

            check = cursor.fetchone()

            if check is None:
                raise HTTPException(
                    status_code=404,
                    detail="Р§РµРє РЅРµ РЅР°Р№РґРµРЅ"
                )

            cursor.execute("""
                SELECT
                    item_id,
                    item_name,
                    item_price,
                    item_type,
                    product_type,
                    item_quantity,
                    item_sum
                FROM items
                WHERE check_id = %s
                ORDER BY item_id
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


@app.get("/analytics/organizations")
def get_organization_analytics():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    o.org_id,
                    o.org_name,
                    COUNT(c.check_id) AS receipt_count,
                    COALESCE(SUM(c.check_sum), 0) AS total_revenue,
                    COALESCE(ROUND(AVG(c.check_sum), 2), 0)
                        AS average_receipt
                FROM organizations o
                LEFT JOIN checks c
                    ON o.org_id = c.org_id
                GROUP BY o.org_id, o.org_name
                ORDER BY total_revenue DESC
            """)
            return cursor.fetchall()

@app.get("/analytics/daily")
def get_daily_analytics():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    DATE(created_at) AS date,
                    COUNT(check_id) AS receipt_count,
                    SUM(check_sum) AS total_revenue,
                    ROUND(AVG(check_sum), 2) AS average_receipt
                FROM checks
                GROUP BY DATE(created_at)
                ORDER BY date DESC
            """)
            return cursor.fetchall()



@app.get("/users")
def get_users():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT user_id
                FROM users
                ORDER BY user_id
            """)
            return cursor.fetchall()


@app.post("/users", status_code=201)
def create_user():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO users DEFAULT VALUES
                RETURNING user_id
            """)
            return cursor.fetchone()


@app.delete("/users/{user_id}")
def delete_user(user_id: int):
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM users
                    WHERE user_id = %s
                    RETURNING user_id
                """, (user_id,))

                result = cursor.fetchone()

                if result is None:
                    raise HTTPException(
                        status_code=404,
                        detail="РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ РЅРµ РЅР°Р№РґРµРЅ"
                    )

                return {
                    "message": "РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ СѓРґР°Р»С‘РЅ",
                    "user_id": result["user_id"]
                }

    except ForeignKeyViolation:
        raise HTTPException(
            status_code=409,
            detail="РќРµР»СЊР·СЏ СѓРґР°Р»РёС‚СЊ РїРѕР»СЊР·РѕРІР°С‚РµР»СЏ: РѕРЅ СЃРІСЏР·Р°РЅ СЃ С‡РµРєР°РјРё"
        )



class OrganizationCreate(BaseModel):
    org_name: str = Field(min_length=1, max_length=255)
    legal_form: str = Field(min_length=1, max_length=10)


class OrganizationUpdate(BaseModel):
    org_name: str = Field(min_length=1, max_length=255)
    legal_form: str = Field(min_length=1, max_length=10)

class InvoiceCreate(BaseModel):
    invoice_id: int = Field(gt=0)
    invoice_type: int | None = None
    invoice_sum: float | None = Field(default=None, ge=0)
    user_id: int | None = None
    org_id: int | None = None


class InvoiceUpdate(BaseModel):
    invoice_type: int | None
    invoice_sum: float | None = Field(ge=0)
    user_id: int | None
    org_id: int | None


@app.post("/organizations", status_code=201)
def create_organization(data: OrganizationCreate):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                INSERT INTO organizations (org_name, legal_form)
                VALUES (%s, %s)
                RETURNING org_id, org_name, legal_form
            """, (data.org_name, data.legal_form))

            return cursor.fetchone()


@app.put("/organizations/{org_id}")
def update_organization(
    org_id: int,
    data: OrganizationUpdate
):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                UPDATE organizations
                SET org_name = %s,
                    legal_form = %s
                WHERE org_id = %s
                RETURNING org_id, org_name, legal_form
            """, (data.org_name, data.legal_form, org_id))

            result = cursor.fetchone()

            if result is None:
                raise HTTPException(
                    status_code=404,
                    detail="РћСЂРіР°РЅРёР·Р°С†РёСЏ РЅРµ РЅР°Р№РґРµРЅР°"
                )

            return result


@app.delete("/organizations/{org_id}")
def delete_organization(org_id: int):
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM organizations
                    WHERE org_id = %s
                    RETURNING org_id
                """, (org_id,))

                result = cursor.fetchone()

                if result is None:
                    raise HTTPException(
                        status_code=404,
                        detail="РћСЂРіР°РЅРёР·Р°С†РёСЏ РЅРµ РЅР°Р№РґРµРЅР°"
                    )

                return {
                    "message": "РћСЂРіР°РЅРёР·Р°С†РёСЏ СѓРґР°Р»РµРЅР°",
                    "org_id": result["org_id"]
                }

    except ForeignKeyViolation:
        raise HTTPException(
            status_code=409,
            detail="РќРµР»СЊР·СЏ СѓРґР°Р»РёС‚СЊ РѕСЂРіР°РЅРёР·Р°С†РёСЋ: СЃ РЅРµР№ СЃРІСЏР·Р°РЅС‹ С‡РµРєРё"
        )

@app.get("/invoices")
def get_invoices():
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    i.invoice_id,
                    i.invoice_type,
                    i.invoice_sum,
                    i.user_id,
                    i.org_id,
                    i.created_at,
                    COUNT(c.check_id) AS check_count
                FROM invoices i
                LEFT JOIN checks c ON c.invoice_id = i.invoice_id
                GROUP BY i.invoice_id
                ORDER BY i.created_at DESC
            """)
            return cursor.fetchall()


@app.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM invoices
                WHERE invoice_id = %s
            """, (invoice_id,))

            invoice = cursor.fetchone()

            if not invoice:
                raise HTTPException(
                    status_code=404,
                    detail="РЎС‡С‘С‚ РЅРµ РЅР°Р№РґРµРЅ"
                )

            cursor.execute("""
                SELECT
                    check_id,
                    created_at,
                    check_sum,
                    payment_type
                FROM checks
                WHERE invoice_id = %s
                ORDER BY created_at DESC
            """, (invoice_id,))

            checks = cursor.fetchall()

            return {
                "invoice": invoice,
                "checks": checks
            }


@app.post("/invoices", status_code=201)
def create_invoice(data: InvoiceCreate):
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO invoices (
                        invoice_id,
                        invoice_type,
                        invoice_sum,
                        user_id,
                        org_id
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING *
                """, (
                    data.invoice_id,
                    data.invoice_type,
                    data.invoice_sum,
                    data.user_id,
                    data.org_id
                ))

                return cursor.fetchone()

    except ForeignKeyViolation:
        raise HTTPException(
            status_code=409,
            detail="РЈРєР°Р·Р°РЅРЅС‹Р№ РїРѕР»СЊР·РѕРІР°С‚РµР»СЊ РёР»Рё РѕСЂРіР°РЅРёР·Р°С†РёСЏ РЅРµ РЅР°Р№РґРµРЅС‹"
        )


@app.put("/invoices/{invoice_id}")
def update_invoice(invoice_id: int, data: InvoiceUpdate):
    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    UPDATE invoices
                    SET
                        invoice_type = %s,
                        invoice_sum = %s,
                        user_id = %s,
                        org_id = %s
                    WHERE invoice_id = %s
                    RETURNING *
                """, (
                    data.invoice_type,
                    data.invoice_sum,
                    data.user_id,
                    data.org_id,
                    invoice_id
                ))

                result = cursor.fetchone()

                if not result:
                    raise HTTPException(
                        status_code=404,
                        detail="РЎС‡С‘С‚ РЅРµ РЅР°Р№РґРµРЅ"
                    )

                return result

    except ForeignKeyViolation:
        raise HTTPException(
            status_code=409,
            detail="РЈРєР°Р·Р°РЅРЅС‹Р№ РїРѕР»СЊР·РѕРІР°С‚РµР»СЊ РёР»Рё РѕСЂРіР°РЅРёР·Р°С†РёСЏ РЅРµ РЅР°Р№РґРµРЅС‹"
        )


@app.delete("/invoices/{invoice_id}")
def delete_invoice(invoice_id: int):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT invoice_id
                FROM invoices
                WHERE invoice_id = %s
            """, (invoice_id,))

            if not cursor.fetchone():
                raise HTTPException(
                    status_code=404,
                    detail="РЎС‡С‘С‚ РЅРµ РЅР°Р№РґРµРЅ"
                )

            cursor.execute("""
                SELECT COUNT(*) AS check_count
                FROM checks
                WHERE invoice_id = %s
            """, (invoice_id,))

            if cursor.fetchone()["check_count"] > 0:
                raise HTTPException(
                    status_code=409,
                    detail="РќРµР»СЊР·СЏ СѓРґР°Р»РёС‚СЊ СЃС‡С‘С‚, Рє РєРѕС‚РѕСЂРѕРјСѓ РїСЂРёРІСЏР·Р°РЅС‹ С‡РµРєРё"
                )

            cursor.execute("""
                DELETE FROM invoices
                WHERE invoice_id = %s
            """, (invoice_id,))

            return {
                "message": "РЎС‡С‘С‚ СѓСЃРїРµС€РЅРѕ СѓРґР°Р»С‘РЅ",
                "invoice_id": invoice_id
            }

@app.get("/processing/logs")
def get_processing_logs(limit: int = 100):
    if limit < 1 or limit > 1000:
        raise HTTPException(
            status_code=400,
            detail="Р›РёРјРёС‚ РґРѕР»Р¶РµРЅ Р±С‹С‚СЊ РѕС‚ 1 РґРѕ 1000"
        )

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    check_id,
                    processed_at,
                    is_valid,
                    validation_message
                FROM processed_receipts
                ORDER BY processed_at DESC
                LIMIT %s
            """, (limit,))

            return cursor.fetchall()


@app.get("/processing/errors")
def get_processing_errors(limit: int = 100):
    if limit < 1 or limit > 1000:
        raise HTTPException(
            status_code=400,
            detail="Р›РёРјРёС‚ РґРѕР»Р¶РµРЅ Р±С‹С‚СЊ РѕС‚ 1 РґРѕ 1000"
        )

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    check_id,
                    processed_at,
                    validation_message
                FROM processed_receipts
                WHERE is_valid = FALSE
                ORDER BY processed_at DESC
                LIMIT %s
            """, (limit,))

            return cursor.fetchall()
