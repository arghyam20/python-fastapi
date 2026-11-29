from fastapi import APIRouter

from app.modules.auth.auth_module import router as auth_router
from app.modules.blog.blog_module import router as blog_router
from app.modules.category.category_module import router as category_router
from app.modules.role.role_module import router as role_router
from app.modules.user.user_module import router as user_router

router = APIRouter(prefix="/api")
for module_router in (auth_router, user_router, category_router, role_router, blog_router):
    router.include_router(module_router)
