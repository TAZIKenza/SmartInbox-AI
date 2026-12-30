from datetime import datetime, timedelta, timezone
import jwt
from argon2 import PasswordHasher
from fastapi import HTTPException, Request
from app.core.config import settings
from app.models import User

_hasher = PasswordHasher()

def hash_password(password: str) -> str:
    return _hasher.hash(password)

def verify_password(password: str, encoded: str) -> bool:
    try: return _hasher.verify(encoded, password)
    except Exception: return False

def make_token(user_id: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": user_id, "iat": now, "exp": now + timedelta(minutes=settings.jwt_expire_minutes)}, settings.jwt_secret, algorithm="HS256")

def current_user(request: Request, db):
    token = request.cookies.get("access_token")
    if not token: raise HTTPException(401, "Authentification requise")
    try: user_id = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])["sub"]
    except jwt.PyJWTError: raise HTTPException(401, "Session invalide ou expirée")
    user = db.get(User, user_id)
    if not user: raise HTTPException(401, "Utilisateur introuvable")
    return user
