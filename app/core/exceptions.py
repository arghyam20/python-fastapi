import logging
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.response import api_error_response

logger = logging.getLogger(__name__)


def remove_openapi_examples(value: Any) -> None:
    if isinstance(value, dict):
        value.pop("example", None)
        value.pop("examples", None)
        for child in value.values():
            remove_openapi_examples(child)
    elif isinstance(value, list):
        for child in value:
            remove_openapi_examples(child)


async def http_exception_handler(
    request: Request, exc: HTTPException | StarletteHTTPException
) -> JSONResponse:
    headers = getattr(exc, "headers", None)
    return JSONResponse(
        status_code=exc.status_code,
        content=api_error_response(
            message=str(exc.detail),
            code=exc.status_code,
            data=None,
        ),
        headers=headers,
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = exc.errors()
    messages = []
    for err in errors:
        loc = " -> ".join(str(item) for item in err.get("loc", []))
        messages.append(f"{loc}: {err.get('msg', 'invalid')}")
    message = "; ".join(messages) if messages else "Validation error"
    return JSONResponse(
        status_code=422,
        content=api_error_response(
            message=f"Validation error: {message}",
            code=422,
            data=jsonable_encoder(errors),
        ),
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled server error: %s", exc)
    return JSONResponse(
        status_code=500,
        content=api_error_response(
            message="Internal server error",
            code=500,
            data=None,
        ),
    )


def setup_custom_openapi(app: FastAPI) -> None:
    def custom_openapi() -> dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema
        openapi_schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
        )
        schemas = openapi_schema.get("components", {}).get("schemas", {})
        if "HTTPValidationError" in schemas:
            schemas["HTTPValidationError"] = {
                "title": "HTTPValidationError",
                "type": "object",
                "properties": {
                    "success": {
                        "title": "Success",
                        "type": "boolean",
                        "default": False,
                    },
                    "code": {
                        "title": "Code",
                        "type": "integer",
                        "default": 422,
                    },
                    "message": {
                        "title": "Message",
                        "type": "string",
                    },
                    "data": {
                        "title": "Data",
                        "type": "array",
                        "items": {"$ref": "#/components/schemas/ValidationError"},
                    },
                },
                "required": ["success", "code", "message"],
            }
        remove_openapi_examples(openapi_schema)
        app.openapi_schema = openapi_schema
        return app.openapi_schema

    app.openapi = custom_openapi


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)
    setup_custom_openapi(app)
