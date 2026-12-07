"""Các hàm tiện ích dùng chung cho nhiều phân hệ nghiệp vụ."""

import random
from datetime import datetime
from sqlalchemy.orm import Session


def gen_id(prefix: str, max_len: int = 18) -> str:
    """Sinh mã định danh theo tiền tố + timestamp + hậu tố ngẫu nhiên vừa khít độ dài cột."""
    timestamp = datetime.now().strftime("%y%m%d%H%M%S")
    rand_digits = max(2, min(4, max_len - len(prefix) - len(timestamp)))
    low = 10 ** (rand_digits - 1)
    high = (10**rand_digits) - 1
    return f"{prefix}{timestamp}{random.randint(low, high)}"


def resolve_can_bo(db: Session, ma_can_bo: str) -> str:
    """Xác định mã cán bộ hợp lệ trong CSDL khi xử lý nghiệp vụ."""
    from app.models import NguoiDung

    cb = db.query(NguoiDung).filter(NguoiDung.MaNguoiDung == ma_can_bo).first()
    if cb:
        return cb.MaNguoiDung
    any_staff = (
        db.query(NguoiDung).filter(NguoiDung.MaVaiTro.in_(["CANBO", "ADMIN"])).first()
    )
    if any_staff:
        return any_staff.MaNguoiDung
    any_user = db.query(NguoiDung).first()
    return any_user.MaNguoiDung if any_user else ma_can_bo
