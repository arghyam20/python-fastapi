from sqlalchemy import select

from app.modules.category.category_entity import Category


class CategoryRepository:
    def __init__(self, db):
        self.db = db

    def list(self, owner_id, offset, limit):
        return self.db.scalars(
            select(Category)
            .where(Category.owner_id == owner_id, Category.is_deleted.is_(False))
            .order_by(Category.id.desc())
            .offset(offset)
            .limit(limit)
        ).all()

    def get(self, category_id, owner_id):
        return self.db.scalar(
            select(Category).where(
                Category.id == category_id,
                Category.owner_id == owner_id,
                Category.is_deleted.is_(False),
            )
        )

    def add(self, owner_id, values):
        category = Category(owner_id=owner_id, is_deleted=False, **values)
        self.db.add(category)
        return category
