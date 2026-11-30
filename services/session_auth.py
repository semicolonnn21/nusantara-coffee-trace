from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
import os

from services.auth_registry import RegistryError, normalize_wallet


class SessionTokenError(ValueError):
    pass


def configured_session_secret() -> str:
    try:
        import streamlit as st

        secret = str(st.secrets.get("AUTH_SESSION_SECRET", ""))
    except Exception:
        secret = ""
    return secret or os.getenv("AUTH_SESSION_SECRET", "")


def _encoded(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _decoded(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _key(secret: str) -> bytes:
    if not isinstance(secret, str) or not secret:
        raise SessionTokenError("AUTH_SESSION_SECRET belum dikonfigurasi.")
    return secret.encode("utf-8")


def issue_session_token(wallet: str, secret: str, *, ttl_seconds: int = 3600) -> str:
    try:
        normalized_wallet = normalize_wallet(wallet)
    except RegistryError as error:
        raise SessionTokenError("Wallet sesi tidak valid.") from error
    if ttl_seconds <= 0:
        raise SessionTokenError("Masa berlaku token sesi tidak valid.")
    key = _key(secret)
    payload = json.dumps(
        {"wallet": normalized_wallet, "exp": int(time.time()) + ttl_seconds},
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    body = _encoded(payload)
    signature = hmac.new(key, body.encode("ascii"), hashlib.sha256).digest()
    return f"{body}.{_encoded(signature)}"


def verify_session_token(token: str, secret: str) -> str:
    key = _key(secret)
    try:
        body, encoded_signature = token.split(".", 1)
        expected = hmac.new(key, body.encode("ascii"), hashlib.sha256).digest()
        actual = _decoded(encoded_signature)
        if not hmac.compare_digest(actual, expected):
            raise SessionTokenError("Token sesi tidak valid.")
        payload = json.loads(_decoded(body).decode("utf-8"))
        wallet = normalize_wallet(payload["wallet"])
        expiry = int(payload["exp"])
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        raise SessionTokenError("Token sesi tidak valid.") from error
    if expiry <= int(time.time()):
        raise SessionTokenError("Token sesi sudah kedaluwarsa.")
    return wallet
