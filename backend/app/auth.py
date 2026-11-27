import os
from datetime import datetime, timedelta, timezone
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from .db import database
from .models import User

hasher = PasswordHasher()
secret = os.environ["JWT_SECRET"]
if len(secret) < 32:
    raise RuntimeError("Generate a JWT_SECRET of at least 32 characters")
bearer = HTTPBearer(auto_error=False)


def matches(digest, password):
    try:
        return hasher.verify(digest, password)
    except VerifyMismatchError:
        return False


def token(user):
    return jwt.encode(
        {
            "sub": str(user.id),
            "ver": user.session_version,
            "exp": datetime.now(timezone.utc) + timedelta(hours=2),
            "iss": "curry-leaf",
        },
        secret,
        algorithm="HS256",
    )


def authenticated(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(database),
):
    try:
        claims = jwt.decode(
            credentials.credentials if credentials else "",
            secret,
            algorithms=["HS256"],
            issuer="curry-leaf",
            options={"require": ["sub", "exp", "ver"]},
        )
        user = db.get(User, int(claims["sub"]))
        if user and user.active and user.session_version == claims["ver"]:
            return user
    except (jwt.InvalidTokenError, ValueError):
        pass
    raise HTTPException(
        401, "Please sign in again.", headers={"WWW-Authenticate": "Bearer"}
    )


def admin(user: User = Depends(authenticated)):
    if user.role != "admin":
        raise HTTPException(403, "Administrator access required.")
    return user


def profile(user):
    return {k: getattr(user, k) for k in ("id", "name", "email", "role", "active")}


def lock_user(db, user):
    return db.query(User).filter_by(id=user.id).with_for_update().one()
