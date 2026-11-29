import pytest
from conftest import signup
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import password_hash
from app.database.seed import SeedSettings, prompt_missing_seed_passwords, seed_database
from app.modules.blog.blog_entity import Blog
from app.modules.category.category_entity import Category
from app.modules.role.role_entity import Role
from app.modules.user.user_entity import User


def settings():
    return SeedSettings(
        _env_file=None,
        admin_email="seed-admin@example.com",
        user_email="seed-user@example.com",
        admin_password="Admin-test-pass-123",
        user_password="User-test-pass-123",
    )


def test_seed_passwords_are_prompted_without_environment_values():
    settings = SeedSettings(_env_file=None)
    entered_passwords = iter(
        (
            "Prompt-user-pass-123",
            "Prompt-user-pass-123",
        )
    )

    resolved = prompt_missing_seed_passwords(settings, lambda _: next(entered_passwords))

    assert resolved.admin_password.get_secret_value() == "Admin@12345678"
    assert resolved.user_password.get_secret_value() == "Prompt-user-pass-123"


def test_seed_idempotent_and_login(client):
    with Session(client.engine) as db:
        assert seed_database(db, settings()) == 2
        hashes = list(db.scalars(select(User.password).order_by(User.id)))
        db.rollback()
        assert seed_database(db, settings()) == 0
        assert list(db.scalars(select(User.password).order_by(User.id))) == hashes
        assert db.scalar(select(func.count()).select_from(Role)) == 2
        assert db.scalar(select(func.count()).select_from(Category)) == 1
        assert db.scalar(select(func.count()).select_from(Blog)) == 1
        for user in db.scalars(select(User)):
            expected = "admin" if user.email == "seed-admin@example.com" else "user"
            assert user.role.name == expected
            assert password_hash.verify(
                getattr(settings(), expected + "_password").get_secret_value(), user.password
            )
    for kind, email in (("admin", "seed-admin@example.com"), ("user", "seed-user@example.com")):
        result = client.post(
            "/api/auth/login",
            json={"email": email, "password": getattr(settings(), kind + "_password").get_secret_value()},
        )
        assert result.status_code == 200
        headers = {"Authorization": "Bearer " + result.json()["data"]["access_token"]}
        assert client.get("/api/roles", headers=headers).status_code == (200 if kind == "admin" else 403)


def test_registration_default_role_and_seed_collision(client):
    headers, _ = signup(client, "seed-admin@example.com")
    with Session(client.engine) as db:
        user = db.scalar(select(User))
        assert user.role.name == "user"
        original_hash = user.password
        db.rollback()
        with pytest.raises(ValueError, match="different role"):
            seed_database(db, settings())
        assert db.scalar(select(func.count()).select_from(User)) == 1
        assert db.scalar(select(User)).password == original_hash
    assert client.get("/api/roles", headers=headers).status_code == 403


def test_seed_restores_builtin_role_status(client):
    with Session(client.engine) as db:
        user_role = db.scalar(select(Role).where(Role.name == "user"))
        user_role.status = "inactive"
        user_role.is_deleted = True
        db.add(Role(name="admin", status="inactive", is_deleted=True))
        db.commit()

        assert seed_database(db, settings()) == 2

        for role in db.scalars(select(Role)):
            assert role.status == "active"
            assert role.is_deleted is False


def test_built_in_user_role_protected(client):
    with Session(client.engine) as db:
        seed_database(db, settings())
        user_role_id = db.scalar(select(Role.id).where(Role.name == "user"))
    login = client.post(
        "/api/auth/login", json={"email": "seed-admin@example.com", "password": "Admin-test-pass-123"}
    )
    headers = {"Authorization": "Bearer " + login.json()["data"]["access_token"]}
    assert client.delete(f"/api/roles/{user_role_id}", headers=headers).status_code == 404
    assert (
        client.patch(f"/api/roles/{user_role_id}", headers=headers, json={"name": "other"}).status_code == 404
    )
