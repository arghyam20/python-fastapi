import shutil
from datetime import timedelta
from io import BytesIO
from pathlib import Path

import pytest
from conftest import signup
from fastapi import HTTPException, UploadFile
from sqlalchemy import inspect, select, text
from sqlalchemy.orm import Session
from starlette.datastructures import Headers

from app.core.security import encode_token
from app.helpers.file_upload import save_upload
from app.modules.auth.auth_entity import RefreshToken


def test_auth_rotation_and_logout(client):
    headers, tokens = signup(client)
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    assert (
        client.get("/api/auth/me", headers={"Authorization": "Bearer " + tokens["refresh_token"]}).status_code
        == 401
    )
    assert (
        client.post("/api/auth/login", json={"email": "one@example.com", "password": "wrong"}).status_code
        == 401
    )
    refreshed = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    assert refreshed.json()["data"]["refresh_token"] != tokens["refresh_token"]
    assert (
        client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401
    )
    fresh = {"refresh_token": refreshed.json()["data"]["refresh_token"]}
    logout_res = client.post("/api/auth/logout", json=fresh)
    assert logout_res.status_code == 200
    assert logout_res.json()["success"] is True
    assert client.post("/api/auth/refresh", json=fresh).status_code == 401
    with Session(client.engine) as db:
        rows = db.scalars(select(RefreshToken)).all()
        assert len(rows) == 2
        assert all(len(row.token_hash) == 64 and row.revoked_at for row in rows)
        assert all(row.is_deleted is False for row in rows)
        assert "created_at" not in {column["name"] for column in inspect(client.engine).get_columns("refresh_tokens")}


def test_invalid_tokens_and_registration(client):
    signup(client)
    assert (
        client.post(
            "/api/auth/register",
            json={"name": "Again", "email": "ONE@example.com", "password": "test-pass-123"},
        ).status_code
        == 409
    )
    for token in ("bad", encode_token(1, "access", timedelta(seconds=-10))):
        assert client.get("/api/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 401
    assert client.post("/api/auth/refresh", json={"refresh_token": "bad"}).status_code == 401


def test_category_crud_and_ownership(client):
    headers, _ = signup(client)
    other, _ = signup(client, "other@example.com")
    created = client.post("/api/categories", headers=headers, json={"name": "Books"})
    assert created.status_code == 201
    cat_data = created.json()
    assert cat_data["success"] is True
    url = "/api/categories/" + str(cat_data["data"]["id"])
    assert client.get(url, headers=other).status_code == 404
    assert client.patch(url, headers=other, json={"name": "Stolen"}).status_code == 404
    assert client.delete(url, headers=other).status_code == 404
    assert client.get("/api/categories", headers=other).json()["data"] == []
    assert client.post("/api/categories", headers=headers, json={"name": "Books"}).status_code == 409
    assert client.patch(url, headers=headers, json={"name": None}).status_code == 422
    assert client.patch(url, headers=headers, json={"name": "Music"}).json()["data"]["name"] == "Music"
    status_url = url + "/status"
    status_res = client.patch(status_url, headers=headers, json={"status": "inactive"})
    assert status_res.status_code == 200
    assert status_res.json()["data"]["status"] == "inactive"
    del_res = client.delete(url, headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["success"] is True
    assert client.get(url, headers=headers).status_code == 404


def test_upload_persistence_and_category_path(client):
    headers, _ = signup(client)
    content = b"%PDF-1.7\nexample"
    path = save_test_file("category-images", "test.pdf", content, "application/pdf")
    assert path.startswith("/uploads/category-images/")
    assert client.get(path).content == content
    assert "uploads" not in inspect(client.engine).get_table_names()
    category = client.post("/api/categories", headers=headers, json={"name": "Documents", "image": path})
    assert category.status_code == 201
    assert category.json()["data"]["image"] == path
    other, _ = signup(client, "other@example.com")
    assert (
        client.post("/api/categories", headers=other, json={"name": "Other", "image": path}).status_code
        == 201
    )
    assert (
        client.post(
            "/api/categories", headers=headers, json={"name": "Bad", "image": "/uploads/missing.png"}
        ).status_code
        == 422
    )


def test_upload_validation_and_cleanup(client, monkeypatch):
    from app.core.config import get_settings

    for folder, name, content, mime, status in [
        ("bad.folder", "a.pdf", b"%PDF-1.7", "application/pdf", 422),
        ("safe", "a.html", b"<script>", "text/html", 415),
        ("safe", "a.png", b"fake", "image/png", 415),
        ("safe", "a.pdf", b"", "application/pdf", 422),
    ]:
        with pytest.raises(HTTPException) as exc:
            save_test_file(folder, name, content, mime)
        assert exc.value.status_code == status
    monkeypatch.setattr(get_settings(), "max_upload_bytes", 10)
    with pytest.raises(HTTPException) as exc:
        save_test_file("safe", "a.pdf", b"%PDF-" + b"x" * 20, "application/pdf")
    assert exc.value.status_code == 413
    assert list(get_settings().upload_dir.rglob("*.*")) == []


def test_profile_update(client):
    headers, _ = signup(client)
    assert (
        client.patch("/api/auth/me", headers=headers, json={"name": "Updated"}).json()["data"]["name"]
        == "Updated"
    )
    assert client.patch("/api/auth/me", headers=headers, json={"status": "inactive"}).status_code == 422


def test_profile_image_update_and_clear(client):
    headers, _ = signup(client)
    path = save_test_file("user", "photo.png", b"\x89PNG\r\n\x1a\nexample", "image/png")
    result = client.patch("/api/auth/me", headers=headers, json={"profile_image": path})
    assert result.status_code == 200
    assert result.json()["data"]["profile_image"] == path
    assert result.json()["data"]["name"] == "Test"
    assert client.get("/api/auth/me", headers=headers).json()["data"]["profile_image"] == path
    assert (
        client.patch("/api/auth/me", headers=headers, json={"name": "Updated"}).json()["data"][
            "profile_image"
        ]
        == path
    )
    for invalid in ("/uploads/missing.png", "../../.env", ""):
        assert (
            client.patch("/api/auth/me", headers=headers, json={"profile_image": invalid}).status_code == 422
        )
    assert client.patch("/api/auth/me", headers=headers, json={"name": None}).status_code == 422
    result = client.patch("/api/auth/me", headers=headers, json={"profile_image": None})
    assert result.status_code == 200
    assert result.json()["data"]["profile_image"] is None


def test_profile_form_data_upload(client):
    headers, _ = signup(client, "formuser@example.com")
    content = b"\x89PNG\r\n\x1a\nformexample"
    res = client.patch(
        "/api/auth/me",
        headers=headers,
        data={"name": "Form Upload Name"},
        files={"profile_image": ("avatar.png", content, "image/png")},
    )
    assert res.status_code == 200
    res_data = res.json()["data"]
    assert res_data["name"] == "Form Upload Name"
    assert res_data["profile_image"].startswith("/uploads/user/")
    assert client.get(res_data["profile_image"]).content == content


def test_category_parent_and_blog_crud(client):
    headers, _ = signup(client)
    parent = client.post(
        "/api/categories",
        headers=headers,
        json={"name": "Technology", "status": "active"},
    )
    assert parent.status_code == 201
    parent_id = parent.json()["data"]["id"]

    child = client.post(
        "/api/categories",
        headers=headers,
        json={"name": "Software", "parent_id": parent_id},
    )
    assert child.status_code == 201
    assert child.json()["data"]["parent_id"] == parent_id

    grandchild = client.post(
        "/api/categories",
        headers=headers,
        json={"name": "Python", "parent_id": child.json()["data"]["id"]},
    )
    assert grandchild.status_code == 422

    blog = client.post(
        "/api/blogs",
        headers=headers,
        json={
            "title": "FastAPI Guide",
            "slug": "fastapi-guide",
            "excerpt": "A concise guide",
            "content": "FastAPI is a modern framework.",
            "category_id": child.json()["data"]["id"],
            "status": "active",
        },
    )
    assert blog.status_code == 201
    blog_data = blog.json()["data"]
    assert blog_data["slug"] == "fastapi-guide"
    assert blog_data["author_id"] == 1

    assert client.get("/api/blogs").status_code == 200
    assert client.get(f"/api/blogs/{blog_data['id']}").json()["data"]["title"] == "FastAPI Guide"
    assert client.patch(
        f"/api/blogs/{blog_data['id']}",
        headers=headers,
        json={"title": "Updated FastAPI Guide", "status": "inactive"},
    ).status_code == 200
    assert client.delete(f"/api/blogs/{blog_data['id']}", headers=headers).status_code == 200


def test_updated_at_refreshes_on_direct_database_updates(client):
    headers, _ = signup(client, "timestamps@example.com")
    category = client.post(
        "/api/categories",
        headers=headers,
        json={"name": "Timestamp category"},
    ).json()["data"]
    blog = client.post(
        "/api/blogs",
        headers=headers,
        json={
            "title": "Timestamp post",
            "slug": "timestamp-post",
            "content": "Timestamp test",
            "category_id": category["id"],
        },
    ).json()["data"]

    old_timestamp = "2000-01-01 00:00:00"
    updates = [
        ("users", "name", "id = 1"),
        ("roles", "description", "name = 'user'"),
        ("categories", "name", f"id = {category['id']}"),
        ("blogs", "title", f"id = {blog['id']}"),
    ]
    with Session(client.engine) as db:
        for table, _, where in updates:
            db.execute(text(f"UPDATE {table} SET updated_at = :old WHERE {where}"), {"old": old_timestamp})
        db.commit()
        for table, field, where in updates:
            db.execute(text(f"UPDATE {table} SET {field} = {field} WHERE {where}"))
        db.commit()
        timestamps = [
            db.scalar(text(f"SELECT updated_at FROM {table} WHERE {where}"))
            for table, _, where in updates
        ]
    assert all(str(timestamp) > old_timestamp for timestamp in timestamps)


def test_created_at_uses_database_defaults(client):
    signup(client, "created-at-owner@example.com")
    with Session(client.engine) as db:
        user_id = db.execute(
            text("""
                INSERT INTO users (name, email, password, status, is_deleted)
                VALUES ('Database user', 'database-user@example.com', 'hash', 'active', 0)
            """)
        ).lastrowid
        role_id = db.execute(
            text("""
                INSERT INTO roles (name, status, is_deleted)
                VALUES ('database-created-role', 'active', 0)
            """)
        ).lastrowid
        category_id = db.execute(
            text("""
                INSERT INTO categories (owner_id, name, status, is_deleted)
                VALUES (:user_id, 'Database category', 'active', 0)
            """),
            {"user_id": user_id},
        ).lastrowid
        blog_id = db.execute(
            text("""
                INSERT INTO blogs (title, slug, content, author_id, status, is_deleted)
                VALUES ('Database blog', 'database-created-blog', 'content', :user_id, 'active', 0)
            """),
            {"user_id": user_id},
        ).lastrowid
        created_at_values = [
            db.scalar(text("SELECT created_at FROM users WHERE id = :id"), {"id": user_id}),
            db.scalar(text("SELECT created_at FROM roles WHERE id = :id"), {"id": role_id}),
            db.scalar(text("SELECT created_at FROM categories WHERE id = :id"), {"id": category_id}),
            db.scalar(text("SELECT created_at FROM blogs WHERE id = :id"), {"id": blog_id}),
        ]
    assert all(value is not None for value in created_at_values)


def test_category_image_rename_and_clear(client):
    headers, _ = signup(client)
    assert (
        client.post("/api/categories", headers=headers, json={"name": "Old", "image_path": None}).status_code
        == 422
    )
    path = save_test_file("categories", "photo.png", b"\x89PNG\r\n\x1a\nexample", "image/png")
    category = client.post("/api/categories", headers=headers, json={"name": "New", "image": path}).json()[
        "data"
    ]
    assert category["image"] == path
    assert "image_path" not in category
    url = f"/api/categories/{category['id']}"
    assert client.get(url, headers=headers).json()["data"]["image"] == path
    assert client.patch(url, headers=headers, json={"image": None}).json()["data"]["image"] is None


def test_category_form_data_create_and_update(client):
    headers, _ = signup(client, "category_form_user@example.com")
    content = b"\x89PNG\r\n\x1a\ncategory_image_content"
    # Create with form-data
    res = client.post(
        "/api/categories",
        headers=headers,
        data={"name": "Form Category", "description": "Form Description", "status": "active"},
        files={"image": ("category.png", content, "image/png")},
    )
    assert res.status_code == 201
    cat_data = res.json()["data"]
    assert cat_data["name"] == "Form Category"
    assert cat_data["description"] == "Form Description"
    assert cat_data["status"] == "active"
    assert cat_data["image"].startswith("/uploads/category-images/")
    assert client.get(cat_data["image"]).content == content

    cat_id = cat_data["id"]

    # Update with new file via form-data
    new_content = b"\x89PNG\r\n\x1a\nnew_category_image_content"
    update_res = client.patch(
        f"/api/categories/{cat_id}",
        headers=headers,
        data={"name": "Updated Form Category"},
        files={"image": ("new_cat.png", new_content, "image/png")},
    )
    assert update_res.status_code == 200
    updated_data = update_res.json()["data"]
    assert updated_data["name"] == "Updated Form Category"
    assert updated_data["image"].startswith("/uploads/category-images/")
    assert updated_data["image"] != cat_data["image"]
    assert client.get(updated_data["image"]).content == new_content

    # Clear image via form-data
    clear_res = client.patch(
        f"/api/categories/{cat_id}",
        headers=headers,
        data={"image": ""},
    )
    assert clear_res.status_code == 200
    assert clear_res.json()["data"]["image"] is None


def save_test_file(folder, name, content, mime):
    file = UploadFile(filename=name, file=BytesIO(content), headers=Headers({"content-type": mime}))
    return save_upload(file, folder)[1]


def test_upload_api_removed(client):
    assert not any(path.startswith("/api/upload") for path in client.get("/openapi.json").json()["paths"])
    assert client.post("/api/upload").status_code == 404
    assert client.post("/api/uploads/categories").status_code == 404


def test_openapi_contains_no_examples(client):
    openapi = client.get("/openapi.json").json()

    def find_example_keys(value):
        if isinstance(value, dict):
            assert "example" not in value
            assert "examples" not in value
            for child in value.values():
                find_example_keys(child)
        elif isinstance(value, list):
            for child in value:
                find_example_keys(child)

    find_example_keys(openapi)


def test_public_and_root_static_files(client):
    from app.core.config import get_settings

    source_upload_dir = Path(__file__).resolve().parents[1] / "public" / "uploads"
    if source_upload_dir.is_dir():
        shutil.copytree(source_upload_dir, get_settings().upload_dir, dirs_exist_ok=True)

    res_redirect = client.get("/public/1.jpg", follow_redirects=False)
    assert res_redirect.status_code == 307
    assert res_redirect.headers["location"] == "/1.jpg"

    res_followed = client.get("/public/1.jpg", follow_redirects=True)
    assert res_followed.status_code == 200

    assert client.get("/1.jpg").status_code == 200

    upload_redirect = client.get(
        "/public/uploads/user/c01ab5a71b94455799506e3c766c99f1.jpg", follow_redirects=False
    )
    assert upload_redirect.status_code == 307
    assert upload_redirect.headers["location"] == "/uploads/user/c01ab5a71b94455799506e3c766c99f1.jpg"

    upload_followed = client.get(
        "/public/uploads/user/c01ab5a71b94455799506e3c766c99f1.jpg", follow_redirects=True
    )
    assert upload_followed.status_code == 200

    assert client.get("/uploads/user/c01ab5a71b94455799506e3c766c99f1.jpg").status_code == 200
    assert client.get("/nonexistent_static_file.jpg").status_code == 404
