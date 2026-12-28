from datetime import datetime, timezone
import hashlib
import hmac

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi import UploadFile
from pathlib import Path
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuthSession, Employee
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    ProfileUpdate,
    RegisterRequest,
    SwitchUserRequest,
    UserRead,
)
from app.security import (
    ACCESS_SECONDS,
    clear_cookies,
    create_session,
    decode_token,
    get_current_user,
    hash_password,
    issue_cookies,
    revoke_session,
    verify_password,
    _token,
)


router = APIRouter(prefix="/auth", tags=["authentication"])
UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"


def _authenticate(db: Session, email: str, password: str) -> Employee:
    user = db.query(Employee).filter(Employee.email == str(email).lower()).first()
    if (
        not user
        or not user.is_active
        or not verify_password(password, user.password_hash)
    ):
        raise HTTPException(status_code=401, detail="Email or password is incorrect")
    return user


@router.post("/login", response_model=LoginResponse)
def login(data: LoginRequest, response: Response, db: Session = Depends(get_db)):
    user = _authenticate(db, str(data.email), data.password)
    access, refresh, _session_id, expires_at = create_session(db, user, data.remember_me)
    issue_cookies(response, access, refresh, expires_at, data.remember_me)
    return LoginResponse(user=user)


@router.post("/register", response_model=LoginResponse, status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, response: Response, db: Session = Depends(get_db)):
    email = str(data.email).strip().lower()
    existing = db.query(Employee).filter(Employee.email == email).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    user = Employee(
        name=data.name,
        email=email,
        password_hash=hash_password(data.password),
        role=data.role,
        is_active=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with this email already exists") from error
    db.refresh(user)

    access, refresh, _session_id, expires_at = create_session(db, user, False)
    issue_cookies(response, access, refresh, expires_at, False)
    return LoginResponse(user=user)


@router.post("/switch-user", response_model=LoginResponse)
def switch_user(
    data: SwitchUserRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    # Verify the new account before revoking the current session.
    user = _authenticate(db, str(data.email), data.password)
    for cookie_name in ("taskflow_access", "taskflow_refresh"):
        token = request.cookies.get(cookie_name)
        if token:
            try:
                claims = decode_token(token, allow_expired=True)
                revoke_session(db, claims.get("sid"))
            except HTTPException:
                pass
    access, refresh, _session_id, expires_at = create_session(db, user, data.remember_me)
    issue_cookies(response, access, refresh, expires_at, data.remember_me)
    return LoginResponse(user=user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get("taskflow_access") or request.cookies.get("taskflow_refresh")
    if token:
        try:
            claims = decode_token(token, allow_expired=True)
            revoke_session(db, claims.get("sid"))
        except HTTPException:
            pass
    clear_cookies(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post("/refresh", response_model=LoginResponse)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get("taskflow_refresh")
    if not token:
        raise HTTPException(status_code=401, detail="Refresh session is missing")
    claims = decode_token(token)
    if claims.get("typ") != "refresh":
        raise HTTPException(status_code=401, detail="Refresh token required")
    session = db.query(AuthSession).filter(AuthSession.id == claims["sid"]).first()
    digest = hashlib.sha256(token.encode()).hexdigest()
    if (
        not session
        or session.revoked_at is not None
        or not hmac.compare_digest(session.refresh_token_hash, digest)
    ):
        raise HTTPException(status_code=401, detail="Refresh session is invalid")
    expires_at = session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        revoke_session(db, session.id)
        raise HTTPException(status_code=401, detail="Refresh session has expired")
    user = db.query(Employee).filter(Employee.id == session.user_id, Employee.is_active.is_(True)).first()
    if not user:
        revoke_session(db, session.id)
        raise HTTPException(status_code=401, detail="Account is inactive")
    remaining = max(1, int((expires_at - datetime.now(timezone.utc)).total_seconds()))
    new_refresh = _token(user, session.id, "refresh", remaining)
    new_access = _token(user, session.id, "access", ACCESS_SECONDS)
    session.refresh_token_hash = hashlib.sha256(new_refresh.encode()).hexdigest()
    db.commit()
    persistent = remaining > 24 * 60 * 60
    issue_cookies(response, new_access, new_refresh, expires_at, persistent)
    return LoginResponse(user=user)


@router.get("/me", response_model=UserRead)
def who_am_i(user: Employee = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserRead)
def update_my_profile(
    data: ProfileUpdate,
    db: Session = Depends(get_db),
    user: Employee = Depends(get_current_user),
):
    user.name = data.name
    user.department = data.department
    user.designation = data.designation
    db.commit()
    db.refresh(user)
    return user
@router.post("/profile-picture", response_model=UserRead)
async def upload_profile_picture(
    file: UploadFile,
    db: Session = Depends(get_db),
    user: Employee = Depends(get_current_user),
):
    allowed = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}
    extension = allowed.get(file.content_type or "")
    if not extension:
        raise HTTPException(status_code=422, detail="Upload a PNG, JPEG, or WebP image")
    contents = await file.read(2 * 1024 * 1024 + 1)
    if len(contents) > 2 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Profile image must be 2 MB or smaller")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"profile-{user.id}{extension}"
    (UPLOAD_DIR / filename).write_bytes(contents)
    user.profile_picture = f"/uploads/{filename}"
    db.commit()
    db.refresh(user)
    return user


