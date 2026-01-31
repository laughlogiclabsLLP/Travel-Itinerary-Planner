"""Trip API input and output schemas."""

from datetime import date, datetime
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

ShortText = Annotated[str, Field(min_length=1, max_length=255)]
Currency = Annotated[str, Field(pattern=r"^[A-Z]{3}$")]
Status = Annotated[str, Field(min_length=1, max_length=32)]
CoverURL = Annotated[str, Field(min_length=1, max_length=2048)]


class TripCreate(BaseModel):
    """Validated complete trip details."""

    model_config = ConfigDict(extra="forbid")
    title: ShortText
    destination: ShortText
    start_date: date
    end_date: date
    currency: Currency
    status: Status = "draft"
    cover_url: CoverURL | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> Self:
        if self.end_date < self.start_date:
            raise ValueError("End date cannot precede start date")
        return self


class TripPatch(BaseModel):
    """Partial updates; only the cover URL may explicitly be null."""

    model_config = ConfigDict(extra="forbid")
    title: ShortText | None = None
    destination: ShortText | None = None
    start_date: date | None = None
    end_date: date | None = None
    currency: Currency | None = None
    status: Status | None = None
    cover_url: CoverURL | None = None

    @model_validator(mode="after")
    def reject_nulls(self) -> Self:
        for field in self.model_fields_set - {"cover_url"}:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class TripOutput(TripCreate):
    """Stored trip with owner and timestamps."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    owner_id: int
    created_at: datetime
    updated_at: datetime


class TripPage(BaseModel):
    """A page of trips and its total matching count."""

    items: list[TripOutput]
    total: int
    limit: int
    offset: int