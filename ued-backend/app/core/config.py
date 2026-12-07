"""Đọc cấu hình ứng dụng từ biến môi trường và tệp .env (nếu có)."""

import os
from pathlib import Path
from urllib.parse import quote_plus


def _load_env_file() -> None:
    """Nạp biến môi trường từ .env ở thư mục ued-backend hoặc gốc repository."""
    current = Path(__file__).resolve()
    candidates = [
        current.parents[2] / ".env",  # ued-backend/.env
        current.parents[3] / ".env",  # WEB_NHOM_ABC/.env
    ]
    for env_path in candidates:
        if not env_path.is_file():
            continue
        for raw_line in env_path.read_text(encoding="utf-8-sig").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key:
                os.environ.setdefault(key, value)
        break


_load_env_file()


class Settings:
    """Thiết lập cấu hình dùng chung cho toàn hệ thống."""

    APP_TITLE: str = "Hệ thống Quản lý Phòng tự học & Thiết bị - ĐHSP Đà Nẵng"
    APP_ENV: str = os.getenv("APP_ENV", "development")
    APP_HOST: str = os.getenv("APP_HOST", "0.0.0.0")
    APP_PORT: int = int(os.getenv("APP_PORT", "8000"))

    MYSQL_USER: str = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_HOST: str = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT: str = os.getenv("MYSQL_PORT", "3306")
    MYSQL_DB: str = os.getenv("MYSQL_DB", "UED_QuanLyPhongThietBi")

    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "*").split(",")
        if origin.strip()
    ]
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-only-change-in-env")

    @property
    def database_url(self) -> str:
        explicit_url = os.getenv("DATABASE_URL", "").strip()
        if explicit_url:
            return explicit_url
        user = quote_plus(self.MYSQL_USER)
        password = quote_plus(self.MYSQL_PASSWORD)
        auth = f"{user}:{password}" if self.MYSQL_PASSWORD else user
        return (
            f"mysql+pymysql://{auth}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DB}?charset=utf8mb4"
        )


settings = Settings()
