import hashlib
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import jwt
from cryptography.fernet import Fernet, InvalidToken
from fastapi import Header, HTTPException, status

from .config import settings

logger = logging.getLogger(__name__)


def normalize_plate(plate: str) -> str:
    cleaned = "".join(ch for ch in plate.upper() if ch.isalnum())
    return cleaned[:12]


def hash_plate(plate: str) -> str:
    normalized = normalize_plate(plate)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _get_fernet() -> Fernet:
    key = settings.aes_key
    if not key:
        key = Fernet.generate_key().decode("utf-8")
        logger.warning(
            "AES_KEY missing. Generated ephemeral key; data will be unreadable after restart."
        )
    if isinstance(key, str):
        key_bytes = key.encode("utf-8")
    else:
        key_bytes = key
    try:
        return Fernet(key_bytes)
    except ValueError as exc:
        raise RuntimeError("AES_KEY must be a 32-byte urlsafe base64 key") from exc


_FERNET = _get_fernet()


def encrypt_plate(plate: str) -> str:
    normalized = normalize_plate(plate)
    return _FERNET.encrypt(normalized.encode("utf-8")).decode("utf-8")


def decrypt_plate(token: str) -> str:
    try:
        return _FERNET.decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return ""


def create_access_token(subject: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def _verify_jwt(token: str) -> Dict[str, Any]:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
        ) from exc


def require_auth(
    authorization: Optional[str] = Header(None),
    x_api_key: Optional[str] = Header(None),
) -> Dict[str, Any]:
    if x_api_key and x_api_key == settings.api_key:
        return {"method": "api_key"}

    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1]
        return _verify_jwt(token)

    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
