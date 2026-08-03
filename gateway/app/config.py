from __future__ import annotations

from functools import lru_cache
from typing import Any, Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Chat-enabled subjects (must have Dify app keys when used)
SubjectId = Literal["math", "chinese"]

STAGE_DEFS: list[dict[str, str]] = [
    {"id": "primary", "name": "小学", "description": "小学阶段知识点"},
    {"id": "junior", "name": "初中", "description": "初中阶段知识点"},
    {"id": "senior", "name": "高中", "description": "高中阶段知识点"},
]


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

    # Absolute or relative path to knowledge/ (topics index + markdown)
    knowledge_root: str = Field(default="/knowledge", alias="KNOWLEDGE_ROOT")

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

    def stages(self) -> list[dict[str, str]]:
        return list(STAGE_DEFS)

    def subjects(self) -> list[dict[str, Any]]:
        """Catalog subjects: available ones + coming_soon placeholders for full-curriculum UI."""
        all_stages = ["primary", "junior", "senior"]
        return [
            {
                "id": "math",
                "name": "数学",
                "description": "小学/初中/高中知识点与例题",
                "stages": all_stages,
                # Catalog/topics available from local knowledge; chat needs Dify key
                "configured": bool(self.dify_app_key_math.strip()),
                "status": "available",
                "chat_enabled": bool(self.dify_app_key_math.strip()),
            },
            {
                "id": "chinese",
                "name": "语文",
                "description": "唐诗三百首、宋词三百首、三字经",
                "stages": all_stages,
                "configured": bool(self.dify_app_key_chinese.strip()),
                "status": "available",
                "chat_enabled": bool(self.dify_app_key_chinese.strip()),
            },
            {
                "id": "english",
                "name": "英语",
                "description": "词汇、语法与阅读（即将开放）",
                "stages": all_stages,
                "configured": False,
                "status": "coming_soon",
                "chat_enabled": False,
            },
            {
                "id": "physics",
                "name": "物理",
                "description": "力学、电学等（即将开放）",
                "stages": ["junior", "senior"],
                "configured": False,
                "status": "coming_soon",
                "chat_enabled": False,
            },
            {
                "id": "chemistry",
                "name": "化学",
                "description": "物质结构与反应（即将开放）",
                "stages": ["junior", "senior"],
                "configured": False,
                "status": "coming_soon",
                "chat_enabled": False,
            },
            {
                "id": "biology",
                "name": "生物",
                "description": "细胞、遗传与生态（即将开放）",
                "stages": ["junior", "senior"],
                "configured": False,
                "status": "coming_soon",
                "chat_enabled": False,
            },
            {
                "id": "history",
                "name": "历史",
                "description": "中国史与世界史（即将开放）",
                "stages": all_stages,
                "configured": False,
                "status": "coming_soon",
                "chat_enabled": False,
            },
            {
                "id": "geography",
                "name": "地理",
                "description": "自然与人文地理（即将开放）",
                "stages": all_stages,
                "configured": False,
                "status": "coming_soon",
                "chat_enabled": False,
            },
            {
                "id": "politics",
                "name": "道德与法治",
                "description": "思政与法治常识（即将开放）",
                "stages": all_stages,
                "configured": False,
                "status": "coming_soon",
                "chat_enabled": False,
            },
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
