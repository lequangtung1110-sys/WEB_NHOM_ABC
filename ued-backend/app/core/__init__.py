"""Mô đun dùng chung (Shared Core): cấu hình, kết nối CSDL, bảo mật RBAC, hằng số và tiện ích."""

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine, get_db
from app.core.security import (
    create_access_token,
    get_current_user,
    get_optional_user,
    get_user_permissions,
    hash_password,
    require_permissions,
    require_roles,
    verify_access_token,
    verify_password,
)

__all__ = [
    "settings",
    "Base",
    "SessionLocal",
    "engine",
    "get_db",
    "hash_password",
    "verify_password",
    "create_access_token",
    "verify_access_token",
    "get_current_user",
    "get_optional_user",
    "get_user_permissions",
    "require_roles",
    "require_permissions",
]
