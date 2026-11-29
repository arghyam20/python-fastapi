from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_token, unauthorized
from app.database.session import get_db
from app.modules.user.user_entity import User

Db = Annotated[Session, Depends(get_db)]
http_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    db: Db,
    auth: Annotated[HTTPAuthorizationCredentials | None, Depends(http_bearer)],
):
    if auth is None or not auth.credentials:
        raise unauthorized()
    token = auth.credentials
    claims = decode_token(token, "access")
    user = db.get(User, int(claims["sub"]))
    if user is None or user.status != "active" or user.is_deleted:
        raise unauthorized()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser):
    if user.role is None or user.role.name != "admin":
        raise HTTPException(403, "Admin role required")
    return user
