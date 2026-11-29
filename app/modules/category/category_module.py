"""Module entry point: expose its HTTP controller."""

from app.modules.category.category_controller import router

__all__ = ["router"]
