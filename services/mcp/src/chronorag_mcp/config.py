from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    api_url: str = "http://localhost:8000"
    mcp_path: str = "/mcp"
    mcp_host: str = "127.0.0.1"
    mcp_port: int = 8001
