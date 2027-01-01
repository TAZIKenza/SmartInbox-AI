"""Gmail connector: read-only OAuth 2.0 connection."""

import base64
import hashlib
import json
import secrets
from urllib.parse import urlencode

import httpx
from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db import get_db
from app.models import ConnectedAccount, ExternalMessage, SyncRun, User
from app.security import current_user

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
PROFILE_URL = "https://gmail.googleapis.com/gmail/v1/users/me/profile"
SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
NONCE_COOKIE = "gmail_oauth"

router = APIRouter(prefix="/api/connectors", tags=["connectors"])


def _user(request: Request, db: Session = Depends(get_db)):
    return current_user(request, db)


def _fernet() -> Fernet:
    if not (settings.google_client_id and settings.token_encryption_key):
        raise HTTPException(503, "Gmail n'est pas configure")
    return Fernet(settings.token_encryption_key.encode())


def _exchange_code(code: str, verifier: str) -> dict:
    response = httpx.post(TOKEN_URL, timeout=30, data={
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "redirect_uri": settings.google_redirect_uri,
        "grant_type": "authorization_code",
        "code": code,
        "code_verifier": verifier,
    })
    response.raise_for_status()
    return response.json()


def _account_email(access_token: str) -> str:
    response = httpx.get(PROFILE_URL, timeout=30,
                         headers={"Authorization": f"Bearer {access_token}"})
    response.raise_for_status()
    return response.json()["emailAddress"]


@router.get("/gmail/start")
def start(user=Depends(_user)):
    fernet = _fernet()
    verifier = secrets.token_urlsafe(48)
    nonce = secrets.token_urlsafe(24)
    # The state is encrypted: it cannot be read or changed by the browser.
    state = fernet.encrypt(json.dumps(
        {"user": user.id, "nonce": nonce, "verifier": verifier}).encode()).decode()
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": settings.google_redirect_uri,
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    response = RedirectResponse(f"{AUTH_URL}?{urlencode(params)}", status_code=302)
    # Lax: the cookie must come back when Google redirects to us.
    response.set_cookie(NONCE_COOKIE, nonce, httponly=True, samesite="lax",
                        secure=settings.cookie_secure, max_age=600,
                        path="/api/connectors")
    return response


def _back(result: str):
    response = RedirectResponse(f"/accounts?gmail={result}", status_code=302)
    response.delete_cookie(NONCE_COOKIE, path="/api/connectors")
    return response


@router.get("/gmail/callback")
def callback(request: Request, state: str = "", code: str = "", error: str = "",
             db: Session = Depends(get_db)):
    fernet = _fernet()
    try:
        data = json.loads(fernet.decrypt(state.encode(), ttl=600))
    except (InvalidToken, ValueError):
        return _back("invalid_state")
    # Only the browser that started the connection may finish it.
    cookie = request.cookies.get(NONCE_COOKIE, "")
    if not secrets.compare_digest(cookie.encode(), data["nonce"].encode()):
        return _back("invalid_state")
    if error or not code or not db.get(User, data["user"]):
        return _back("refused")
    try:
        token = _exchange_code(code, data["verifier"])
        if SCOPE not in token.get("scope", "") or not token.get("refresh_token"):
            return _back("missing_permission")
        email = _account_email(token["access_token"])
    except (httpx.HTTPError, KeyError):
        return _back("google_error")

    account = db.scalar(select(ConnectedAccount).where(
        ConnectedAccount.user_id == data["user"],
        ConnectedAccount.provider == "gmail",
        ConnectedAccount.account_email == email))
    if not account:
        account = ConnectedAccount(user_id=data["user"], provider="gmail",
                                   account_email=email, encrypted_token="")
        db.add(account)
    account.encrypted_token = fernet.encrypt(token["refresh_token"].encode()).decode()
    account.status = "connected"
    db.commit()
    return _back("connected")


@router.get("")
def list_accounts(db: Session = Depends(get_db), user=Depends(_user)):
    accounts = db.scalars(select(ConnectedAccount).where(
        ConnectedAccount.user_id == user.id)).all()
    # Never return the token, even encrypted.
    return [{"id": a.id, "provider": a.provider, "email": a.account_email,
             "status": a.status, "last_synced_at": a.last_synced_at}
            for a in accounts]


@router.delete("/{account_id}")
def disconnect(account_id: str, db: Session = Depends(get_db), user=Depends(_user)):
    account = db.get(ConnectedAccount, account_id)
    if not account or account.user_id != user.id:
        raise HTTPException(404, "Compte introuvable")
    revoked = False
    try:
        token = _fernet().decrypt(account.encrypted_token.encode()).decode()
        revoked = httpx.post(REVOKE_URL, data={"token": token}, timeout=30).is_success
    except (InvalidToken, httpx.HTTPError):
        pass
    db.execute(delete(ExternalMessage).where(ExternalMessage.account_id == account.id))
    db.execute(delete(SyncRun).where(SyncRun.account_id == account.id))
    db.delete(account)
    db.commit()
    return {"disconnected": True, "revoked": revoked}
