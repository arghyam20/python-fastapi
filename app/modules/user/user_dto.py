from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.modules.role.role_dto import RoleResponse


class RegisterDto(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return value.lower()


class UpdateUserDto(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str | None = Field(default=None, min_length=1, max_length=100)
    profile_image: str | None = Field(default=None, max_length=512)

    @model_validator(mode="after")
    def name_not_null(self):
        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("name cannot be null")
        return self


class UpdateUserStatusDto(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["active", "inactive"]


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: EmailStr
    role_id: int | None = None
    role: RoleResponse | None = None
    profile_image: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime


class CreateUserDto(RegisterDto):
    role_id: int | None = Field(default=None, gt=0)
    profile_image: str | None = Field(default=None, max_length=512)
    status: Literal["active", "inactive"] = "active"


class AdminUpdateUserDto(UpdateUserDto):
    email: EmailStr | None = Field(default=None, max_length=254)
    password: str | None = Field(default=None, min_length=8, max_length=128)
    role_id: int | None = Field(default=None, gt=0)
    status: Literal["active", "inactive"] | None = None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return value.lower() if value else value

    @model_validator(mode="after")
    def required_fields_not_null(self):
        for field in ("email", "password", "role_id", "status"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self
