"""Shared pagination and response metadata schemas."""

from pydantic import BaseModel, ConfigDict, Field


class StrictSchema(BaseModel):
    """Base schema with strict ORM compatibility."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class PaginationMeta(StrictSchema):
    """Consistent pagination metadata."""

    page: int = Field(ge=1)
    page_size: int = Field(ge=1, le=50)
    total_items: int = Field(ge=0)
    total_pages: int = Field(ge=0)
