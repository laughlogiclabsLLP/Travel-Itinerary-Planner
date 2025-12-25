"""Login request and access-token response schemas."""

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginInput(BaseModel):
    """Credentials accepted by the login endpoint."""

    model_config = ConfigDict(extra="forbid")
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=1, max_length=128)


class AccessTokenOutput(BaseModel):
    """A short-lived bearer access token."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int = 900