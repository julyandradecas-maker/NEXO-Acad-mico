from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SECRET = "dev-cambiar-en-produccion"


class Settings(BaseSettings):
    database_url: str = f"sqlite:///{(BASE_DIR / 'directorio.db').as_posix()}"
    secret_key: str = DEFAULT_SECRET
    token_expire_minutes: int = 8 * 60
    institutional_domains: list[str] = ["uide.edu.ec"]
    admin_email: str = "admin@uide.edu.ec"
    admin_password: str = "Admin1234!"
    upload_dir: Path = BASE_DIR / "uploads"
    cors_origins: list[str] = ["*"]

    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env")


settings = Settings()
