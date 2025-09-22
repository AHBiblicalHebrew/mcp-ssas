from sqlalchemy import create_engine, text
from sqlalchemy.engine.url import URL
from sqlalchemy.exc import SQLAlchemyError
from config import CFG, logger
from typing import Optional

SQL_URL = URL.create(
    drivername="mssql+pyodbc",
    username=CFG.sql_user,
    password=CFG.sql_pass,
    host=CFG.sql_host,
    port=CFG.sql_port,
    database=CFG.sql_db,
    query={"driver": CFG.sql_driver},
)

SQL_ENGINE = create_engine(SQL_URL, pool_pre_ping=True)

SQL_AUTH_QUERY = CFG.sql_auth_query

def get_windows_user(google_user: str) -> Optional[str]:
    query = text(SQL_AUTH_QUERY)
    try:
        with SQL_ENGINE.connect() as conn:
            return conn.execute(query, {"guser": google_user}).scalar_one_or_none()
    except SQLAlchemyError:
        logger.exception("Database error while looking up user mapping for %s", google_user)
        raise