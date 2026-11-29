from sqlalchemy import select

from app.database.base import StatusEnum
from app.modules.blog.blog_entity import Blog


class BlogRepository:
    def __init__(self, db):
        self.db = db

    def list(self, offset, limit, category_id=None):
        query = (
            select(Blog)
            .where(
                Blog.is_deleted.is_(False),
                Blog.status == StatusEnum.active,
            )
            .order_by(Blog.published_at.desc().nullslast(), Blog.id.desc())
            .offset(offset)
            .limit(limit)
        )
        if category_id is not None:
            query = query.where(Blog.category_id == category_id)
        return self.db.scalars(query).all()

    def get_by_id(self, blog_id, author_id=None):
        query = select(Blog).where(Blog.id == blog_id, Blog.is_deleted.is_(False))
        if author_id is not None:
            query = query.where(Blog.author_id == author_id)
        return self.db.scalar(query)

    def get_by_slug(self, slug):
        return self.db.scalar(
            select(Blog).where(Blog.slug == slug, Blog.is_deleted.is_(False))
        )
