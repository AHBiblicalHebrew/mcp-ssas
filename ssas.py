import asyncio
import html
import re
import os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from config import CFG, logger

# ----------------------------------------------------------------------
# Detect ADOMD.NET DLL and add to PATH if found
# ----------------------------------------------------------------------
DLL_NAME = "Microsoft.AnalysisServices.AdomdClient.dll"
CURRENT_DIR = Path(__file__).parent
DLL_PATH = CURRENT_DIR / DLL_NAME

POSSIBLE_PATHS = [
    r"C:\Program Files\Microsoft.NET\ADOMD.NET",
    r"C:\Program Files\Microsoft.NET\ADOMD.NET\150",
    r"C:\Program Files (x86)\Microsoft.NET\ADOMD.NET",
    r"C:\Program Files (x86)\Microsoft.NET\ADOMD.NET\150",
]

dll_folder: Optional[str] = None

# 1. Check current folder
if DLL_PATH.exists():
    dll_folder = str(CURRENT_DIR)
else:
    # 2. Check common install paths
    for path in POSSIBLE_PATHS:
        candidate = Path(path) / DLL_NAME
        if candidate.exists():
            dll_folder = str(Path(path))
            break

# 3. Fail if not found
if not dll_folder:
    logger.error("ADOMD.NET DLL not found in current folder or common paths.")
    raise SystemExit("ADOMD.NET DLL not found. Install ADOMD.NET or place DLL alongside script.")

# 4. Add folder to PATH so Pyadomd can load it
if dll_folder not in os.environ.get("PATH", ""):
    os.environ["PATH"] = f"{dll_folder};{os.environ.get('PATH', '')}"
    logger.info("Added ADOMD.NET folder to PATH: %s", dll_folder)

# ----------------------------------------------------------------------
# Import pyadomd
# ----------------------------------------------------------------------
from pyadomd import Pyadomd


# ----------------------------------------------------------------------
# Executor (configurable)
# ----------------------------------------------------------------------
EXECUTOR = ThreadPoolExecutor(max_workers=CFG.executor_workers)

# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _sanitize_effective_username(name: str) -> str:
    """Escape/clean EffectiveUserName to avoid breaking connection string."""
    if not name:
        return ""
    safe = html.escape(name)
    # Remove dangerous characters like ;, newline, or carriage return
    return re.sub(r"[;\n\r]", "", safe)

def _blocking_query(dax_query: str, windows_user: str, run_query: bool):
    """Run a blocking SSAS query with optional EffectiveUserName."""
    eff_user = _sanitize_effective_username(windows_user)
    conn_parts = [
        "Provider=MSOLAP",
        f"Data Source={CFG.ssas_datasource}",
        f"Initial Catalog={CFG.ssas_catalog}",
        "Integrated Security=SSPI",
    ]
    if run_query:
        conn_parts.append(f"EffectiveUserName={eff_user}")
    conn_str = ";".join(conn_parts)
    print(conn_str)

    try:
        with Pyadomd(conn_str) as conn:
            with conn.cursor().execute(dax_query) as cur:
                rows = cur.fetchall()
                columns = [c[0] for c in cur.description]
                return [dict(zip(columns, r)) for r in rows]
    except Exception as e:
        logger.exception("SSAS query failed: %s", e)
        return {"error": str(e)}

async def run_ssas_query(dax_query: str, windows_user: str, run_query: bool):
    """Run an SSAS query asynchronously using a thread pool."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(EXECUTOR, _blocking_query, dax_query, windows_user, run_query)
