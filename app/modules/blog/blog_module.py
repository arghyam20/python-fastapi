"""Module entry point: expose its HTTP controller."""

from app.modules.blog.blog_controller import router

__all__ = ["router"]
