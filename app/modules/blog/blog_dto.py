from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class CreateBlogDto(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=200)
    slug: str = Field(min_length=1, max_length=220)
    excerpt: str | None = Field(default=None, max_length=500)
    content: str = Field(min_length=1)
    category_id: int | None = Field(default=None, gt=0)
    status: Literal["active", "inactive"] = "active"
    featured_image: str | None = Field(default=None, max_length=512)
    banner_image: str | None = Field(default=None, max_length=512)
    published_at: datetime | None = None

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        normalized = value.strip().lower()
        if not normalized.replace("-", "").replace("_", "").isalnum():
            raise ValueError("Slug may contain only letters, numbers, hyphen or underscore")
        return normalized


class UpdateBlogDto(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    slug: str | None = Field(default=None, min_length=1, max_length=220)
    excerpt: str | None = Field(default=None, max_length=500)
    content: str | None = Field(default=None, min_length=1)
    category_id: int | None = Field(default=None, gt=0)
    status: Literal["active", "inactive"] | None = None
    featured_image: str | None = Field(default=None, max_length=512)
    banner_image: str | None = Field(default=None, max_length=512)
    published_at: datetime | None = None

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str | None) -> str | None:
        if value is None:
            return value
        normalized = value.strip().lower()
        if not normalized.replace("-", "").replace("_", "").isalnum():
            raise ValueError("Slug may contain only letters, numbers, hyphen or underscore")
        return normalized

    @model_validator(mode="after")
    def at_least_one_field(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")
        return self


class BlogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    slug: str
    excerpt: str | None
    content: str
    category_id: int | None
    author_id: int
    status: str
    featured_image: str | None
    banner_image: str | None
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime
