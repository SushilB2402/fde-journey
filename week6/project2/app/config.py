from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_user: str = "app_user"
    postgres_password: SecretStr  # required, no default
    postgres_db: str = "project2_db"
    postgres_host: str = "localhost"
    postgres_port: int = 5432


settings = Settings()
