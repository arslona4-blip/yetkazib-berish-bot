"""Firebase Cloud Messaging (FCM) — Baraka Admin APK uchun push.

Ilova yopiq, fonda yoki ekran qulflangan bo'lsa ham xabar keladi.
Railway Variables: FIREBASE_SERVICE_ACCOUNT = service-account JSON (to'liq matn).
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sqlite3
import time
from typing import Any

import aiohttp

from bot.config import DATABASE_PATH

logger = logging.getLogger(__name__)

CHANNEL_ID = "orders"
_SCOPE = "https://www.googleapis.com/auth/firebase.messaging"
_creds: Any = None
_project_id: str = ""


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(DATABASE_PATH, timeout=10)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS fcm_tokens ("
        " token TEXT PRIMARY KEY,"
        " admin_id INTEGER,"
        " updated_at INTEGER)"
    )
    return conn


def save_token(admin_id: int, token: str) -> None:
    with _db() as conn:
        conn.execute(
            "INSERT INTO fcm_tokens(token, admin_id, updated_at) VALUES(?,?,?) "
            "ON CONFLICT(token) DO UPDATE SET admin_id=excluded.admin_id, "
            "updated_at=excluded.updated_at",
            (token, int(admin_id), int(time.time())),
        )


def delete_token(token: str) -> None:
    with _db() as conn:
        conn.execute("DELETE FROM fcm_tokens WHERE token=?", (token,))


def list_tokens() -> list[str]:
    with _db() as conn:
        return [r[0] for r in conn.execute("SELECT token FROM fcm_tokens")]


def is_configured() -> bool:
    return bool(os.getenv("FIREBASE_SERVICE_ACCOUNT", "").strip())


def _access_token() -> str:
    """Sinxron (executor ichida chaqiriladi)."""
    global _creds, _project_id
    from google.auth.transport.requests import Request
    from google.oauth2 import service_account

    if _creds is None:
        info = json.loads(os.environ["FIREBASE_SERVICE_ACCOUNT"])
        _project_id = info["project_id"]
        _creds = service_account.Credentials.from_service_account_info(
            info, scopes=[_SCOPE]
        )
    if not _creds.valid:
        _creds.refresh(Request())
    return _creds.token


async def send_admin_fcm(
    title: str, body: str, *, order_id: int | None = None, url: str = "/admin/"
) -> int:
    """Barcha saqlangan tokenlarga yuboradi. Qaytadi: muvaffaqiyatli soni."""
    if not is_configured():
        return 0
    tokens = list_tokens()
    if not tokens:
        return 0
    loop = asyncio.get_running_loop()
    access = await loop.run_in_executor(None, _access_token)
    endpoint = f"https://fcm.googleapis.com/v1/projects/{_project_id}/messages:send"
    headers = {"Authorization": f"Bearer {access}"}
    ok = 0
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as s:
        for token in tokens:
            msg = {
                "message": {
                    "token": token,
                    "notification": {"title": title, "body": body},
                    "data": {
                        "url": url,
                        "order_id": str(order_id or ""),
                    },
                    "android": {
                        "priority": "HIGH",
                        "ttl": "3600s",
                        "notification": {
                            "channel_id": CHANNEL_ID,
                            "sound": "order",
                            "notification_priority": "PRIORITY_MAX",
                            "visibility": "PUBLIC",
                            "default_vibrate_timings": True,
                        },
                    },
                }
            }
            try:
                async with s.post(endpoint, json=msg, headers=headers) as r:
                    if r.status == 200:
                        ok += 1
                        continue
                    text = await r.text()
                    if r.status == 404 or "UNREGISTERED" in text:
                        delete_token(token)
                        logger.info("FCM token o'chirildi (eskirgan)")
                    else:
                        logger.warning("FCM xato %s: %s", r.status, text[:300])
            except Exception as exc:
                logger.warning("FCM yuborish xato: %s", exc)
    logger.info("FCM: %s/%s", ok, len(tokens))
    return ok
