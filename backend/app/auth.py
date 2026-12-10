from datetime import datetime, timedelta
from typing import Optional
from jose import jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from . import models, database, supabase_auth
from sqlalchemy import func

import os

JWT_SECRET = os.getenv("JWT_SECRET")
if not JWT_SECRET or JWT_SECRET == "supersecretkey":
    raise ValueError("CRITICAL SECURITY ERROR: JWT_SECRET environment variable is missing or set to insecure default 'supersecretkey'. Set a strong secret in backend/.env.")

SECRET_KEY = JWT_SECRET
ALGORITHM = "HS256"
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    if len(password.encode('utf-8')) > 72:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be 72 characters or less",
        )
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=60)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def _admit(db: Session, user: Optional[models.User]) -> models.User:
    """The one door every authenticated request comes through.

    A suspended account is refused here, an admin listed in ADMIN_EMAILS is
    promoted on their first sign-in, and the time is noted so the owner can see
    who paid and never opens the app. The write is throttled to once every five
    minutes so a busy session does not write on every request.
    """
    if getattr(user, "is_suspended", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="الحساب موقوف. كلم الدعم لو ده حصل بالغلط.",
        )

    user = promote_admin_if_listed(db, user)

    now = datetime.utcnow()
    last = getattr(user, "last_seen_at", None)
    if last is None or (now - last) > timedelta(minutes=5):
        user.last_seen_at = now
        db.commit()
        db.refresh(user)
    return user


def admin_emails() -> set:
    """Emails the owner listed as admins, lowercased. Empty means nobody."""
    raw = os.getenv("ADMIN_EMAILS", "") or ""
    return {part.strip().lower() for part in raw.split(",") if part.strip()}


def promote_admin_if_listed(db: Session, user: Optional[models.User]) -> Optional[models.User]:
    """An email on ADMIN_EMAILS becomes an admin the first time it signs in.

    Removing an email later does not demote anyone: the flag is set once and
    stays until someone changes it on purpose. An email with no account yet is
    simply ignored until that person signs up.
    """
    if user is None or getattr(user, "is_admin", False):
        return user
    if (user.email or "").strip().lower() in admin_emails():
        user.is_admin = True
        db.commit()
        db.refresh(user)
    return user


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(database.get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
    )

    # 1. Supabase Auth access token (the current frontend flow)
    if supabase_auth.is_configured():
        identity = None
        try:
            identity = supabase_auth.verify_token(token)
        except supabase_auth.SupabaseAuthError:
            identity = None

        if identity:
            user = resolve_supabase_user(db, identity)
            if user is None:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail={"code": "profile_required", "email": identity.get("email")},
                )
            return _admit(db, user)

    # 2. Legacy locally-issued JWT (kept until every client is on Supabase Auth)
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except Exception:
        raise credentials_exception
    
    user = db.query(models.User).filter(func.lower(models.User.email) == str(email).strip().lower()).first()
    if user is None:
        raise credentials_exception
    return _admit(db, user)


def get_supabase_identity(token: str = Depends(oauth2_scheme)) -> dict:
    """Resolves the Supabase identity behind the bearer token, without a local profile."""
    if not supabase_auth.is_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase Auth is not configured on this server.",
        )
    try:
        return supabase_auth.verify_token(token)
    except supabase_auth.SupabaseAuthError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )


def resolve_supabase_user(db: Session, identity: dict):
    """Finds the local profile for a Supabase identity, linking by email on first sight."""
    sub = identity.get("sub")
    email = (identity.get("email") or "").strip().lower()

    user = None
    if sub:
        user = db.query(models.User).filter(models.User.supabase_user_id == sub).first()
    if user is None and email:
        user = db.query(models.User).filter(func.lower(models.User.email) == email).first()
        if user is not None and not user.supabase_user_id and sub:
            user.supabase_user_id = sub
            db.commit()
            db.refresh(user)
    return user
