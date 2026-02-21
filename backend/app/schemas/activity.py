"""Activity and day API contracts."""

from datetime import date, time
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.itinerary import ActivityCategory
from app.schemas.trip import ShortText, TripOutput

Position = Annotated[int, Field(strict=True, ge=0)]
Identifier = Annotated[int, Field(strict=True, gt=0)]
Cost = Annotated[int, Field(strict=True, ge=0)]


class ActivityCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: ShortText
    category: ActivityCategory
    start_time: time | None = None
    end_time: time | None = None
    notes: str | None = None
    cost_minor: Cost | None = None

    @model_validator(mode="after")
    def validate_times(self) -> Self:
        if any(value is not None and value.utcoffset() is not None
               for value in (self.start_time, self.end_time)):
            raise ValueError("Times must not include a timezone")
        if self.start_time is not None and self.end_time is not None:
            if self.end_time < self.start_time:
                raise ValueError("End time cannot precede start time")
        return self


class ActivityPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: ShortText | None = None
    category: ActivityCategory | None = None
    start_time: time | None = None
    end_time: time | None = None
    notes: str | None = None
    cost_minor: Cost | None = None
    day_id: Identifier | None = None
    position: Position | None = None

    @model_validator(mode="after")
    def reject_nulls(self) -> Self:
        for field in self.model_fields_set & {"title", "category", "day_id", "position"}:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class ActivityOutput(ActivityCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    day_id: int
    position: int


class DayOutput(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    trip_id: int
    date: date


class ItineraryDayOutput(DayOutput):
    activities: list[ActivityOutput]


class ItineraryOutput(TripOutput):
    days: list[ItineraryDayOutput]


class ReorderActivities(BaseModel):
    model_config = ConfigDict(extra="forbid")
    activity_ids: list[Identifier]

    @model_validator(mode="after")
    def unique_ids(self) -> Self:
        if len(set(self.activity_ids)) != len(self.activity_ids):
            raise ValueError("Activity IDs must be unique")
        return self