import json
from typing import Any

from fastapi import APIRouter, Query, Request
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.core.dependencies import CurrentUser, Db
from app.core.response import ApiResponse, api_response
from app.helpers.file_upload import save_upload
from app.modules.category.category_dto import (
    CategoryResponse,
    CreateCategoryDto,
    UpdateCategoryDto,
    UpdateCategoryStatusDto,
)
from app.modules.category.category_service import CategoryService

router = APIRouter(prefix="/categories", tags=["Categories"])


async def parse_category_payload(request: Request) -> dict[str, Any]:
    content_type = request.headers.get("content-type", "")
    if "multipart/form-data" in content_type or "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        payload: dict[str, Any] = {}
        if "name" in form:
            raw_name = form.get("name")
            payload["name"] = None if raw_name in (None, "", "null") else str(raw_name)

        if "description" in form:
            raw_desc = form.get("description")
            payload["description"] = None if raw_desc in (None, "", "null") else str(raw_desc)

        if "status" in form:
            raw_status = form.get("status")
            if raw_status not in (None, ""):
                payload["status"] = str(raw_status)
        if "parent_id" in form:
            raw_parent_id = form.get("parent_id")
            payload["parent_id"] = None if raw_parent_id in (None, "", "null") else str(raw_parent_id)

        if "image" in form:
            field = form["image"]
            if hasattr(field, "filename") and field.filename:
                _, file_url, _ = save_upload(field, "category-images")
                payload["image"] = file_url
            elif isinstance(field, str):
                payload["image"] = None if field in ("", "null", "none") else field
            else:
                payload["image"] = None

        return payload

    try:
        body = await request.json()
        return body if isinstance(body, dict) else {}
    except json.JSONDecodeError:
        return {}


@router.get("", response_model=ApiResponse[list[CategoryResponse]])
def list_categories(
    db: Db, user: CurrentUser, offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100)
):
    categories = CategoryService(db).repository.list(user.id, offset, limit)
    return api_response(categories, message="Categories retrieved successfully", code=200)


@router.post(
    "",
    response_model=ApiResponse[CategoryResponse],
    status_code=201,
    openapi_extra={
        "requestBody": {
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "parent_id": {"type": "integer", "nullable": True},
                            "description": {
                                "type": "string",
                            },
                            "image": {
                                "type": "string",
                                "format": "binary",
                                "description": "Category image file (PNG, JPEG, WebP, PDF) or image path",
                            },
                            "status": {
                                "type": "string",
                                "enum": ["active", "inactive"],
                                "default": "active",
                            },
                        },
                        "required": ["name"],
                    }
                },
                "application/json": {"schema": CreateCategoryDto.model_json_schema()},
            }
        }
    },
)
async def create_category(request: Request, db: Db, user: CurrentUser):
    payload = await parse_category_payload(request)
    try:
        data = CreateCategoryDto.model_validate(payload)
    except ValidationError as exc:
        raise RequestValidationError(exc.errors()) from exc

    category = CategoryService(db).save(user.id, data)
    return api_response(category, message="Category created successfully", code=201)


@router.get("/{category_id}", response_model=ApiResponse[CategoryResponse])
def get_category(category_id: int, db: Db, user: CurrentUser):
    category = CategoryService(db).get(category_id, user.id)
    return api_response(category, message="Category retrieved successfully", code=200)


@router.patch(
    "/{category_id}",
    response_model=ApiResponse[CategoryResponse],
    openapi_extra={
        "requestBody": {
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "parent_id": {"type": "integer", "nullable": True},
                            "description": {
                                "type": "string",
                            },
                            "image": {
                                "type": "string",
                                "format": "binary",
                                "description": "Category image file (PNG, JPEG, WebP, PDF) or image path",
                            },
                            "status": {
                                "type": "string",
                                "enum": ["active", "inactive"],
                            },
                        },
                    }
                },
                "application/json": {"schema": UpdateCategoryDto.model_json_schema()},
            }
        }
    },
)
async def update_category(category_id: int, request: Request, db: Db, user: CurrentUser):
    payload = await parse_category_payload(request)
    try:
        data = UpdateCategoryDto.model_validate(payload)
    except ValidationError as exc:
        raise RequestValidationError(exc.errors()) from exc

    category = CategoryService(db).save(user.id, data, category_id)
    return api_response(category, message="Category updated successfully", code=200)


@router.patch("/{category_id}/status", response_model=ApiResponse[CategoryResponse])
def update_category_status(category_id: int, data: UpdateCategoryStatusDto, db: Db, user: CurrentUser):
    category = CategoryService(db).update_status(category_id, user.id, data.status)
    return api_response(category, message="Category status updated successfully", code=200)


@router.delete("/{category_id}", response_model=ApiResponse[None])
def delete_category(category_id: int, db: Db, user: CurrentUser):
    CategoryService(db).delete(category_id, user.id)
    return api_response(None, message="Category deleted successfully", code=200)
