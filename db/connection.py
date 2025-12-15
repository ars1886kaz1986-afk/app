from sqlalchemy import create_engine

from db.db_config import get_database_url

engine = create_engine(get_database_url(), echo=True)
