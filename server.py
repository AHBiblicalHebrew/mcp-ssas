from fastmcp import FastMCP
from fastmcp.server.auth.providers.google import GoogleProvider
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from config import CFG, logger
from tools import register_tools

# Google OAuth provider
GOOGLE_AUTH = GoogleProvider(
    client_id=CFG.google_client_id,
    client_secret=CFG.google_client_secret,
    base_url=CFG.base_url,
    redirect_path=CFG.google_redirect_path,
    required_scopes=CFG.required_scopes,
    allowed_client_redirect_uris=CFG.allowed_client_redirect_uris,
)

# MCP instance
MCP = FastMCP(
    name="SSAS MCP Server with Google OAuth",
    instructions="Protected SSAS MCP server using Google OAuth",
    auth=GOOGLE_AUTH,
)

# Register all tools
register_tools(MCP)

# Routes
@MCP.custom_route("/.well-known/oauth-protected-resource", methods=["GET", "OPTIONS"])
def oauth_metadata(request: Request) -> JSONResponse:
    base_url = str(request.base_url).rstrip("/")
    return JSONResponse({
        "resource": base_url,
        "authorization_servers": [CFG.base_url],
        "scopes_supported": CFG.required_scopes,
        "bearer_methods_supported": ["header"],
    })

@MCP.custom_route("/healthz", methods=["GET"])
def healthz(request: Request) -> JSONResponse:
    return JSONResponse({
        "status": "ok",
        "base_url": CFG.base_url,
        "mcp_path": CFG.mcp_path,
        "resource": f"{CFG.base_url}{CFG.mcp_path}",
        "scopes": CFG.required_scopes,
    })

# Run server
if __name__ == "__main__":
    if not CFG.google_client_id or not CFG.google_client_secret:
        logger.error("GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET not set")
        raise SystemExit("GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET not set")

    MCP.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=8001,
        path=CFG.mcp_path,
        middleware=[
            Middleware(
                CORSMiddleware,
                allow_origins=["*"],
                allow_credentials=True,
                allow_methods=["*"],
                allow_headers=["*"],
            ),
        ],
    )
