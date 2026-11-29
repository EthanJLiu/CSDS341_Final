import hashlib
import hmac
import secrets
from fastapi import HTTPException, Request
from sqlalchemy.orm import Session
from .models import User

ITERATIONS = 210_000


def hash_password(password: str):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str):
    try:
        algorithm, count, salt, expected = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(count))
        return hmac.compare_digest(actual, bytes.fromhex(expected))
    except (ValueError, TypeError):
        return False


def get_optional_user(request: Request, db: Session):
    user_id = request.session.get("uid")
    return db.get(User, user_id) if isinstance(user_id, int) else None


def require_user(request: Request, db: Session):
    user = get_optional_user(request, db)
    if user is None:
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    return user


def require_csrf(request: Request):
    token = request.session.get("csrf")
    supplied = request.headers.get("x-csrf-token")
    if not token or not supplied or not hmac.compare_digest(token, supplied):
        raise HTTPException(status_code=403, detail="Invalid CSRF token. Refresh the page and try again.")


def public_user(user):
    if not user:
        return None
    return {"id": user.id, "username": user.username, "display_name": user.display_name}
