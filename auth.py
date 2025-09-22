from fastmcp.server.dependencies import get_access_token
from db import get_windows_user

def get_windows_user_from_token() -> str:
    access_token = get_access_token()
    email = access_token.claims.get("email")
    if not email:
        raise RuntimeError("Token missing 'email' claim")
    mapped = get_windows_user(email)
    if not mapped:
        raise RuntimeError("No windows mapping found for this Google account")
    return mapped