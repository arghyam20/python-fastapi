# Import every entity so Alembic sees all tables.
from app.modules.auth.auth_entity import RefreshToken
from app.modules.blog.blog_entity import Blog
from app.modules.category.category_entity import Category
from app.modules.role.role_entity import Role
from app.modules.user.user_entity import User

__all__ = ["Blog", "Category", "RefreshToken", "Role", "User"]
