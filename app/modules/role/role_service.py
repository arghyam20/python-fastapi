from app.modules.role.role_repository import RoleRepository


class RoleService:
    def __init__(self, db):
        self.repository = RoleRepository(db)

    def list(self, offset, limit):
        return self.repository.list(offset, limit)
