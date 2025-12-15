import os

from config import settings


def get_database_url() -> str:
    return os.getenv(
        "DATABASE_URL",
        f"mysql+pymysql://{settings.MYSQL_USER}:{settings.MYSQL_PASSWORD}"
        f"@{settings.MYSQL_HOST}:{settings.MYSQL_PORT}/{settings.MYSQL_DB}"
        "?charset=utf8mb4",
    )
