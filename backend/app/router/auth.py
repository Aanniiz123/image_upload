from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.auth import AuthUser
from app.schema.auth import AuthUserResponse, EmailOtpVerifyRequest
from app.services.auth import (
    get_current_user,
    send_email_otp,
    sync_authenticated_user,
    verify_email_otp,
)


router = APIRouter(prefix="/auth", tags=["authentication"])
bearer = HTTPBearer()


@router.post("/session", response_model=AuthUserResponse)
async def sync_authenticated_session(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> AuthUser:
    return await sync_authenticated_user(db, credentials)


@router.post("/email/otp")
async def send_registration_otp(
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
async def get_authenticated_user(
    user: AuthUser = Depends(get_current_user),
) -> AuthUser:
    return user