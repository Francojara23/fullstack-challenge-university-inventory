from pathlib import Path
from typing import Self

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL, make_url

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        extra="ignore",
    )

    ROOT_PATH: str = ""

    DATABASE_URL: SecretStr | None = None

    POSTGRES_USER: str | None = None
    POSTGRES_PASSWORD: str | None = None
    POSTGRES_HOST: str | None = None
    POSTGRES_PORT: int | None = None
    POSTGRES_DB: str | None = None

    ADMIN_API_KEY: SecretStr = SecretStr("")

    @model_validator(mode="after")
    def validate_database_config(self) -> Self:
        if self.DATABASE_URL is None and any(
            value is None
            for value in (
                self.POSTGRES_USER,
                self.POSTGRES_PASSWORD,
                self.POSTGRES_HOST,
                self.POSTGRES_PORT,
                self.POSTGRES_DB,
            )
        ):
            raise ValueError("Incomplete database configuration")

        return self

    @property
    def database_url(self) -> URL:
        if self.DATABASE_URL is not None:
            return (
                make_url(self.DATABASE_URL.get_secret_value())
                .set(drivername="postgresql+psycopg")
                .update_query_dict({"sslmode": "require"})
            )

        return URL.create(
            drivername="postgresql+psycopg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        )


settings = Settings()  # type: ignore[call-arg]