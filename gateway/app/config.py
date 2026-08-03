from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

SubjectId = Literal["math", "chinese"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "EduMind Gateway"
    gateway_port: int = 8088

    # Comma-separated client API keys. Empty = auth disabled (dev only).
    edumind_client_api_keys: str = Field(default="", alias="EDUMIND_CLIENT_API_KEYS")

    dify_api_base: str = Field(
        default="http://api:5001/v1",
        alias="DIFY_API_BASE",
    )
    dify_app_key_math: str = Field(default="", alias="DIFY_APP_KEY_MATH")
    dify_app_key_chinese: str = Field(default="", alias="DIFY_APP_KEY_CHINESE")

    cors_origins: str = Field(default="*", alias="CORS_ORIGINS")
    request_timeout_seconds: float = Field(default=120.0, alias="REQUEST_TIMEOUT_SECONDS")

    @property
    def client_keys(self) -> set[str]:
        return {k.strip() for k in self.edumind_client_api_keys.split(",") if k.strip()}

    @property
    def cors_origin_list(self) -> list[str]:
        raw = self.cors_origins.strip()
        if not raw or raw == "*":
            return ["*"]
        return [o.strip() for o in raw.split(",") if o.strip()]

    def app_key_for(self, subject: SubjectId) -> str:
        mapping = {
            "math": self.dify_app_key_math,
            "chinese": self.dify_app_key_chinese,
        }
        key = mapping[subject].strip()
        if not key:
            raise KeyError(f"Dify app API key not configured for subject={subject}")
        return key

    def subjects(self) -> list[dict[str, str | bool]]:
        return [
            {
                "id": "math",
                "name": "数学",
                "description": "小学/初中/高中知识点问答",
                "configured": bool(self.dify_app_key_math.strip()),
            },
            {
                "id": "chinese",
                "name": "语文古诗",
                "description": "唐诗三百首、宋词三百首、三字经",
                "configured": bool(self.dify_app_key_chinese.strip()),
            },
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
