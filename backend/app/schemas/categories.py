"""Public category schemas."""

from uuid import UUID

from app.schemas.common import StrictSchema


class CategoryPublic(StrictSchema):
    """Publicly exposed experience category."""

    id: UUID
    slug: str
    name: str
    description: str
    icon_name: str | None
    display_order: int
    published_experience_count: int = 0


class CategoryListResponse(StrictSchema):
    """Category collection response."""

    items: list[CategoryPublic]
    total_items: int
