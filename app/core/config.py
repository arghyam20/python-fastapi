from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    app_name: str = "Modular FastAPI"
    app_port: int = Field(default=1000, ge=1, le=65535)
    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "root"
    db_password: SecretStr = SecretStr("")
    db_name: str = "fastapi_db"
    jwt_secret: SecretStr
    access_token_minutes: int = Field(default=15, gt=0)
    refresh_token_days: int = Field(default=7, gt=0)
    public_dir: Path = ROOT / "public"
    upload_dir: Path = ROOT / "public" / "uploads"
    max_upload_bytes: int = Field(default=5 * 1024 * 1024, gt=0)
    cors_origins: list[str] = ["http://localhost:3000"]

    @field_validator("jwt_secret")
    @classmethod
    def strong_secret(cls, value):
        if len(value.get_secret_value()) < 32 or value.get_secret_value().startswith("replace-with"):
            raise ValueError("Set JWT_SECRET to a random secret of at least 32 characters")
        return value

    @field_validator("public_dir")
    @classmethod
    def absolute_public_dir(cls, value):
        return value if value.is_absolute() else ROOT / value

    @field_validator("upload_dir")
    @classmethod
    def absolute_upload_dir(cls, value):
        resolved = value if value.is_absolute() else ROOT / value
        if resolved == ROOT / "uploads":
            return ROOT / "public" / "uploads"
        return resolved

    @property
    def database_url(self):
        return URL.create(
            "mysql+pymysql",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
            query={"charset": "utf8mb4"},
        )


@lru_cache
def get_settings():
    return Settings()
