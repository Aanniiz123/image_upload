import hashlib
import hmac
import os
import secrets
import smtplib
import ssl
import threading
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any

import firebase_admin
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth, credentials
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.database import get_db
from app.models.auth import AuthUser
from app.models.email_otp_challenge import EmailOtpChallenge


_firebase_app_lock = threading.Lock()
_bearer = HTTPBearer(auto_error=False)
OTP_EXPIRY = timedelta(minutes=10)
OTP_RESEND_COOLDOWN = timedelta(seconds=60)
OTP_MAX_ATTEMPTS = 5


def _get_firebase_app() -> firebase_admin.App:
    try:
        return firebase_admin.get_app()
    except ValueError:
        pass

    service_account_path = os.getenv("FIREBASE_SERVICE_ACCOUNT_PATH")
    if not service_account_path:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Firebase Admin is not configured on the server.",
        )

    path = Path(service_account_path)
    if not path.is_absolute():
        path = Path(__file__).resolve().parents[2] / path
    if not path.is_file():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The configured Firebase service-account file was not found.",
        )

    with _firebase_app_lock:
        try:
            return firebase_admin.get_app()
        except ValueError:
            try:
                return firebase_admin.initialize_app(credentials.Certificate(str(path)))
            except (OSError, ValueError) as exc:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="The configured Firebase service-account file is invalid.",
                ) from exc


def _verify_id_token(id_token: str) -> dict[str, Any]:
    app = _get_firebase_app()
    try:
        return auth.verify_id_token(id_token, app=app, check_revoked=True)
    except (
        auth.InvalidIdTokenError,
        auth.ExpiredIdTokenError,
        auth.RevokedIdTokenError,
        auth.UserDisabledError,
        ValueError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The Firebase sign-in token is invalid or expired.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except firebase_admin.exceptions.FirebaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Firebase token verification is temporarily unavailable.",
        ) from exc


def _get_identity(claims: dict[str, Any]) -> tuple[str, str]:
    uid = claims.get("uid")
    firebase_claims = claims.get("firebase")
    provider = (
        firebase_claims.get("sign_in_provider")
        if isinstance(firebase_claims, dict)
        else None
    )
    if not isinstance(uid, str) or not uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The Firebase sign-in token has no user ID.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if provider not in {"google.com", "password"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sign in with Google or email and password to continue.",
        )
    return uid, provider


def _get_otp_secret() -> bytes:
    secret = os.getenv("OTP_HASH_SECRET", "").strip()
    secret_bytes = secret.encode("utf-8")
    if len(secret_bytes) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OTP_HASH_SECRET must contain at least 32 bytes.",
        )
    return secret_bytes


def _hash_otp(uid: str, code: str, secret: bytes) -> str:
    return hmac.new(secret, f"{uid}:{code}".encode("utf-8"), hashlib.sha256).hexdigest()


def _smtp_settings() -> tuple[str, int, str, str, str, bool]:
    host = os.getenv("SMTP_HOST", "").strip()
    from_email = os.getenv("SMTP_FROM_EMAIL", "").strip()
    username = os.getenv("SMTP_USERNAME", "").strip()
    password = os.getenv("SMTP_PASSWORD", "")
    try:
        port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The configured SMTP port is invalid.",
        ) from exc

    if not host or not from_email or (username and not password) or (password and not username):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SMTP host, sender address, and matching credentials must be configured.",
        )
    use_tls = os.getenv("SMTP_USE_TLS", "true").strip().lower() in {
        "1",
        "true",
        "yes",
    }
    return host, port, username, password, from_email, use_tls


def _send_otp_email(
    settings: tuple[str, int, str, str, str, bool],
    recipient: str,
    code: str,
) -> None:
    host, port, username, password, from_email, use_tls = settings
    message = EmailMessage()
    message["Subject"] = "Your Frame verification code"
    message["From"] = from_email
    message["To"] = recipient
    message.set_content(
        f"Your Frame verification code is {code}.\n\n"
        "This code expires in 10 minutes. If you did not request it, you can ignore this email."
    )

    if port == 465:
        with smtplib.SMTP_SSL(
            host, port, timeout=15, context=ssl.create_default_context()
        ) as server:
            if username:
                server.login(username, password)
            server.send_message(message)
        return

    with smtplib.SMTP(host, port, timeout=15) as server:
        if use_tls:
            server.starttls(context=ssl.create_default_context())
        if username:
            server.login(username, password)
        server.send_message(message)


async def _upsert_user(
    db: AsyncSession, claims: dict[str, Any], email_verified: bool
) -> AuthUser:
    uid, provider = _get_identity(claims)
    now = datetime.now(timezone.utc)
    values = {
        "uid": uid,
        "email": claims.get("email"),
        "display_name": claims.get("name"),
        "photo_url": claims.get("picture"),
        "provider": provider,
        "email_verified": email_verified,
        "last_login_at": now,
        "updated_at": now,
    }
    statement = insert(AuthUser).values(**values)
    statement = statement.on_conflict_do_update(
        index_elements=[AuthUser.uid],
        set_={key: value for key, value in values.items() if key != "uid"},
    )
    await db.execute(statement)
    await db.commit()

    result = await db.execute(select(AuthUser).where(AuthUser.uid == uid))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not save the authenticated user.",
        )
    return user


async def get_current_user(
    credentials_header: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: AsyncSession = Depends(get_db),
) -> AuthUser:
    if credentials_header is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in to access this resource.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    claims = await run_in_threadpool(_verify_id_token, credentials_header.credentials)
    uid, provider = _get_identity(claims)
    if provider == "password" and not claims.get("email_verified", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verify your email before accessing this resource.",
        )

    result = await db.execute(select(AuthUser).where(AuthUser.uid == uid))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Complete sign-in before accessing this resource.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def sync_authenticated_user(
    db: AsyncSession, credentials_header: HTTPAuthorizationCredentials
) -> AuthUser:
    claims = await run_in_threadpool(_verify_id_token, credentials_header.credentials)
    _, provider = _get_identity(claims)
    email_verified = bool(claims.get("email_verified", False))
    if provider == "password" and not email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verify your email before signing in.",
        )
    return await _upsert_user(db, claims, email_verified)


async def send_email_otp(
    db: AsyncSession, credentials_header: HTTPAuthorizationCredentials
) -> dict[str, str]:
    claims = await run_in_threadpool(_verify_id_token, credentials_header.credentials)
    uid, provider = _get_identity(claims)
    email = claims.get("email")
    if provider != "password" or not isinstance(email, str) or not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email verification codes are only available for email/password accounts.",
        )
    if claims.get("email_verified", False):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This email address is already verified.",
        )

    secret = _get_otp_secret()
    mail_settings = _smtp_settings()
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(EmailOtpChallenge)
        .where(EmailOtpChallenge.uid == uid)
        .with_for_update()
    )
    challenge = result.scalar_one_or_none()
    if challenge and now - challenge.sent_at < OTP_RESEND_COOLDOWN:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Wait one minute before requesting another verification code.",
        )

    code = f"{secrets.randbelow(1_000_000):06d}"
    if challenge is None:
        challenge = EmailOtpChallenge(
            uid=uid,
            code_hash=_hash_otp(uid, code, secret),
            attempts=0,
            expires_at=now + OTP_EXPIRY,
            sent_at=now,
        )
        db.add(challenge)
    else:
        challenge.code_hash = _hash_otp(uid, code, secret)
        challenge.attempts = 0
        challenge.expires_at = now + OTP_EXPIRY
        challenge.sent_at = now
    await db.commit()

    try:
        await run_in_threadpool(_send_otp_email, mail_settings, email, code)
    except (OSError, smtplib.SMTPException, ssl.SSLError) as exc:
        await db.delete(challenge)
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not send the verification email. Check the SMTP settings and try again.",
        ) from exc
    return {"message": "A verification code was sent to your email address."}


async def verify_email_otp(
    db: AsyncSession,
    credentials_header: HTTPAuthorizationCredentials,
    code: str,
) -> AuthUser:
    claims = await run_in_threadpool(_verify_id_token, credentials_header.credentials)
    uid, provider = _get_identity(claims)
    if provider != "password":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email verification codes are only available for email/password accounts.",
        )
    if claims.get("email_verified", False):
        return await _upsert_user(db, claims, True)

    secret = _get_otp_secret()
    result = await db.execute(
        select(EmailOtpChallenge)
        .where(EmailOtpChallenge.uid == uid)
        .with_for_update()
    )
    challenge = result.scalar_one_or_none()
    if challenge is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Request a verification code before entering it.",
        )

    now = datetime.now(timezone.utc)
    if challenge.expires_at <= now:
        await db.delete(challenge)
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The verification code has expired. Request a new one.",
        )
    if challenge.attempts >= OTP_MAX_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many incorrect codes. Request a new verification code.",
        )
    if not hmac.compare_digest(
        challenge.code_hash,
        _hash_otp(uid, code, secret),
    ):
        challenge.attempts += 1
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The verification code is incorrect.",
        )

    try:
        await run_in_threadpool(
            auth.update_user,
            uid,
            email_verified=True,
            app=_get_firebase_app(),
        )
    except firebase_admin.exceptions.FirebaseError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Could not verify the Firebase account. Try again.",
        ) from exc

    await db.delete(challenge)
    user = await _upsert_user(db, claims, True)
    return user