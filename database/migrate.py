from pathlib import Path

import psycopg
from dotenv import load_dotenv
import os


BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
MIGRATIONS_DIR = BASE_DIR / "migrations"

load_dotenv(PROJECT_DIR / ".env")


def get_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
    )


def run_migrations():
    MIGRATIONS_DIR.mkdir(exist_ok=True)

    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version VARCHAR(255) PRIMARY KEY,
                    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
            """)

            cursor.execute(
                "SELECT version FROM schema_migrations"
            )
            applied = {row[0] for row in cursor.fetchall()}

            migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))

            for migration_file in migration_files:
                version = migration_file.name

                if version in applied:
                    print(f"Уже применена: {version}")
                    continue

                print(f"Применяю: {version}")

                sql = migration_file.read_text(encoding="utf-8")
                cursor.execute(sql, prepare=False)

                cursor.execute(
                    """
                    INSERT INTO schema_migrations (version)
                    VALUES (%s)
                    """,
                    (version,)
                )

                print(f"Успешно применена: {version}")


if __name__ == "__main__":
    try:
        run_migrations()
        print("Миграции выполнены.")
    except Exception as error:
        print(f"Ошибка миграции: {error}")
        raise