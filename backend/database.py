"""Database connectivity; AI-assisted implementation for student review."""

import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv


def connect_database():
    """Open a connection using local settings or environment overrides."""
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    required = ("POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD")
    if any(not os.getenv(name) for name in required):
        raise ValueError("Set POSTGRES_DB, POSTGRES_USER and POSTGRES_PASSWORD.")
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=os.getenv("POSTGRES_PORT", "55432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=5,
    )


def check_database():
    """Read database identity and extension version without changing data."""
    with connect_database() as connection:
        database = connection.execute("SELECT current_database()").fetchone()[0]
        extension = connection.execute(
            "SELECT extversion FROM pg_extension WHERE extname = %s", ("vector",)
        ).fetchone()
        if extension is None:
            raise ValueError("Enable the vector extension in the target database.")
    return database, extension[0]


def initialize():
    """Apply additive, idempotent schema v1 to an empty or existing demo DB."""
    with connect_database() as connection:
        connection.execute(
            (Path(__file__).resolve().parents[1] / "infra/schema.sql").read_text()
        )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--init", action="store_true")
    args = parser.parse_args()
    try:
        if args.init:
            initialize()
        database, version = check_database()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except psycopg.Error:
        # Do not print raw driver errors, which may contain connection details.
        raise SystemExit(
            "Database check failed. Check Docker status, port and local credentials."
        ) from None
    print(f"Connected to database: {database}")
    print(f"pgvector version: {version}")
