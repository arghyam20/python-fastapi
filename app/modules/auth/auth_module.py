"""Module entry point: expose its HTTP controller."""

from app.modules.auth.auth_controller import router

__all__ = ["router"]
