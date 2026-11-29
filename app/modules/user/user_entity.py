from datetime import datetime

from sqlalchemy import Boolean, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import (
    Base,
    StatusEnum,
    created_at_column,
    enable_database_updated_at,
    updated_at_column,
)
from app.modules.role.role_entity import Role


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password: Mapped[str] = mapped_column(String(255))
    role_id: Mapped[int | None] = mapped_column(
        ForeignKey("roles.id", name="fk_users_role_id", ondelete="RESTRICT"), nullable=True, index=True
    )
    role: Mapped[Role | None] = relationship(lazy="joined")
    profile_image: Mapped[str | None] = mapped_column(String(512), nullable=True)
    status: Mapped[StatusEnum] = mapped_column(
        Enum(StatusEnum, name="status_enum", native_enum=True),
        default=StatusEnum.active,
        nullable=False,
    )
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = created_at_column()
    updated_at: Mapped[datetime] = updated_at_column()


enable_database_updated_at(User.__table__)
