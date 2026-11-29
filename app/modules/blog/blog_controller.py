from fastapi import APIRouter, Query

from app.core.dependencies import CurrentUser, Db
from app.core.response import ApiResponse, api_response
from app.database.base import StatusEnum
from app.modules.blog.blog_dto import BlogResponse, CreateBlogDto, UpdateBlogDto
from app.modules.blog.blog_service import BlogService

router = APIRouter(prefix="/blogs", tags=["Blogs"])


@router.get("", response_model=ApiResponse[list[BlogResponse]])
def list_blogs(
    db: Db,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    category_id: int | None = Query(None, gt=0),
):
    blogs = BlogService(db).repository.list(offset, limit, category_id)
    return api_response(blogs, message="Blogs retrieved successfully")


@router.get("/{blog_id}", response_model=ApiResponse[BlogResponse])
def get_blog(blog_id: int, db: Db):
    blog = BlogService(db).repository.get_by_id(blog_id)
    if blog is None or blog.status not in (StatusEnum.active, "active"):
        from fastapi import HTTPException

        raise HTTPException(404, "Blog not found")
    return api_response(blog, message="Blog retrieved successfully")


@router.post("", response_model=ApiResponse[BlogResponse], status_code=201)
def create_blog(data: CreateBlogDto, db: Db, user: CurrentUser):
    blog = BlogService(db).save(user, data)
    return api_response(blog, message="Blog created successfully", code=201)


@router.patch("/{blog_id}", response_model=ApiResponse[BlogResponse])
def update_blog(blog_id: int, data: UpdateBlogDto, db: Db, user: CurrentUser):
    blog = BlogService(db).save(user, data, blog_id)
    return api_response(blog, message="Blog updated successfully")


@router.delete("/{blog_id}", response_model=ApiResponse[None])
def delete_blog(blog_id: int, db: Db, user: CurrentUser):
    BlogService(db).delete(blog_id, user.id)
    return api_response(None, message="Blog deleted successfully")
