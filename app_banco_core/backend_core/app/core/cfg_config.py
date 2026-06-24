from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # --- PostgreSQL Principal (bd_core_mobile) ---
    DATABASE_URL: str | None = None
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "bd_core_mobile"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = ""

    # --- PostgreSQL Core Financiero (sync_outbox -> bd_core_financiero) ---
    CORE_DATABASE_URL: str | None = None
    CORE_DB_HOST: str = "localhost"
    CORE_DB_PORT: int = 5432
    CORE_DB_NAME: str = "bd_core_financiero"
    CORE_DB_USER: str = "postgres"
    CORE_DB_PASSWORD: str = ""

    # --- JWT ---
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    # --- URLs ---
    CORE_BACKEND_URL: str = "http://localhost:8001"

    # --- Servidor ---
    PORT: int = 8003

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def database_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return (
            f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

    @property
    def core_database_url(self) -> str:
        if self.CORE_DATABASE_URL:
            return self.CORE_DATABASE_URL
        return (
            f"postgresql://{self.CORE_DB_USER}:{self.CORE_DB_PASSWORD}"
            f"@{self.CORE_DB_HOST}:{self.CORE_DB_PORT}/{self.CORE_DB_NAME}"
        )


settings = Settings()
