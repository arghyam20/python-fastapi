"""Promote an existing active user: python -m app.modules.role.promote_admin EMAIL."""

import argparse

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_engine
from app.modules.role.role_entity import Role
from app.modules.user.user_entity import User


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email")
    args = parser.parse_args()
    with Session(get_engine()) as db:
        user = db.scalar(
            select(User).where(
                User.email == args.email.strip().lower(),
                User.is_deleted.is_(False),
            )
        )
        if user is None or user.status != "active":
            parser.exit(1, "Active user not found. Register the account first.\n")
        role = db.scalar(select(Role).where(Role.name == "admin"))
        if role is None:
            parser.exit(1, "Admin role missing. Run alembic upgrade head first.\n")
        user.role = role
        db.commit()
    print("Admin role assigned.")


if __name__ == "__main__":
    main()
