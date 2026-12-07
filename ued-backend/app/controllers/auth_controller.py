"""Controller Phân hệ 1: Xác thực, RBAC, Nhật ký & Quản trị hệ thống."""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    get_current_user,
    require_permissions,
    require_roles,
)
from app.models import NguoiDung
from app.schemas.auth_schema import CapNhatQuyDinhRequest, LoginRequest, RegisterRequest
from app.services import audit_service, auth_service, scheduler_service

router = APIRouter(prefix="/api/auth", tags=["Phân hệ 1: Xác thực, RBAC & Quản trị"])


@router.post("/register", status_code=201)
def dang_ky(payload: RegisterRequest, db: Session = Depends(get_db)):
    return auth_service.register_student(payload, db)


@router.post("/login")
def dang_nhap(payload: LoginRequest, db: Session = Depends(get_db)):
    return auth_service.login_user(payload, db)


@router.post("/logout")
def dang_xuat(
    current_user: NguoiDung = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return auth_service.logout_user(current_user, db)


@router.get("/me")
def thong_tin_phien_hien_tai(
    current_user: NguoiDung = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return auth_service.get_profile_with_permissions(current_user, db)


@router.get("/permissions")
def danh_muc_vai_tro_va_quyen(
    _: NguoiDung = Depends(require_permissions("PHAN_QUYEN_RBAC")),
    db: Session = Depends(get_db),
):
    return auth_service.list_roles_and_permissions(db)


@router.get("/audit-logs")
def danh_sach_nhat_ky(
    ten_doi_tuong: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    _: NguoiDung = Depends(require_permissions("NHAT_KY_XEM")),
    db: Session = Depends(get_db),
):
    return audit_service.list_audit_logs(db, ten_doi_tuong=ten_doi_tuong, limit=limit)


@router.get("/notifications/{ma_nguoi_dung}")
def danh_sach_thong_bao(
    ma_nguoi_dung: str,
    current_user: NguoiDung = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return auth_service.list_notifications(ma_nguoi_dung, db, current_user=current_user)


@router.get("/users")
def danh_sach_nguoi_dung(
    _: NguoiDung = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    return auth_service.list_users(db)


@router.post("/users/{ma_nguoi_dung}/toggle-status")
def khoa_mo_tai_khoan(
    ma_nguoi_dung: str,
    current_user: NguoiDung = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    return auth_service.toggle_user_status(
        ma_nguoi_dung, db, actor_id=current_user.MaNguoiDung
    )


@router.get("/rules")
def quy_dinh_hien_hanh(
    _: NguoiDung = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return auth_service.get_active_rule(db)


@router.post("/rules")
def cap_nhat_quy_dinh(
    payload: CapNhatQuyDinhRequest,
    current_user: NguoiDung = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    return auth_service.update_active_rule(
        payload, db, actor_id=current_user.MaNguoiDung
    )


@router.post("/run-cronjob")
def chay_tac_vu_tu_dong(
    current_user: NguoiDung = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    res = scheduler_service.execute_background_tasks(db)
    try:
        audit_service.log_action(
            db=db,
            ma_nguoi_thao_tac=current_user.MaNguoiDung,
            ten_doi_tuong="HE_THONG",
            ma_ban_ghi="CRONJOB",
            hanh_dong="RUN_CRONJOB",
            gia_tri_sau={"da_huy": len(res["da_huy"]), "nhac_han": res["nhac_han"]},
            auto_commit=True,
        )
    except Exception:
        db.rollback()
    return {
        "message": (
            f"Quét tự động hoàn tất: Hủy {len(res['da_huy'])} phiếu quá hạn nhận "
            f"& gửi {res['nhac_han']} thông báo quá hạn trả."
        ),
        "danh_sach_huy": res["da_huy"],
    }
