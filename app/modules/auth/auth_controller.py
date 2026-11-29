import json
from typing import Any

from fastapi import APIRouter, Request
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.core.dependencies import CurrentUser, Db
from app.core.response import ApiResponse, api_response
from app.helpers.file_upload import save_upload
from app.modules.auth.auth_dto import LoginDto, RefreshDto, TokenResponse
from app.modules.auth.auth_service import AuthService
from app.modules.user.user_dto import RegisterDto, UpdateUserDto, UserResponse
from app.modules.user.user_service import UserService

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=ApiResponse[UserResponse], status_code=201)
def register(data: RegisterDto, db: Db):
    user = UserService(db).register(data)
    return api_response(user, message="User registered successfully", code=201)


@router.post("/login", response_model=ApiResponse[TokenResponse])
def login(data: LoginDto, db: Db):
    tokens = AuthService(db).login(data.email, data.password)
    return api_response(tokens, message="Login successful", code=200)


@router.post("/refresh", response_model=ApiResponse[TokenResponse])
def refresh(data: RefreshDto, db: Db):
    tokens = AuthService(db).refresh(data.refresh_token)
    return api_response(tokens, message="Token refreshed successfully", code=200)


@router.post("/logout", response_model=ApiResponse[None])
def logout(data: RefreshDto, db: Db):
    AuthService(db).logout(data.refresh_token)
    return api_response(None, message="Logged out successfully", code=200)


@router.get("/me", response_model=ApiResponse[UserResponse])
def profile(user: CurrentUser):
    return api_response(user, message="Profile retrieved successfully", code=200)


@router.patch(
    "/me",
    response_model=ApiResponse[UserResponse],
    openapi_extra={
        "requestBody": {
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "profile_image": {
                                "type": "string",
                                "format": "binary",
                                "description": "Profile image file (PNG, JPEG, WebP, PDF)",
                            },
                        },
                    }
                },
                "application/json": {"schema": {"$ref": "#/components/schemas/UpdateUserDto"}},
            }
        }
    },
)
async def update_profile(request: Request, db: Db, user: CurrentUser):
    content_type = request.headers.get("content-type", "")
    if "multipart/form-data" in content_type or "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        payload: dict[str, Any] = {}
        if "name" in form:
            raw_name = form.get("name")
            payload["name"] = None if raw_name in (None, "", "null") else str(raw_name)

        if "profile_image" in form:
            field = form["profile_image"]
            if hasattr(field, "filename") and field.filename:
                _, file_url, _ = save_upload(field, "user")
                payload["profile_image"] = file_url
            elif isinstance(field, str):
                payload["profile_image"] = None if field in ("", "null", "none") else field
            else:
                payload["profile_image"] = None

        try:
            data = UpdateUserDto.model_validate(payload)
        except ValidationError as exc:
            raise RequestValidationError(exc.errors()) from exc
    else:
        try:
            body = await request.json()
        except json.JSONDecodeError:
            body = {}
        try:
            data = UpdateUserDto.model_validate(body)
        except ValidationError as exc:
            raise RequestValidationError(exc.errors()) from exc

    updated = UserService(db).update(user, data)
    return api_response(updated, message="Profile updated successfully", code=200)
