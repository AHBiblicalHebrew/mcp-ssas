# tools.py
"""MCP tools for interacting with SSAS."""

import re
from fastmcp.server.context import Context
from starlette.responses import JSONResponse
from typing import Union, Optional


from auth import get_windows_user_from_token
from ssas import run_ssas_query


COMMENT_PATTERN = re.compile(r"(--(.*)$)|(/\*.*?\*/)", re.MULTILINE | re.DOTALL)
SEMICOLON_PATTERN = re.compile(r";")
MULTI_STATEMENT_PATTERN = re.compile(r"\b(EVALUATE)\b.*\b(EVALUATE)\b", re.IGNORECASE | re.DOTALL)


def validate_dax(dax: str) -> Optional[dict]:
    if COMMENT_PATTERN.search(dax):
        return {"error": "DAX queries must not contain comments."}
    if SEMICOLON_PATTERN.search(dax):
        return {"error": "DAX queries must not contain semicolons."}
    if MULTI_STATEMENT_PATTERN.search(dax):
        return {"error": "DAX queries must contain a single statement starting with EVALUATE or DEFINE."}
    start = dax.lstrip().upper()
    if not (start.startswith("EVALUATE") or start.startswith("DEFINE")):
        return {"error": "DAX query must start with either EVALUATE or DEFINE."}
    if len(dax) > 200_000:
        return {"error": "DAX query too long."}
    return None


def register_tools(MCP):
    """Attach all SSAS MCP tools to the MCP instance."""

    @MCP.tool()
    async def run_query(dax_query: str, ctx: Context):
        bad_query = validate_dax(dax_query)
        if bad_query:
            return bad_query
        try:
            windows_user = get_windows_user_from_token()
        except RuntimeError as e:
            return JSONResponse({"error": str(e)}, status_code=403)
        return await run_ssas_query(dax_query, windows_user, True)

    @MCP.tool()
    async def list_cubes(ctx: Context):
        windows_user = get_windows_user_from_token()
        return await run_ssas_query(
            "SELECT [CATALOG_NAME] FROM $SYSTEM.DBSCHEMA_CATALOGS",
            windows_user,
            False,
        )

    @MCP.tool()
    async def list_tables(ctx: Context):
        windows_user = get_windows_user_from_token()
        return await run_ssas_query(
            "SELECT [ID], [ModelID], [Name] FROM $SYSTEM.TMSCHEMA_TABLES",
            windows_user,
            False,
        )

    @MCP.tool()
    async def list_columns(table_id: str, ctx: Context):
        windows_user = get_windows_user_from_token()
        query = f"""
        SELECT *
        FROM $SYSTEM.TMSCHEMA_COLUMNS
        WHERE TableID = '{table_id}'
        """
        return await run_ssas_query(query, windows_user, False,)

    @MCP.tool()
    async def list_measures(ctx: Context):
        windows_user = get_windows_user_from_token()
        return await run_ssas_query(
            "SELECT * FROM $SYSTEM.TMSCHEMA_MEASURES",
            windows_user,
            False,
        )

    @MCP.tool()
    async def list_hierarchies(ctx: Context):
        windows_user = get_windows_user_from_token()
        return await run_ssas_query(
            "SELECT * FROM $SYSTEM.TMSCHEMA_HIERARCHIES",
            windows_user,
            False,
        )

    @MCP.tool()
    async def list_relationships(ctx: Context):
        windows_user = get_windows_user_from_token()
        return await run_ssas_query(
            "SELECT * FROM $SYSTEM.TMSCHEMA_RELATIONSHIPS",
            windows_user,
            False,
        )

