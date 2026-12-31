from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AuthUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    uid: str
    email: str | None
    display_name: str | None
    photo_url: str | None
    provider: str
    email_verified: bool
    created_at: datetime
    last_login_at: datetime


class EmailOtpVerifyRequest(BaseModel):
    code: str = Field(pattern=r"^[0-9]{6}$")