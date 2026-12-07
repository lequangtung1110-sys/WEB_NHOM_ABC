"""Dịch vụ dùng chung: Ghi và truy xuất nhật ký hệ thống (NHAT_KY_HE_THONG)."""

import json
from typing import Any, Optional
from sqlalchemy.orm import Session

from app.models import NhatKyHeThong

_REDACTED_KEYS = {"access_token", "token", "password", "mat_khau", "secret", "secret_key"}


def _sanitize_value(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, dict):
        clean = {
            k: ("***" if str(k).lower() in _REDACTED_KEYS else v)
            for k, v in value.items()
        }
        return json.dumps(clean, ensure_ascii=False, default=str)
    if isinstance(value, (list, tuple)):
        return json.dumps(value, ensure_ascii=False, default=str)
    return str(value)


def log_action(
    db: Session,
    ma_nguoi_thao_tac: Optional[str],
    ten_doi_tuong: str,
    ma_ban_ghi: str,
    hanh_dong: str,
    gia_tri_truoc: Any = None,
    gia_tri_sau: Any = None,
    auto_commit: bool = False,
) -> Optional[NhatKyHeThong]:
    """Ghi vết thao tác nghiệp vụ hoặc phân quyền vào NHAT_KY_HE_THONG."""
    entry = NhatKyHeThong(
        MaNguoiThaoTac=ma_nguoi_thao_tac,
        TenDoiTuong=ten_doi_tuong,
        MaBanGhi=str(ma_ban_ghi),
        HanhDong=hanh_dong,
        GiaTriTruoc=_sanitize_value(gia_tri_truoc),
        GiaTriSau=_sanitize_value(gia_tri_sau),
    )
    db.add(entry)
    if auto_commit:
        db.commit()
        db.refresh(entry)
    return entry


def list_audit_logs(
    db: Session,
    ten_doi_tuong: Optional[str] = None,
    limit: int = 50,
) -> list[dict]:
    """Truy vấn lịch sử nhật ký thao tác mới nhất."""
    q = db.query(NhatKyHeThong)
    if ten_doi_tuong:
        q = q.filter(NhatKyHeThong.TenDoiTuong == ten_doi_tuong)
    rows = q.order_by(NhatKyHeThong.ThoiDiem.desc(), NhatKyHeThong.MaNhatKy.desc()).limit(limit).all()
    return [
        {
            "ma_nhat_ky": r.MaNhatKy,
            "ma_nguoi_thao_tac": r.MaNguoiThaoTac,
            "ten_doi_tuong": r.TenDoiTuong,
            "ma_ban_ghi": r.MaBanGhi,
            "hanh_dong": r.HanhDong,
            "gia_tri_truoc": r.GiaTriTruoc,
            "gia_tri_sau": r.GiaTriSau,
            "thoi_diem": r.ThoiDiem.isoformat() if r.ThoiDiem else None,
        }
        for r in rows
    ]
