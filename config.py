import os
import re
import logging
from logging.handlers import RotatingFileHandler
from dataclasses import dataclass
from typing import List, Optional
from dotenv import load_dotenv

load_dotenv()


LOG_LEVEL = os.environ.get("LOG_LEVEL", "DEBUG").upper()
LOG_FILE = os.environ.get("LOG_FILE", "mcp_ssas.log")
LOG_MAX_BYTES = int(os.environ.get("LOG_MAX_BYTES", 5_000_000))  # 5 MB default
LOG_BACKUP_COUNT = int(os.environ.get("LOG_BACKUP_COUNT", 3))

# Create logger
logger = logging.getLogger("mcp-ssas-google")
logger.setLevel(LOG_LEVEL)
logger.propagate = False  # prevent double logging if root logger is configured

# Console handler
console_handler = logging.StreamHandler()
console_formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
console_handler.setFormatter(console_formatter)
logger.addHandler(console_handler)

# File handler with rotation
file_handler = RotatingFileHandler(
    LOG_FILE,
    maxBytes=LOG_MAX_BYTES,
    backupCount=LOG_BACKUP_COUNT,
    encoding="utf-8"
)
file_formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
file_handler.setFormatter(file_formatter)
logger.addHandler(file_handler)

logger.info(f"Logger initialized. Level={LOG_LEVEL}, File={LOG_FILE}")

@dataclass
class Config:
    sql_user: str
    sql_pass: str
    sql_host: str
    sql_port: int
    sql_db: str
    sql_driver: str
    sql_auth_query: str
    ssas_catalog: str
    ssas_datasource: str
    base_url: str
    mcp_path: str
    google_client_id: str
    google_client_secret: str
    google_redirect_path: str
    required_scopes: List[str]
    allowed_client_redirect_uris: List[str]
    executor_workers: int
    max_rows: Optional[int]
    allowed_origins: List[str]


def _get_list_from_env(key: str, default: str = "") -> List[str]:
    val = os.environ.get(key, default)
    parts = re.split(r"[;,]", val) if val else []
    return [p for p in (s.strip() for s in parts) if p]


def load_config() -> Config:
    return Config(
        sql_user=os.environ["SQL_USER"],
        sql_pass=os.environ["SQL_PASS"],
        sql_host=os.environ.get("SQL_HOST", "localhost"),
        sql_port=int(os.environ.get("SQL_PORT", "1433")),
        sql_db=os.environ.get("SQL_DB", "AdventureWorksDW"),
        sql_driver=os.environ.get("SQL_DRIVER", "ODBC Driver 17 for SQL Server"),
        sql_auth_query=os.environ.get("SQL_AUTH_QUERY"),
        ssas_catalog=os.environ.get("SSAS_CATALOG", "AdventureWorksTabular"),
        ssas_datasource=os.environ.get("SSAS_DATASOURCE", "localhost"),
        base_url=os.environ.get("BASE_URL", "http://localhost:8000"),
        mcp_path=os.environ.get("MCP_PATH", "/mcp"),
        google_client_id=os.environ.get("GOOGLE_CLIENT_ID", ""),
        google_client_secret=os.environ.get("GOOGLE_CLIENT_SECRET", ""),
        google_redirect_path=os.environ.get("GOOGLE_REDIRECT_PATH", "/auth/callback"),
        required_scopes=_get_list_from_env(
            "REQUIRED_SCOPES",
            "openid;https://www.googleapis.com/auth/userinfo.email;https://www.googleapis.com/auth/userinfo.profile",
        ),
        allowed_client_redirect_uris=_get_list_from_env(
            "ALLOWED_CLIENT_REDIRECT_URIS", "http://localhost:*;http://127.0.0.1:*"
        ),
        executor_workers=int(os.environ.get("EXECUTOR_WORKERS", "5")),
        max_rows=(int(os.environ["MAX_ROWS"]) if os.environ.get("MAX_ROWS") else None),
        allowed_origins=_get_list_from_env("ALLOWED_ORIGINS", "*"),
    )

CFG = load_config()

