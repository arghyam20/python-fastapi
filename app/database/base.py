from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import DDL, DateTime, event, func
from sqlalchemy.orm import DeclarativeBase, mapped_column
from sqlalchemy.schema import FetchedValue


class StatusEnum(str, Enum):
    active = "active"
    inactive = "inactive"


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


def enable_database_updated_at(table):
    trigger_name = f"trg_{table.name}_updated_at"
    trigger = DDL(f"""
        CREATE TRIGGER {trigger_name}
        AFTER UPDATE ON {table.name}
        FOR EACH ROW
        WHEN NEW.updated_at = OLD.updated_at
        BEGIN
            UPDATE {table.name}
            SET updated_at = STRFTIME('%%Y-%%m-%%d %%H:%%M:%%f', 'now')
            WHERE id = NEW.id;
        END
    """).execute_if(dialect="sqlite")
    event.listen(table, "after_create", trigger)


def updated_at_column():
    return mapped_column(
        DateTime,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.current_timestamp(),
        server_onupdate=FetchedValue(),
    )


def created_at_column():
    return mapped_column(
        DateTime,
        default=utcnow,
        server_default=func.current_timestamp(),
        nullable=False,
    )
