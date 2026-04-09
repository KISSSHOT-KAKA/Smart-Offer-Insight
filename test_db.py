import os
from urllib.parse import quote_plus

from sqlalchemy import create_engine


def get_database_url():
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return database_url

    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "5432")
    db_name = os.getenv("DB_NAME", "offer_system")
    db_user = os.getenv("DB_USER", "postgres")
    db_password = os.getenv("DB_PASSWORD", "")

    auth = db_user
    if db_password:
        auth = f"{db_user}:{quote_plus(db_password)}"

    return f"postgresql+psycopg2://{auth}@{db_host}:{db_port}/{db_name}"


if __name__ == "__main__":
    engine = create_engine(get_database_url())
    with engine.connect():
        print("Database connection successful.")