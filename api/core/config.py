"""Centralized configuration via pydantic-settings."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_user: str = "urban"
    postgres_password: str = "urban"
    postgres_db: str = "urbantwin"
    postgres_host: str = "db"
    postgres_port: int = 5432

    pilot_place: str = "Lozenets, Sofia, Bulgaria"
    pilot_year: int = 2024

    price_eur_per_kwh: float = 0.12
    emission_factor_kg_per_kwh: float = 0.42

    admin_token: str = "change-me"

    api_host: str = "0.0.0.0"
    api_port: int = 8000

    @property
    def db_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()
