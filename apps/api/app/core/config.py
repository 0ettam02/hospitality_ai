from pathlib import Path
from ipaddress import ip_address, ip_network
from typing import Literal
from urllib.parse import urlparse
from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_env: str = "development"
    app_name: str = "Hospitality AI OS"
    database_url: str = "sqlite:///./data/hospitality.db"
    web_origin: str = "http://localhost:3000"
    admin_password: SecretStr = SecretStr("")
    session_hours: int = 8
    login_limit: int = 10
    cookie_secure: bool = False
    ai_provider: Literal["demo", "local", "gpu"] = "demo"
    ai_base_url: str = "http://localhost:8001/v1"
    embedding_base_url: str = ""
    ai_model: str = "Qwen/Qwen4-35B-A3B"
    ai_light_model: str = "Qwen/Qwen3-4B-Instruct-2507"
    ai_embedding_model: str = "Qwen/Qwen3-Embedding-0.6B"
    ai_timeout_seconds: int = Field(120, gt=0)
    ai_max_tokens: int = Field(256, gt=0, le=4096)
    ai_max_iterations: int = Field(10, ge=1, le=50)
    ai_max_tool_calls: int = Field(20, ge=1, le=50)
    ai_concurrency: int = Field(1, ge=1, le=16)
    job_timeout_seconds: int = Field(180, gt=0)
    job_poll_interval_seconds: float = Field(5, gt=0)
    learning_enabled: bool = True
    learning_auto_promotion: bool = False
    learning_interval_seconds: int = Field(3600, ge=30)
    retention_days: int = Field(90, ge=1)
    log_level: str = "INFO"

    @field_validator("ai_model", "ai_light_model", "ai_embedding_model")
    @classmethod
    def local_model(cls, value: str) -> str:
        value = value.strip()
        if not value or "://" in value or value.casefold().endswith((":cloud", "-cloud")):
            raise ValueError("A local model ID is required")
        return value

    @field_validator("ai_base_url", "embedding_base_url")
    @classmethod
    def private_server(cls, value, info):
        if not value and info.field_name == "embedding_base_url":
            return value
        url = urlparse(value)
        if (url.scheme not in ("http", "https") or url.username is not None
                or url.password is not None or url.query or url.fragment or not url.hostname
                or url.port == 0 or "\\" in value or any(char.isspace() for char in value)):
            raise ValueError("Invalid inference URL")
        if url.hostname not in ("localhost", "host.docker.internal", "vllm"):
            addr = ip_address(url.hostname or "")
            private_ranges = ("10.0.0.0/8", "192.168.0.0/16", "172.16.0.0/12", "fc00::/7")
            if not addr.is_loopback and not any(addr in ip_network(net) for net in private_ranges):
                raise ValueError("Private inference endpoint required")
        return value.rstrip("/")

    @property
    def db(self):
        if not self.database_url.startswith("sqlite:///"):
            raise ValueError("SQLite required")
        return Path(self.database_url.removeprefix("sqlite:///")).resolve()

    @property
    def model(self):
        return {"local": self.ai_light_model, "gpu": self.ai_model, "demo": "Deterministico"}[self.ai_provider]


cfg = Settings()
