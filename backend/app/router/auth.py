from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.auth import AuthUser
from app.schema.auth import (
    AuthTokenResponse,
    AuthUserResponse,
    EmailOtpResendRequest,
    EmailSignupOtpVerifyRequest,
    EmailSignupResponse,
    EmailOtpVerifyRequest,
    EmailPasswordRequest,
    GoogleTokenRequest,
)
from app.services.auth import (
    get_current_user,
    login_with_google,
    login_with_password,
    register_with_password,
    revoke_user_sessions,
    resend_signup_email_otp,
    send_email_otp,
    sync_authenticated_user,
    to_auth_token,
    verify_email_otp,
    verify_signup_email_otp,
)


router = APIRouter(prefix="/auth", tags=["auth"])
bearer = HTTPBearer()

anish = "hello"

@router.post(
    "/register",
    response_model=EmailSignupResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: EmailPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> EmailSignupResponse:
    return await register_with_password(
        db,
        data.email,
        data.password,
        data.display_name,
    )


@router.post("/register/resend-verification")
async def resend_registration_code(
    data: EmailOtpResendRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    return await resend_signup_email_otp(db, data.email)


@router.post("/register/verify-email", response_model=AuthTokenResponse)
async def verify_registration_email(
    payload: EmailSignupOtpVerifyRequest,
    db: AsyncSession = Depends(get_db),
) -> AuthTokenResponse:
    return await verify_signup_email_otp(db, payload.email, payload.code)


@router.post("/login", response_model=AuthTokenResponse)
async def login(
    data: EmailPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> AuthTokenResponse:
    return await login_with_password(db, data.email, data.password)


@router.post("/google", response_model=AuthTokenResponse)
async def google_sign_in(
    payload: GoogleTokenRequest,
    db: AsyncSession = Depends(get_db),
) -> AuthTokenResponse:
    return await login_with_google(db, payload.id_token)


@router.post("/session", response_model=AuthTokenResponse)
async def create_session(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> AuthTokenResponse:
    user = await sync_authenticated_user(db, credentials)
    return to_auth_token(user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    db: AsyncSession = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
) -> None:
    await revoke_user_sessions(db, current_user)


@router.post("/email/otp/send")
async def send_email_verification_code(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    return await send_email_otp(db, credentials)


@router.post("/email/otp/verify", response_model=AuthUserResponse)
async def verify_registration_otp(
    payload: EmailOtpVerifyRequest,
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> AuthUser:
    return await verify_email_otp(db, credentials, payload.code)


@router.get("/me", response_model=AuthUserResponse)
async def me(
    current_user: AuthUser = Depends(get_current_user),
) -> AuthUser:
    return current_user
