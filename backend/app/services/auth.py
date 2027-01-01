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
from uuid import uuid4

import bcrypt
import firebase_admin
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth, credentials
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.database import get_db
from app.models.auth import AuthUser
from app.models.email_otp_challenge import EmailOtpChallenge
from app.schema.auth import (
    AuthTokenResponse,
    AuthUserResponse,
    EmailSignupResponse,
)


_firebase_app_lock = threading.Lock()
_bearer = HTTPBearer(auto_error=False)
OTP_EXPIRY = timedelta(minutes=10)
OTP_RESEND_COOLDOWN = timedelta(seconds=60)
OTP_MAX_ATTEMPTS = 5
JWT_ISSUER = "image-upload"
JWT_ALGORITHM = "HS256"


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


def _get_jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET", "").strip().strip('"').strip("'")
    if len(secret.encode("utf-8")) < 16:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="JWT_SECRET must contain at least 16 bytes.",
        )
    return secret

def _jwt_expiry() -> timedelta:
    try:
        minutes = int(os.getenv("JWT_EXPIRE_MINUTES", "10080"))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="JWT_EXPIRE_MINUTES must be an integer.",
        ) from exc
    if minutes <= 0:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="JWT_EXPIRE_MINUTES must be greater than zero.",
        )
    return timedelta(minutes=minutes)


def _hash_otp(uid: str, code: str, secret: bytes) -> str:
    return hmac.new(secret, f"{uid}:{code}".encode("utf-8"), hashlib.sha256).hexdigest()


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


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


def _user_to_response(user: AuthUser) -> AuthUserResponse:
    return AuthUserResponse.model_validate(user)


def create_access_token(user: AuthUser) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user.uid,
        "email": user.email,
        "provider": user.provider,
        "ver": user.token_version,
        "iss": JWT_ISSUER,
        "typ": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + _jwt_expiry()).timestamp()),
    }
    return jwt.encode(payload, _get_jwt_secret(), algorithm=JWT_ALGORITHM)


def to_auth_token(user: AuthUser) -> AuthTokenResponse:
    return AuthTokenResponse(access_token=create_access_token(user), user=_user_to_response(user))


def _unverified_jwt_header(token: str) -> dict[str, Any] | None:
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError:
        return None
    return header if isinstance(header, dict) else None


def _decode_app_jwt(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            _get_jwt_secret(),
            algorithms=[JWT_ALGORITHM],
            issuer=JWT_ISSUER,
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session has expired. Sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The sign-in token is invalid.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    if payload.get("typ") != "access" or not isinstance(payload.get("sub"), str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The sign-in token is invalid.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload


def _google_client_ids() -> list[str]:
    values = [
        os.getenv("GOOGLE_CLIENT_ID", "").strip(),
        os.getenv("GOOGLE_CLIENT_IDS", "").strip(),
    ]
    client_ids: list[str] = []
    for value in values:
        for item in value.split(","):
            client_id = item.strip().strip('"').strip("'")
            if client_id and client_id not in client_ids:
                client_ids.append(client_id)
    return client_ids


def _unverified_claims(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            options={
                "verify_signature": False,
                "verify_aud": False,
                "verify_exp": False,
                "verify_iss": False,
            },
        )
    except jwt.PyJWTError:
        return {}
    return payload if isinstance(payload, dict) else {}


def _verify_google_jwt(token: str, audience: str | None) -> dict[str, Any]:
    request = google_requests.Request()
    try:
        return google_id_token.verify_oauth2_token(
            token,
            request,
            audience=audience,
            clock_skew_in_seconds=60,
        )
    except TypeError:
        return google_id_token.verify_oauth2_token(token, request, audience)


def _verify_google_id_token(token: str) -> dict[str, Any]:
    unverified = _unverified_claims(token)
    issuer = unverified.get("iss")
    if isinstance(issuer, str) and "securetoken.google.com" in issuer:
        return _verify_id_token(token)

    audiences: list[str | None] = [*_google_client_ids()]
    token_audience = unverified.get("aud")
    if isinstance(token_audience, str):
        audiences.append(token_audience)
    elif isinstance(token_audience, list):
        audiences.extend(item for item in token_audience if isinstance(item, str))
    audiences.append(None)

    last_error: Exception | None = None
    seen: set[str | None] = set()
    for audience in audiences:
        if audience in seen:
            continue
        seen.add(audience)
        try:
            claims = _verify_google_jwt(token, audience)
            if claims.get("iss") not in {"accounts.google.com", "https://accounts.google.com"}:
                raise ValueError("Invalid Google token issuer.")
            return claims
        except Exception as exc:  # noqa: BLE001 - google-auth raises several types here
            last_error = exc

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="The Google sign-in token is invalid or expired.",
        headers={"WWW-Authenticate": "Bearer"},
    ) from last_error


async def _get_user_by_uid(db: AsyncSession, uid: str) -> AuthUser | None:
    result = await db.execute(select(AuthUser).where(AuthUser.uid == uid))
    return result.scalar_one_or_none()


async def _get_user_by_email(db: AsyncSession, email: str) -> AuthUser | None:
    result = await db.execute(
        select(AuthUser).where(func.lower(AuthUser.email) == email.lower())
    )
    return result.scalar_one_or_none()


async def _touch_login(
    db: AsyncSession,
    user: AuthUser,
    *,
    display_name: str | None = None,
    photo_url: str | None = None,
    email_verified: bool | None = None,
    provider: str | None = None,
) -> AuthUser:
    now = datetime.now(timezone.utc)
    user.last_login_at = now
    user.updated_at = now
    if display_name and not user.display_name:
        user.display_name = display_name
    if photo_url:
        user.photo_url = photo_url
    if email_verified:
        user.email_verified = True
    if provider and user.provider != "jwt":
        user.provider = provider
    await db.commit()
    await db.refresh(user)
    return user


async def _create_user(
    db: AsyncSession,
    *,
    uid: str,
    email: str | None,
    display_name: str | None,
    photo_url: str | None,
    provider: str,
    email_verified: bool,
    password_hash: str | None = None,
) -> AuthUser:
    now = datetime.now(timezone.utc)
    user = AuthUser(
        uid=uid,
        email=email,
        display_name=display_name,
        photo_url=photo_url,
        provider=provider,
        email_verified=email_verified,
        password_hash=password_hash,
        last_login_at=now,
        updated_at=now,
        created_at=now,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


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

    user = await _get_user_by_uid(db, uid)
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

    token = credentials_header.credentials
    header = _unverified_jwt_header(token)
    algorithm = header.get("alg") if header else None

    if algorithm == JWT_ALGORITHM:
        payload = _decode_app_jwt(token)
        user = await _get_user_by_uid(db, payload["sub"])
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Complete sign-in before accessing this resource.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.email_verified:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Verify your email before accessing this resource.",
            )
        token_version = payload.get("ver", 0)
        if type(token_version) is not int or token_version != user.token_version:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Your session has been revoked. Sign in again.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return user

    claims = await run_in_threadpool(_verify_id_token, token)
    uid, provider = _get_identity(claims)
    if provider == "password" and not claims.get("email_verified", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verify your email before accessing this resource.",
        )

    user = await _get_user_by_uid(db, uid)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Complete sign-in before accessing this resource.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def revoke_user_sessions(db: AsyncSession, user: AuthUser) -> None:
    user.token_version += 1
    user.updated_at = datetime.now(timezone.utc)
    await db.commit()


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


async def register_with_password(
    db: AsyncSession, email: str, password: str, display_name: str | None
) -> EmailSignupResponse:
    if len(password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Use a password of at most 72 characters.",
        )
    existing = await _get_user_by_email(db, email)
    if existing is not None:
        if existing.provider == "google.com":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This email is already registered with Google. Continue with Google instead.",
            )
        if (
            existing.provider == "jwt"
            and not existing.email_verified
            and existing.password_hash
        ):
            if not _verify_password(password, existing.password_hash):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Incorrect email or password.",
                )
            await _send_email_otp_to_address(db, existing.uid, email)
            return EmailSignupResponse(email=email)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists. Sign in instead.",
        )

    user = await _create_user(
        db,
        uid=f"jwt_{uuid4().hex}",
        email=email,
        display_name=display_name or email.split("@", 1)[0],
        photo_url=None,
        provider="jwt",
        email_verified=False,
        password_hash=_hash_password(password),
    )
    await _send_email_otp_to_address(db, user.uid, email)
    return EmailSignupResponse(email=email)


async def login_with_password(db: AsyncSession, email: str, password: str) -> AuthTokenResponse:
    user = await _get_user_by_email(db, email)
    if user is None or not user.password_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "This email is registered with Google. Continue with Google instead."
                if user and user.provider == "google.com"
                else "Incorrect email or password."
            ),
        )
    if not _verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )
    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Verify your email before signing in. Register again to resend the code.",
        )
    user = await _touch_login(db, user)
    return to_auth_token(user)


async def login_with_google(db: AsyncSession, id_token: str) -> AuthTokenResponse:
    claims = await run_in_threadpool(_verify_google_id_token, id_token)
    subject = claims.get("sub")
    email = claims.get("email")
    if not isinstance(subject, str) or not subject:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="The Google sign-in token has no user ID.",
        )
    if not claims.get("email_verified", False) or not isinstance(email, str) or not email:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Google did not provide a verified email address.",
        )

    email = email.strip().lower()
    uid = f"google_{subject}"[:128]
    display_name = claims.get("name") if isinstance(claims.get("name"), str) else None
    photo_url = claims.get("picture") if isinstance(claims.get("picture"), str) else None

    user = await _get_user_by_uid(db, uid) or await _get_user_by_email(db, email)
    if user is None:
        user = await _create_user(
            db,
            uid=uid,
            email=email,
            display_name=display_name,
            photo_url=photo_url,
            provider="google.com",
            email_verified=True,
        )
        return to_auth_token(user)

    if user.email and user.email.lower() != email and user.uid != uid:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This Google account could not be linked because the email is already in use.",
        )

    user = await _touch_login(
        db,
        user,
        display_name=display_name,
        photo_url=photo_url,
        email_verified=True,
        provider="google.com" if not user.password_hash else None,
    )
    return to_auth_token(user)


async def _send_email_otp_to_address(
    db: AsyncSession,
    uid: str,
    email: str,
) -> dict[str, str]:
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


async def resend_signup_email_otp(db: AsyncSession, email: str) -> dict[str, str]:
    user = await _get_user_by_email(db, email)
    if (
        user is not None
        and user.provider == "jwt"
        and user.password_hash
        and not user.email_verified
    ):
        return await _send_email_otp_to_address(db, user.uid, email)
    return {"message": "If the account needs verification, a code was sent."}


async def _verify_email_otp_challenge(
    db: AsyncSession,
    uid: str,
    code: str,
) -> EmailOtpChallenge:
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
            detail="Invalid or expired verification code.",
        )

    now = datetime.now(timezone.utc)
    if challenge.expires_at <= now:
        await db.delete(challenge)
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification code.",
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
            detail="Invalid or expired verification code.",
        )
    return challenge


async def verify_signup_email_otp(
    db: AsyncSession,
    email: str,
    code: str,
) -> AuthTokenResponse:
    user = await _get_user_by_email(db, email)
    if (
        user is None
        or user.provider != "jwt"
        or not user.password_hash
        or user.email_verified
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification code.",
        )

    challenge = await _verify_email_otp_challenge(db, user.uid, code)
    now = datetime.now(timezone.utc)
    user.email_verified = True
    user.updated_at = now
    await db.delete(challenge)
    await db.commit()
    await db.refresh(user)
    return to_auth_token(user)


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

    return await _send_email_otp_to_address(db, uid, email)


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

    challenge = await _verify_email_otp_challenge(db, uid, code)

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
