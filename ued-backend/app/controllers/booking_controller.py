"""Controller Phân hệ 2: Nghiệp vụ Mượn - Trả phòng tự học & thiết bị."""

from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models import NguoiDung
from app.schemas.booking_schema import (
    CheckInRequest,
    CheckOutRequest,
    DuyetPhieuRequest,
    GiaiQuyetViPhamRequest,
    HuyPhieuRequest,
    TaoPhieuRequest,
)
from app.services import booking_service

router = APIRouter(prefix="/api/bookings", tags=["Phân hệ 2: Nghiệp vụ Mượn - Trả"])


@router.get("/available")
def tra_cuu_kha_dung(
    bat_dau: datetime = Query(...),
    ket_thuc: datetime = Query(...),
    suc_chua_toi_thieu: Optional[int] = Query(None, gt=0),
    _: NguoiDung = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return booking_service.query_available_resources(
        bat_dau, ket_thuc, suc_chua_toi_thieu, db
    )


@router.post("")
def tao_phieu_dang_ky(
    payload: TaoPhieuRequest,
    current_user: NguoiDung = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return booking_service.create_booking(payload, db, current_user=current_user)


@router.get("")
def danh_sach_phieu(
    current_user: NguoiDung = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return booking_service.list_bookings(db, current_user=current_user)


@router.post("/{ma_phieu}/cancel")
def huy_phieu(
    ma_phieu: str,
    payload: HuyPhieuRequest,
    current_user: NguoiDung = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return booking_service.cancel_booking(
        ma_phieu, payload, db, current_user=current_user
    )


@router.post("/{ma_phieu}/review")
def phe_duyet_phieu(
    ma_phieu: str,
    payload: DuyetPhieuRequest,
    current_user: NguoiDung = Depends(require_roles("CANBO", "ADMIN")),
    db: Session = Depends(get_db),
):
    return booking_service.review_booking(
        ma_phieu, payload, db, current_user=current_user
    )


@router.post("/{ma_phieu}/checkin")
def check_in_ban_giao(
    ma_phieu: str,
    payload: CheckInRequest,
    current_user: NguoiDung = Depends(require_roles("CANBO", "ADMIN")),
    db: Session = Depends(get_db),
):
    return booking_service.checkin_booking(
        ma_phieu, payload, db, current_user=current_user
    )


@router.post("/{ma_phieu}/checkout")
def check_out_thu_hoi(
    ma_phieu: str,
    payload: CheckOutRequest,
    current_user: NguoiDung = Depends(require_roles("CANBO", "ADMIN")),
    db: Session = Depends(get_db),
):
    return booking_service.checkout_booking(
        ma_phieu, payload, db, current_user=current_user
    )


@router.get("/violations")
def danh_sach_vi_pham(
    _: NguoiDung = Depends(require_roles("CANBO", "ADMIN")),
    db: Session = Depends(get_db),
):
    return booking_service.list_violations(db)


@router.post("/violations/{ma_vi_pham}/resolve")
def giai_quyet_vi_pham(
    ma_vi_pham: str,
    payload: GiaiQuyetViPhamRequest,
    current_user: NguoiDung = Depends(require_roles("CANBO", "ADMIN")),
    db: Session = Depends(get_db),
):
    return booking_service.resolve_violation(
        ma_vi_pham, payload, db, current_user=current_user
    )
