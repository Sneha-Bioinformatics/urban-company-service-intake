
import re
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field, field_validator, field_serializer, ConfigDict


# Allowed categories and priorities
Category = Literal[
    "ac_repair",
    "plumbing",
    "electrical",
    "cleaning",
    "salon",
    "appliance_repair"
]

Priority = Literal["urgent", "normal", "low"]

Status = Literal["open", "in_progress", "done"]


# Schema for creating a new request
class RequestCreate(BaseModel):

    customer_id: str = Field(min_length=1, max_length=20)

    message: str = Field(min_length=5, max_length=500)

    pin_code: str = Field(pattern=r"^[1-9][0-9]{5}$")

    created_at: datetime | None = None

    @field_validator("created_at", mode="before")
    @classmethod
    def validate_created_at(cls, value):
        if value is None:
            return None

        if not isinstance(value, str):
            raise ValueError("created_at must be a UTC timestamp")

        if not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z",
            value
        ):
            raise ValueError("created_at must use UTC format")

        try:
            return datetime.strptime(
                value, "%Y-%m-%dT%H:%M:%SZ"
            )
        except ValueError:
            raise ValueError("Invalid created_at timestamp")


# Schema for updating a request
class RequestUpdate(BaseModel):

    status: Status

    category: Category | None = None

    priority: Priority | None = None

    draft_reply: str | None = Field(
        default=None,
        min_length=1,
        max_length=300
    )


# Schema for returning one request
class RequestResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_id: str
    message: str
    pin_code: str
    status: Status
    created_at: datetime
    category: Category | None
    priority: Priority | None
    draft_reply: str | None

    @field_serializer("created_at")
    def serialize_created_at(self, value):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)

        return value.astimezone(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )


# Schema for listing requests
class RequestListResponse(BaseModel):

    total: int
    items: list[RequestResponse]


# Schema for AI triage input
class TriageRequest(BaseModel):

    message: str = Field(min_length=5, max_length=500)


# Schema for AI triage output
class TriageResponse(BaseModel):

    category: Category
    priority: Priority
    draft_reply: str = Field(min_length=1, max_length=300)
    provider: Literal["fake", "gemini", "groq", "ollama"]
