from fastapi import APIRouter, Depends, Query

from app.core.dependencies import Db, require_admin
from app.core.response import ApiResponse, api_response
from app.modules.user.user_dto import (
    AdminUpdateUserDto,
    CreateUserDto,
    UpdateUserStatusDto,
    UserResponse,
)
from app.modules.user.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"], dependencies=[Depends(require_admin)])


@router.get("", response_model=ApiResponse[list[UserResponse]])
def list_users(
    db: Db,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    role_id: int | None = Query(None, gt=0),
):
    users = UserService(db).repository.list(offset, limit, role_id)
    return api_response(users, message="Users retrieved successfully", code=200)


@router.post("", response_model=ApiResponse[UserResponse], status_code=201)
def create_user(data: CreateUserDto, db: Db):
    user = UserService(db).create(data)
    return api_response(user, message="User created successfully", code=201)


@router.get("/{user_id}", response_model=ApiResponse[UserResponse])
def get_user(user_id: int, db: Db):
    user = UserService(db).get(user_id)
    return api_response(user, message="User retrieved successfully", code=200)


@router.patch("/{user_id}", response_model=ApiResponse[UserResponse])
def update_user(user_id: int, data: AdminUpdateUserDto, db: Db):
    user = UserService(db).admin_update(user_id, data)
    return api_response(user, message="User updated successfully", code=200)


@router.patch("/{user_id}/status", response_model=ApiResponse[UserResponse])
def update_user_status(user_id: int, data: UpdateUserStatusDto, db: Db):
    user = UserService(db).update_status(user_id, data.status)
    return api_response(user, message="User status updated successfully", code=200)


@router.delete("/{user_id}", response_model=ApiResponse[None])
def delete_user(user_id: int, db: Db):
    UserService(db).delete(user_id)
    return api_response(None, message="User deleted successfully", code=200)
