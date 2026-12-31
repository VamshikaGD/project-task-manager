import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuthSession, Employee


JWT_SECRET = os.getenv("JWT_SECRET_KEY") or secrets.token_urlsafe(48)
ACCESS_SECONDS = 15 * 60
PASSWORD_ITERATIONS = 600_000


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_ITERATIONS)
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${_b64(salt)}${_b64(digest)}"


def verify_password(password: str, encoded: str | None) -> bool:
    if not encoded:
        return False
    try:
        algorithm, rounds, salt, expected = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), _unb64(salt), int(rounds)
        )
        return hmac.compare_digest(_b64(digest), expected)
    except (ValueError, TypeError):
        return False


def _sign(payload: dict) -> str:
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    message = f"{header}.{body}"
    signature = hmac.new(JWT_SECRET.encode(), message.encode(), hashlib.sha256).digest()
    return f"{message}.{_b64(signature)}"


def decode_token(token: str, *, allow_expired: bool = False) -> dict:
    try:
        header, body, signature = token.split(".")
        message = f"{header}.{body}"
        expected = _b64(hmac.new(JWT_SECRET.encode(), message.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            raise ValueError("Invalid signature")
        claims = json.loads(_unb64(body))
        if claims.get("iss") != "taskflow" or not claims.get("sid"):
            raise ValueError("Invalid token claims")
        if not allow_expired and int(claims.get("exp", 0)) <= int(time.time()):
            raise ValueError("Token expired")
        return claims
    except (ValueError, TypeError, json.JSONDecodeError, UnicodeDecodeError) as error:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session") from error


def _token(user: Employee, session_id: str, token_type: str, expires: int) -> str:
    now = int(time.time())
    return _sign({
        "iss": "taskflow",
        "sub": str(user.id),
        "role": user.role,
        "sid": session_id,
        "typ": token_type,
        "iat": now,
        "exp": now + expires,
    })


def create_session(db: Session, user: Employee, remember_me: bool) -> tuple[str, str, str, datetime]:
    session_id = str(uuid4())
    refresh_seconds = 30 * 24 * 60 * 60 if remember_me else 8 * 60 * 60
    refresh_token = _token(user, session_id, "refresh", refresh_seconds)
    expires_at = datetime.fromtimestamp(int(time.time()) + refresh_seconds, timezone.utc)
    session = AuthSession(
        id=session_id,
        user_id=user.id,
        refresh_token_hash=hashlib.sha256(refresh_token.encode()).hexdigest(),
        expires_at=expires_at,
    )
    db.add(session)
    db.commit()
    return _token(user, session_id, "access", ACCESS_SECONDS), refresh_token, session_id, expires_at


def issue_cookies(response, access_token: str, refresh_token: str, expires_at: datetime, remember_me: bool) -> None:
    secure = os.getenv("COOKIE_SECURE", "false").lower() == "true"
    cookie_options = {"httponly": True, "secure": secure, "samesite": "lax", "path": "/"}
    response.set_cookie("taskflow_access", access_token, max_age=ACCESS_SECONDS, **cookie_options)
    max_age = max(0, int((expires_at - datetime.now(timezone.utc)).total_seconds())) if remember_me else None
    response.set_cookie("taskflow_refresh", refresh_token, max_age=max_age, **cookie_options)


def clear_cookies(response) -> None:
    response.delete_cookie("taskflow_access", path="/", httponly=True, samesite="lax")
    response.delete_cookie("taskflow_refresh", path="/", httponly=True, samesite="lax")


def revoke_session(db: Session, session_id: str | None) -> None:
    if not session_id:
        return
    session = db.query(AuthSession).filter(AuthSession.id == session_id).first()
    if session and session.revoked_at is None:
        session.revoked_at = datetime.now(timezone.utc)
        db.commit()


def revoke_other_sessions(db: Session, user_id: int, current_session_id: str) -> None:
    db.query(AuthSession).filter(
        AuthSession.user_id == user_id,
        AuthSession.id != current_session_id,
        AuthSession.revoked_at.is_(None),
    ).update({"revoked_at": datetime.now(timezone.utc)})


def get_current_user(request: Request, db: Session = Depends(get_db)) -> Employee:
    token = request.cookies.get("taskflow_access")
    if not token:
        authorization = request.headers.get("authorization", "")
        if authorization.lower().startswith("bearer "):
            token = authorization[7:].strip()
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required")
    claims = decode_token(token)
    if claims.get("typ") != "access":
        raise HTTPException(status_code=401, detail="Access token required")
    session = db.query(AuthSession).filter(AuthSession.id == claims["sid"]).first()
    if not session or session.revoked_at is not None or session.user_id != int(claims["sub"]):
        raise HTTPException(status_code=401, detail="Session has ended")
    user = db.query(Employee).filter(Employee.id == session.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Account is inactive")
    request.state.session_id = session.id
    return user


def require_admin(user: Employee = Depends(get_current_user)) -> Employee:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required")
    return user


def require_employee(user: Employee = Depends(get_current_user)) -> Employee:
    if user.role != "employee":
        raise HTTPException(status_code=403, detail="Employee access required")
    return user
