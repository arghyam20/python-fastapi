from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.helpers.file_upload import validate_upload_path
from app.modules.blog.blog_repository import BlogRepository
from app.modules.category.category_entity import Category


class BlogService:
    def __init__(self, db):
        self.db = db
        self.repository = BlogRepository(db)

    def validate_category(self, category_id, owner_id):
        if category_id is None:
            return
        category = self.db.scalar(
            select(Category).where(
                Category.id == category_id,
                Category.owner_id == owner_id,
                Category.is_deleted.is_(False),
            )
        )
        if category is None:
            raise HTTPException(422, "Category not found")

    def save(self, author, data, blog_id=None):
        values = data.model_dump(exclude_unset=True)
        for field in ("featured_image", "banner_image"):
            if values.get(field) is not None:
                validate_upload_path(values[field])
        if "category_id" in values:
            self.validate_category(values["category_id"], author.id)
        try:
            if blog_id is None:
                from app.modules.blog.blog_entity import Blog

                blog = Blog(author_id=author.id, is_deleted=False, **values)
                self.db.add(blog)
            else:
                blog = self.repository.get_by_id(blog_id, author.id)
                if blog is None:
                    raise HTTPException(404, "Blog not found")
                for key, value in values.items():
                    setattr(blog, key, value)
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(409, "Blog slug already exists") from None
        return blog

    def get(self, blog_id, author_id=None):
        blog = self.repository.get_by_id(blog_id, author_id)
        if blog is None:
            raise HTTPException(404, "Blog not found")
        return blog

    def delete(self, blog_id, author_id):
        blog = self.get(blog_id, author_id)
        blog.is_deleted = True
        self.db.commit()
