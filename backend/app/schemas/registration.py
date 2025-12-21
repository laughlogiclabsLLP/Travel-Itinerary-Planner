"""Registration request and generic public response schemas."""

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class RegistrationInput(BaseModel):
    """Validate registration data and reject unexpected privileged fields."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=255)
    display_name: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=12, max_length=128)

    @field_validator("display_name", "password")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        """Reject whitespace-only input without altering password characters."""
        if not value.strip():
            raise ValueError("Must not be blank")
        return value


class RegistrationOutput(BaseModel):
    """Return the same message for a new or previously registered email."""

    message: str = "If registration is available, your request has been accepted."