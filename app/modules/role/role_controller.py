from fastapi import APIRouter, Depends, Query

from app.core.dependencies import Db, require_admin
from app.core.response import ApiResponse, api_response
from app.modules.role.role_dto import RoleResponse
from app.modules.role.role_service import RoleService

router = APIRouter(prefix="/roles", tags=["Roles"], dependencies=[Depends(require_admin)])


@router.get("", response_model=ApiResponse[list[RoleResponse]])
def list_roles(db: Db, offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100)):
    roles = RoleService(db).list(offset, limit)
    return api_response(roles, message="Roles retrieved successfully", code=200)
