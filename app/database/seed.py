"""Seed built-in roles and initial accounts: python -m app.database.seed."""

from getpass import getpass

from pydantic import EmailStr, Field, SecretStr, ValidationError, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import ROOT
from app.core.security import password_hash
from app.database.session import get_engine
from app.modules.blog.blog_entity import Blog
from app.modules.category.category_entity import Category
from app.modules.role.role_entity import Role
from app.modules.user.user_entity import User


class SeedSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", env_prefix="SEED_", extra="ignore")
    admin_name: str = Field(default="Administrator", min_length=1, max_length=100)
    admin_email: EmailStr = "admin@example.com"
    admin_password: SecretStr = Field(default=SecretStr("Admin@12345678"), min_length=12, max_length=128)
    user_name: str = Field(default="Demo User", min_length=1, max_length=100)
    user_email: EmailStr = "user@example.com"
    user_password: SecretStr | None = Field(default=None, min_length=12, max_length=128)

    @model_validator(mode="after")
    def distinct_emails(self):
        if self.admin_email.lower() == self.user_email.lower():
            raise ValueError("Seed admin and user emails must differ")
        return self


def seed_roles(db):
    roles = {}
    for name, description in (("admin", "Role administrator"), ("user", "Regular user")):
        role = db.scalar(select(Role).where(Role.name == name))
        if role is None:
            role = Role(name=name, description=description, status="active", is_deleted=False)
            db.add(role)
            db.flush()
        elif role.status != "active" or role.is_deleted:
            role.status = "active"
            role.is_deleted = False
        roles[name] = role
    return roles


def seed_database(db, settings):
    """Own one transaction; create or update seed account passwords."""
    if settings.admin_password is None or settings.user_password is None:
        raise ValueError("Seed passwords must be supplied before seeding")
    with db.begin():
        roles = seed_roles(db)
        created = 0
        for kind in ("admin", "user"):
            email = str(getattr(settings, f"{kind}_email")).lower()
            password_plain = getattr(settings, f"{kind}_password").get_secret_value()
            existing = db.scalar(select(User).where(User.email == email))
            if existing:
                if existing.role_id != roles[kind].id or existing.status != "active" or existing.is_deleted:
                    raise ValueError(
                        f"Existing {kind} seed account has a different role or is inactive; resolve manually"
                    )
                if not password_hash.verify(password_plain, existing.password):
                    existing.password = password_hash.hash(password_plain)
                continue
            db.add(
                User(
                    name=getattr(settings, f"{kind}_name"),
                    email=email,
                    password=password_hash.hash(password_plain),
                    status="active",
                    is_deleted=False,
                    role=roles[kind],
                )
            )
            created += 1
        admin = db.scalar(
            select(User).where(
                User.email == str(settings.admin_email).lower(),
                User.is_deleted.is_(False),
            )
        )
        if admin is not None:
            category = db.scalar(
                select(Category).where(
                    Category.owner_id == admin.id,
                    Category.name == "News",
                    Category.is_deleted.is_(False),
                )
            )
            if category is None:
                category = Category(
                    owner_id=admin.id,
                    name="News",
                    description="News and announcements",
                    status="active",
                    is_deleted=False,
                )
                db.add(category)
                db.flush()
            if db.scalar(select(Blog).where(Blog.slug == "welcome-to-fastapi")) is None:
                db.add(
                    Blog(
                        title="Welcome to FastAPI",
                        slug="welcome-to-fastapi",
                        excerpt="A seeded example blog post.",
                        content="Welcome to the FastAPI modular blog module.",
                        category_id=category.id,
                        author_id=admin.id,
                        status="active",
                        is_deleted=False,
                        published_at=None,
                    )
                )
    return created


def prompt_seed_password(label, password_reader=None) -> SecretStr:
    read_password = password_reader or getpass
    while True:
        password = read_password(f"Enter {label} seed password (12–128 characters): ")
        if not 12 <= len(password) <= 128:
            print("Password must be 12–128 characters.")
            continue
        confirmation = read_password(f"Confirm {label} seed password: ")
        if password != confirmation:
            print("Passwords do not match.")
            continue
        return SecretStr(password)


def prompt_missing_seed_passwords(settings, password_reader=None):
    updates = {}
    for kind in ("admin", "user"):
        if getattr(settings, f"{kind}_password") is None:
            updates[f"{kind}_password"] = prompt_seed_password(kind, password_reader)
    return settings.model_copy(update=updates)


def main():
    try:
        settings = SeedSettings()
    except ValidationError:
        raise SystemExit(
            "Invalid seed settings: SEED_ADMIN_EMAIL and SEED_USER_EMAIL must be valid and distinct."
        ) from None
    settings = prompt_missing_seed_passwords(settings)
    try:
        with Session(get_engine()) as db:
            created = seed_database(db, settings)
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    except SQLAlchemyError:
        raise SystemExit(
            "Seeding failed. Check MySQL credentials and run alembic upgrade head first. No account changes committed."
        ) from None
    print(f"Seed complete: {created} accounts created; existing accounts updated.")


if __name__ == "__main__":
    main()
