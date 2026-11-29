from conftest import signup
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.role.role_entity import Role
from app.modules.user.user_entity import User


def admin(client):
    headers, _ = signup(client, "admin@example.com")
    with Session(client.engine) as db:
        db.get(User, 1).role = Role(name="admin")
        db.commit()
    return headers


def test_user_crud_permissions(client):
    assert client.get("/api/users").status_code == 401
    headers, _ = signup(client)
    for method, url, data in [
        ("GET", "/api/users", None),
        ("GET", "/api/users/1", None),
        ("POST", "/api/users", {"name": "X", "email": "x@example.com", "password": "password123"}),
        ("PATCH", "/api/users/1", {"status": "inactive"}),
        ("DELETE", "/api/users/1", None),
    ]:
        assert client.request(method, url, headers=headers, json=data).status_code == 403
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    assert client.patch("/api/auth/me", headers=headers, json={"role_id": 1}).status_code == 422
    paths = client.get("/openapi.json").json()["paths"]
    assert "/api/users/me" not in paths
    assert "patch" in paths["/api/auth/me"]


def test_admin_user_crud(client):
    headers = admin(client)
    payload = {"name": "Member", "email": "MEMBER@example.com", "password": "member-pass-123"}
    created = client.post("/api/users", headers=headers, json=payload)
    assert created.status_code == 201
    res_data = created.json()
    assert res_data["success"] is True
    user = res_data["data"]
    assert user["email"] == "member@example.com"
    assert "password" not in user
    url = f"/api/users/{user['id']}"
    assert client.get(url, headers=headers).status_code == 200
    assert client.post("/api/users", headers=headers, json=payload).status_code == 409
    assert (
        len(client.get("/api/users", headers=headers, params={"role_id": user["role_id"]}).json()["data"])
        == 1
    )
    assert client.patch(url, headers=headers, json={"email": "admin@example.com"}).status_code == 409
    assert client.patch(url, headers=headers, json={"name": None}).status_code == 422
    assert client.patch(url, headers=headers, json={"role_id": 999}).status_code == 422
    with Session(client.engine) as db:
        admin_role_id = db.scalar(select(Role.id).where(Role.name == "admin"))
    assert client.patch(url, headers=headers, json={"role_id": admin_role_id}).status_code == 403
    assert client.delete("/api/users/1", headers=headers).status_code == 403
    assert client.patch("/api/users/1", headers=headers, json={"status": "inactive"}).status_code == 403
    tokens = client.post(
        "/api/auth/login", json={"email": "member@example.com", "password": "member-pass-123"}
    ).json()["data"]
    assert (
        client.patch(
            url, headers=headers, json={"password": "updated-pass-123", "name": "Updated"}
        ).status_code
        == 200
    )
    assert (
        client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).status_code == 401
    )
    tokens = client.post(
        "/api/auth/login", json={"email": "member@example.com", "password": "updated-pass-123"}
    ).json()["data"]
    assert client.patch(url, headers=headers, json={"status": "inactive"}).status_code == 200
    member_headers = {"Authorization": "Bearer " + tokens["access_token"]}
    assert client.get("/api/auth/me", headers=member_headers).status_code == 401
    assert client.patch(url, headers=headers, json={"status": "active"}).status_code == 200
    category = client.post("/api/categories", headers=member_headers, json={"name": "Owned"})
    assert category.status_code == 201
    del_res = client.delete(url, headers=headers)
    assert del_res.status_code == 200
    assert del_res.json()["success"] is True
    assert client.get(url, headers=headers).status_code == 404
    assert client.get("/api/auth/me", headers=member_headers).status_code == 401


def test_user_status_endpoint(client):
    headers = admin(client)
    payload = {"name": "StatusUser", "email": "status-endpoint@example.com", "password": "password123"}
    created = client.post("/api/users", headers=headers, json=payload).json()["data"]
    status_url = f"/api/users/{created['id']}/status"
    res = client.patch(status_url, headers=headers, json={"status": "inactive"})
    assert res.status_code == 200
    assert res.json()["data"]["status"] == "inactive"
    res2 = client.patch(status_url, headers=headers, json={"status": "active"})
    assert res2.status_code == 200
    assert res2.json()["data"]["status"] == "active"
    assert client.patch(status_url, headers=headers, json={"status": "unknown"}).status_code == 422
