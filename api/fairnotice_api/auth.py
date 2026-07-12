"""API key authentication dependency."""

from fastapi import Header, HTTPException, status

from .config import API_KEYS


async def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    """Validate the X-API-Key header."""
    if x_api_key is None or x_api_key not in API_KEYS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )
    return x_api_key
