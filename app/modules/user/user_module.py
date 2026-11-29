"""Module entry point: expose its HTTP controller."""

from app.modules.user.user_controller import router

__all__ = ["router"]
