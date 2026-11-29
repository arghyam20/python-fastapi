from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CreateCategoryDto(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    image: str | None = Field(default=None, max_length=512)
    parent_id: int | None = Field(default=None, gt=0)
    status: Literal["active", "inactive"] = "active"


class UpdateCategoryDto(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=5000)
    image: str | None = Field(default=None, max_length=512)
    parent_id: int | None = Field(default=None, gt=0)
    status: Literal["active", "inactive"] | None = None

    @model_validator(mode="after")
    def name_not_null(self):
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("name cannot be null")
        return self


class UpdateCategoryStatusDto(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["active", "inactive"]


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    owner_id: int
    parent_id: int | None = None
    name: str
    description: str | None = None
    image: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime
