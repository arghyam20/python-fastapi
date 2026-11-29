from conftest import signup
from sqlalchemy.orm import Session

from app.modules.role.role_entity import Role
from app.modules.user.user_entity import User


def admin_account(client):
    headers, _ = signup(client, "admin@example.com")
    with Session(client.engine) as db:
        role = Role(name="admin", description="Administrator")
        db.add(role)
        db.get(User, 1).role = role
        db.commit()
        return headers, role.id


def test_roles_listing_permissions(client):
    assert client.get("/api/roles").status_code == 401
    headers, _ = signup(client)
    assert client.get("/api/roles", headers=headers).status_code == 403


def test_role_listing_only(client):
    headers, _ = admin_account(client)
    response = client.get("/api/roles", headers=headers)
    assert response.status_code == 200
    res_data = response.json()
    assert res_data["success"] is True
    assert {role["name"] for role in res_data["data"]} == {"user", "admin"}
    assert len(client.get("/api/roles?limit=1", headers=headers).json()["data"]) == 1
    assert client.get("/api/roles?offset=2", headers=headers).json()["data"] == []
    assert client.get("/api/roles?limit=101", headers=headers).status_code == 422
    paths = client.get("/openapi.json").json()["paths"]
    assert {path for path in paths if path.startswith("/api/roles")} == {"/api/roles"}
    assert set(paths["/api/roles"]) == {"get"}
    assert client.post("/api/roles", headers=headers, json={"name": "editor"}).status_code == 405
    for method in ("get", "patch", "delete"):
        assert client.request(method, "/api/roles/1", headers=headers).status_code == 404
    assert client.put("/api/roles/users/1", headers=headers, json={"role_id": 1}).status_code == 404
