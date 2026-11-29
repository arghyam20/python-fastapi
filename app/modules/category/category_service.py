from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.helpers.file_upload import validate_upload_path
from app.modules.category.category_entity import Category
from app.modules.category.category_repository import CategoryRepository


class CategoryService:
    def __init__(self, db):
        self.db = db
        self.repository = CategoryRepository(db)

    def get(self, category_id, owner_id):
        category = self.repository.get(category_id, owner_id)
        if category is None:
            raise HTTPException(404, "Category not found")
        return category

    def save(self, owner_id, data, category_id=None):
        values = data.model_dump(exclude_unset=True)
        if values.get("image") is not None:
            validate_upload_path(values["image"])
        if "parent_id" in values:
            parent_id = values["parent_id"]
            if parent_id is not None:
                if category_id is not None and parent_id == category_id:
                    raise HTTPException(422, "A category cannot be its own parent")
                parent = self.repository.get(parent_id, owner_id)
                if parent is None:
                    raise HTTPException(422, "Parent category not found")
                if parent.parent_id is not None:
                    raise HTTPException(422, "Only one category parent level is allowed")
                if category_id is not None:
                    child = self.db.scalar(
                        select(Category).where(
                            Category.parent_id == category_id,
                            Category.owner_id == owner_id,
                            Category.is_deleted.is_(False),
                        )
                    )
                    if child is not None:
                        raise HTTPException(422, "A parent category cannot become a child")
        if category_id is None:
            category = self.repository.add(owner_id, values)
        else:
            category = self.get(category_id, owner_id)
            for key, value in values.items():
                setattr(category, key, value)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(409, "Category name already exists") from None
        return category

    def update_status(self, category_id, owner_id, status: str):
        category = self.get(category_id, owner_id)
        category.status = status
        self.db.commit()
        return category

    def delete(self, category_id, owner_id):
        category = self.get(category_id, owner_id)
        category.is_deleted = True
        self.db.commit()
