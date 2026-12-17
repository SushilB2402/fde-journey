import secrets
from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from app.config import settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

_EXPECTED_API_KEY: str = settings.api_key.get_secret_value().strip()
if not _EXPECTED_API_KEY:
    raise RuntimeError("API_KEY must be set to a non-empty value in .env or environment.")


def _constant_time_equals(provided: str, expected: str) -> bool:
    try:
        provided_bytes = provided.encode("ascii")
        expected_bytes = expected.encode("ascii")
    except UnicodeEncodeError:
        return False
    return secrets.compare_digest(provided_bytes, expected_bytes)


def require_api_key(x_api_key: str | None = Security(api_key_header)) -> str:
    if not x_api_key or not _constant_time_equals(x_api_key, _EXPECTED_API_KEY):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )
    return x_api_key
