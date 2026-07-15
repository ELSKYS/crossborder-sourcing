from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///./data.db"
    admin_username: str = "admin"
    admin_password: str = "change-me-now"
    secret_key: str = "dev-secret-key-change-in-production"
    site_name: str = "实地采"
    site_tagline: str = "中国实地考察 · 验厂拍摄 · 采购陪跑"
    contact_email: str = "service@example.com"
    contact_whatsapp: str = ""
    contact_wechat: str = ""
    session_max_age: int = 60 * 60 * 24 * 7  # 7 days


@lru_cache
def get_settings() -> Settings:
    return Settings()
