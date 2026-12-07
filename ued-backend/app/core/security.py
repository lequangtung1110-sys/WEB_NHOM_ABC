"""Mô đun dùng chung: Băm mật khẩu an toàn, Xác thực phiên (HMAC Token) & Phân quyền RBAC."""

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Callable, Optional
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models import NguoiDung, VaiTro, VaiTroQuyen

TOKEN_EXPIRE_SECONDS = 8 * 60 * 60
PBKDF2_ITERATIONS = 310_000


def hash_password(plain_password: str) -> str:
    """Băm mật khẩu nội bộ bằng PBKDF2-HMAC-SHA256 kèm salt ngẫu nhiên 16 byte (NFR-02)."""
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    salt_b64 = base64.b64encode(salt).decode("ascii")
    dk_b64 = base64.b64encode(dk).decode("ascii")
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt_b64}${dk_b64}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Kiểm tra mật khẩu thô với chuỗi băm PBKDF2-HMAC-SHA256 bằng so sánh hằng thời gian."""
    try:
        algo, iter_str, salt_b64, dk_b64 = hashed_password.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = base64.b64decode(salt_b64)
        expected_dk = base64.b64decode(dk_b64)
        actual_dk = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt,
            iterations,
        )
        return hmac.compare_digest(actual_dk, expected_dk)
    except Exception:
        return False


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def create_access_token(
    ma_nguoi_dung: str,
    ma_vai_tro: str,
    expires_seconds: int = TOKEN_EXPIRE_SECONDS,
) -> str:
    """Tạo token phiên làm việc có chữ ký HMAC-SHA256 và thời hạn hết hạn."""
    now = int(time.time())
    payload = {
        "sub": ma_nguoi_dung,
        "role": ma_vai_tro,
        "iat": now,
        "exp": now + expires_seconds,
    }
    header_b64 = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = hmac.new(settings.SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def verify_access_token(token: str) -> dict:
    """Xác minh chữ ký và thời hạn token; trả về payload hoặc ném lỗi 401."""
    parts = token.split(".")
    if len(parts) != 3:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token xác thực không đúng định dạng.",
        )
    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(
        settings.SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256
    ).digest()

    try:
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        actual_sig = _b64url_decode(sig_b64)
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Không thể giải mã phiên đăng nhập.",
        )

    if header.get("alg") != "HS256" or header.get("typ") != "JWT":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Thuật toán xác thực token không hợp lệ.",
        )

    if not hmac.compare_digest(actual_sig, expected_sig):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Chữ ký phiên đăng nhập không hợp lệ.",
        )

    if not isinstance(payload.get("sub"), str) or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Thông tin định danh trong token không hợp lệ.",
        )

    if int(payload.get("exp", 0)) < int(time.time()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.",
        )
    return payload


def get_user_permissions(db: Session, ma_vai_tro: str) -> list[str]:
    """Lấy danh sách mã quyền chức năng đang hiệu lực của một vai trò từ VAI_TRO_QUYEN."""
    vai_tro = db.query(VaiTro).filter(VaiTro.MaVaiTro == ma_vai_tro).first()
    if not vai_tro or not vai_tro.ConHieuLuc:
        return []
    rows = (
        db.query(VaiTroQuyen.MaQuyen)
        .filter(VaiTroQuyen.MaVaiTro == ma_vai_tro)
        .order_by(VaiTroQuyen.MaQuyen)
        .all()
    )
    return [row[0] for row in rows]


def _extract_bearer_token(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1].strip()


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> NguoiDung:
    """Dependency bắt buộc người dùng đã đăng nhập với phiên hợp lệ và hồ sơ đang hoạt động."""
    token = _extract_bearer_token(authorization)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Yêu cầu đăng nhập (thiếu Bearer token).",
        )
    payload = verify_access_token(token)
    ma_nd = payload.get("sub")
    user = db.query(NguoiDung).filter(NguoiDung.MaNguoiDung == ma_nd).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tài khoản phiên đăng nhập không còn tồn tại.",
        )
    if user.TrangThaiHoSo != "HoatDong":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Hồ sơ tài khoản đang bị tạm khóa.",
        )
    vai_tro = db.query(VaiTro).filter(VaiTro.MaVaiTro == user.MaVaiTro).first()
    if vai_tro is not None and not vai_tro.ConHieuLuc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vai trò tài khoản hiện không còn hiệu lực.",
        )
    return user


def get_optional_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Optional[NguoiDung]:
    """Dependency đọc người dùng hiện tại nếu có Bearer token hợp lệ."""
    token = _extract_bearer_token(authorization)
    if not token:
        return None
    return get_current_user(authorization=authorization, db=db)


def require_roles(*allowed_roles: str) -> Callable:
    """Kiểm tra vai trò người dùng phía máy chủ (RBAC theo vai trò)."""

    def _checker(current_user: NguoiDung = Depends(get_current_user)) -> NguoiDung:
        if current_user.MaVaiTro not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bạn không có vai trò phù hợp để thực hiện thao tác này.",
            )
        return current_user

    return _checker


def require_permissions(*required_perms: str) -> Callable:
    """Kiểm tra quyền chức năng chi tiết từ bảng VAI_TRO_QUYEN phía máy chủ."""

    def _checker(
        current_user: NguoiDung = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> NguoiDung:
        user_perms = set(get_user_permissions(db, current_user.MaVaiTro))
        if not any(perm in user_perms for perm in required_perms):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tài khoản chưa được cấp quyền thực hiện chức năng này.",
            )
        return current_user

    return _checker
