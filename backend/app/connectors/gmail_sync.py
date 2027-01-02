"""Fetch the latest Gmail inbox emails (read-only) and analyse them."""

import base64
import hashlib
import re
from datetime import datetime, timezone
from email.utils import parseaddr
from html.parser import HTMLParser

import httpx
from cryptography.fernet import InvalidToken
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.connectors.gmail import TOKEN_URL, _fernet, _user
from app.core.config import settings
from app.db import SessionLocal, get_db
from app.models import ConnectedAccount, ExternalMessage, Message, SyncRun
from app.services.analysis import run_core, run_enrichment

API = "https://gmail.googleapis.com/gmail/v1/users/me/messages"
QUERY = "in:inbox -category:promotions -category:social"
LIMIT = 10
MAX_CHARS = 3000

router = APIRouter(prefix="/api/connectors", tags=["connectors"])


class _TextOnly(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script"):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ("style", "script") and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden and data.strip():
            self.parts.append(data.strip())


def _find(part: dict, mime: str) -> str:
    """Return the first text body of this type (attachments are ignored)."""
    data = part.get("body", {}).get("data")
    if part.get("mimeType") == mime and data and not part.get("filename"):
        raw = base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))
        return raw.decode("utf-8", errors="replace")
    for child in part.get("parts", []):
        text = _find(child, mime)
        if text:
            return text
    return ""


def clean_text(text: str) -> str:
    """Remove links, which hide the real message."""
    text = re.sub(r"<\s*https?://[^>]*>|https?://\S+", "", text.replace("\r", ""))
    text = re.sub(r"[ \t]+\n", "\n", text)
    # Footer and menu lines of notification emails are not the message.
    footer = re.search(r"\n\s*(Google LLC|Ce message vous a \u00e9t\u00e9 envoy\u00e9)", text)
    if footer and text[:footer.start()].strip():
        text = text[:footer.start()]
    text = re.sub(r"(?im)^\s*(Param\u00e8tres de notification|Afficher le devoir|\.)\s*$", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def parse_email(item: dict) -> dict:
    payload = item.get("payload", {})
    headers = {h["name"].lower(): h["value"] for h in payload.get("headers", [])}
    text = _find(payload, "text/plain")
    if not text.strip():
        parser = _TextOnly()
        parser.feed(_find(payload, "text/html"))
        text = " ".join(parser.parts)
    name, address = parseaddr(headers.get("from", ""))
    subject = headers.get("subject", "")
    content = clean_text(text) or item.get("snippet", "").strip() or subject or "(vide)"
    return {
        "sender": (name or address or "Inconnu")[:255],
        "subject": subject[:255] or None,
        "content": content[:MAX_CHARS],
        "thread_id": item.get("threadId"),
        "received_at": datetime.fromtimestamp(
            int(item["internalDate"]) / 1000, tz=timezone.utc),
    }


def _access_token(refresh_token: str) -> str | None:
    response = httpx.post(TOKEN_URL, timeout=30, data={
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    })
    if response.status_code == 400:
        return None
    response.raise_for_status()
    return response.json()["access_token"]


def _get(url: str, token: str, params: dict) -> dict:
    response = httpx.get(url, params=params, timeout=30,
                         headers={"Authorization": f"Bearer {token}"})
    response.raise_for_status()
    return response.json()


async def _enrich(analysis_id: str, message_id: str):
    with SessionLocal() as db:
        message = db.get(Message, message_id)
        if message:
            await run_enrichment(analysis_id, message, db)


@router.post("/{account_id}/sync")
def sync(account_id: str, background: BackgroundTasks,
         db: Session = Depends(get_db), user=Depends(_user)):
    account = db.get(ConnectedAccount, account_id)
    if not account or account.user_id != user.id:
        raise HTTPException(404, "Compte introuvable")
    run = SyncRun(account_id=account.id)
    db.add(run)
    db.commit()

    def fail(code: str, status: int, detail: str):
        run.status, run.error_code = "failed", code
        db.commit()
        raise HTTPException(status, detail)

    imported = 0
    try:
        refresh = _fernet().decrypt(account.encrypted_token.encode()).decode()
        token = _access_token(refresh)
        if not token:
            account.status = "expired"
            fail("expired", 409, "Autorisation expiree : reconnectez Gmail")
        listed = _get(API, token, {"maxResults": LIMIT, "q": QUERY})
        for entry in listed.get("messages", []):
            if db.scalar(select(ExternalMessage).where(
                    ExternalMessage.account_id == account.id,
                    ExternalMessage.external_id == entry["id"])):
                continue
            data = parse_email(_get(f"{API}/{entry['id']}", token, {"format": "full"}))
            digest = hashlib.sha256(f"gmail|{entry['id']}".encode()).hexdigest()
            message = Message(user_id=user.id, platform="gmail",
                              content_hash=digest, **data)
            db.add(message)
            db.flush()
            db.add(ExternalMessage(account_id=account.id,
                                   external_id=entry["id"], message_id=message.id))
            analysis = run_core(message, db)
            background.add_task(_enrich, analysis.id, message.id)
            imported += 1
    except InvalidToken:
        fail("bad_key", 409, "Jeton illisible : reconnectez Gmail")
    except httpx.HTTPError:
        fail("google_error", 502, "Google ne repond pas correctement")

    account.status = "connected"
    account.last_synced_at = datetime.now(timezone.utc)
    run.status, run.imported = "success", imported
    db.commit()
    return {"imported": imported}
