from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.app_module import router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers


def create_app():
    settings = get_settings()
    settings.public_dir.mkdir(parents=True, exist_ok=True)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    app = FastAPI(
        title=settings.app_name,
        description="Modular FastAPI REST API with JWT Auth, Role-based Access Control, and Categories.",
        version="1.0.0",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    app.include_router(router)
    app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

    @app.post("/api/roles", include_in_schema=False)
    async def unsupported_role_post():
        raise HTTPException(status_code=405, detail="Method Not Allowed")

    @app.api_route(
        "/api/{file_path:path}",
        methods=["POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"],
        include_in_schema=False,
    )
    async def missing_api_route(file_path: str):
        raise HTTPException(status_code=404, detail="Not Found")

    @app.get("/public", include_in_schema=False)
    @app.get("/public/{file_path:path}", include_in_schema=False)
    async def redirect_public(request: Request, file_path: str = ""):
        target_url = f"/{file_path.lstrip('/')}" if file_path else "/"
        if request.url.query:
            target_url = f"{target_url}?{request.url.query}"
        return RedirectResponse(url=target_url, status_code=307)

    @app.get("/{file_path:path}", include_in_schema=False)
    async def serve_public_root(file_path: str):
        target = (settings.public_dir / file_path).resolve()
        if target.is_file() and target.is_relative_to(settings.public_dir.resolve()):
            return FileResponse(target)
        raise HTTPException(status_code=404, detail="Not Found")

    return app


app = create_app()
