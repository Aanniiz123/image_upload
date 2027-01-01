from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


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


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: AuthUserResponse


class EmailSignupResponse(BaseModel):
    email: str
    verification_required: bool = True


class EmailOtpResendRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        email = value.strip().lower()
        if "@" not in email or email.startswith("@") or email.endswith("@"):
            raise ValueError("Enter a valid email address.")
        return email


class EmailOtpVerifyRequest(BaseModel):
    code: str = Field(pattern=r"^[0-9]{6}$")


class EmailSignupOtpVerifyRequest(EmailOtpResendRequest):
    code: str = Field(pattern=r"^[0-9]{6}$")


class EmailPasswordRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=255)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        email = value.strip().lower()
        if "@" not in email or email.startswith("@") or email.endswith("@"):
            raise ValueError("Enter a valid email address.")
        return email

    @field_validator("display_name")
    @classmethod
    def normalize_display_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class GoogleTokenRequest(BaseModel):
    id_token: str = Field(min_length=20)
