from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration settings."""

    # Database configuration
    database_url: str = "postgresql+psycopg2://postgres:Rana%40fission@localhost:5432/gym"

    # Enrollment processing configuration
    enable_strict_idempotency_check: bool = False
    studio_sync_window: float = 0.0
    enable_graceful_degradation: bool = False

    # Roster configuration
    roster_lock_timeout: int = 0

    # JWT configuration
    jwt_secret_key: str = "gym-class-api-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
