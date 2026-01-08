from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import BaseModel


class Settings(BaseSettings):
    """全局配置，可以通过环境变量覆盖。"""

    title: str = "Real-time Trading Monitor"
    port: int = 8085
    reload: bool = False  # 实盘 False
    event_auth_token: str | None = None  # 预留：/event 鉴权 token

    # UI Configurations
    refresh_interval: float = 2.0
    primary_color: str = "#5898d4"
    secondary_color: str = "#26a69a"
    accent_color: str = "#ef5350"

    # Backwards-compatible color group used by existing UI code
    class Colors(BaseModel):
        up: str = "#ef5350"  # color for positive pnl / long
        down: str = "#66bb6a"  # color for negative pnl / short
        chart_line: str = "#5898d4"  # default chart line color

    colors: Colors = Colors()

    model_config = SettingsConfigDict(
        env_prefix="DASHBOARD_",  # 如 DASHBOARD_PORT=9000
        case_sensitive=False,
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
