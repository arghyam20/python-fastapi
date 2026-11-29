from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.core.security import password_hash
from app.database.base import utcnow
from app.helpers.file_upload import validate_upload_path
from app.modules.auth.auth_entity import RefreshToken
from app.modules.role.role_entity import Role
from app.modules.user.user_repository import UserRepository


class UserService:
    def __init__(self, db):
        self.db = db
        self.repository = UserRepository(db)

    def register(self, data):
        role = self.db.scalar(select(Role).where(Role.name == "user"))
        if role is None:
            raise HTTPException(503, "Default user role missing; run database migrations")
        try:
            user = self.repository.add(
                name=data.name,
                email=data.email,
                password=password_hash.hash(data.password),
                role_id=role.id,
                status="active",
                is_deleted=False,
            )
            self.db.commit()
            return user
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(409, "Email already registered") from None

    def update(self, user, data):
        values = data.model_dump(exclude_unset=True)
        if values.get("profile_image") is not None:
            validate_upload_path(values["profile_image"])
        for key, value in values.items():
            setattr(user, key, value)
        self.db.commit()
        return user

    def get(self, user_id):
        user = self.repository.get(user_id)
        if user is None:
            raise HTTPException(404, "User not found")
        return user

    def resolve_role(self, role_id):
        role = (
            self.db.get(Role, role_id)
            if role_id is not None
            else self.db.scalar(select(Role).where(Role.name == "user"))
        )
        if role is None:
            raise HTTPException(422, "Role not found")
        if role.name == "admin":
            raise HTTPException(403, "Manage admin membership with the server command")
        return role

    def create(self, data):
        role = self.resolve_role(data.role_id)
        if data.profile_image is not None:
            validate_upload_path(data.profile_image)
        try:
            user = self.repository.add(
                name=data.name,
                email=data.email,
                password=password_hash.hash(data.password),
                role_id=role.id,
                status=data.status,
                is_deleted=False,
                profile_image=data.profile_image,
            )
            self.db.commit()
            return user
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(409, "Email already registered") from None

    def admin_update(self, user_id, data):
        user = self.get(user_id)
        values = data.model_dump(exclude_unset=True)
        if (
            user.role
            and user.role.name == "admin"
            and ("role_id" in values or values.get("status") == "inactive")
        ):
            raise HTTPException(403, "Admin accounts cannot be demoted or deactivated through the API")
        if "role_id" in values:
            values["role_id"] = self.resolve_role(values["role_id"]).id
        if values.get("profile_image") is not None:
            validate_upload_path(values["profile_image"])
        password_changed = "password" in values
        if password_changed:
            values["password"] = password_hash.hash(values.pop("password"))
        for key, value in values.items():
            setattr(user, key, value)
        try:
            if password_changed or values.get("status") == "inactive":
                self.db.execute(
                    update(RefreshToken)
                    .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
                    .values(revoked_at=utcnow())
                )
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(409, "Email already registered") from None
        return user

    def update_status(self, user_id: int, status: str):
        user = self.get(user_id)
        if user.role and user.role.name == "admin" and status == "inactive":
            raise HTTPException(403, "Admin accounts cannot be deactivated through the API")
        user.status = status
        if status == "inactive":
            self.db.execute(
                update(RefreshToken)
                .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
                .values(revoked_at=utcnow())
            )
        self.db.commit()
        return user

    def delete(self, user_id):
        user = self.get(user_id)
        if user.role and user.role.name == "admin":
            raise HTTPException(403, "Admin accounts cannot be deleted through the API")
        user.is_deleted = True
        self.db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=utcnow())
        )
        self.db.commit()
