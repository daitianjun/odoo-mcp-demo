from pydantic import AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    mcp_secret_key: str = Field(alias="MCP_SECRET_KEY")
    mcp_server_name: str = Field(default="odoo-mcp", alias="MCP_SERVER_NAME")
    mcp_server_version: str = Field(default="0.1.0", alias="MCP_SERVER_VERSION")

    odoo_base_url: AnyHttpUrl = Field(alias="ODOO_BASE_URL")
    odoo_db: str = Field(alias="ODOO_DB")
    odoo_username: str = Field(alias="ODOO_USERNAME")
    odoo_password: str = Field(alias="ODOO_PASSWORD")


settings = Settings()
