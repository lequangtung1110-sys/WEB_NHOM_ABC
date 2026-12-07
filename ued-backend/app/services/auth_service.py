"""Dịch vụ nghiệp vụ Phân hệ 1: Xác thực, RBAC, Hồ sơ người dùng, Quy định & Thông báo."""

from datetime import datetime
from typing import Optional
from fastapi import HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    get_user_permissions,
    hash_password,
    verify_password,
)
from app.core.utils import gen_id
from app.models import (
    NguoiDung,
    PhieuDangKy,
    QuyDinhMuon,
    QuyenChucNang,
    ThongBao,
    VaiTro,
    ViPham,
)
from app.schemas.auth_schema import CapNhatQuyDinhRequest, LoginRequest, RegisterRequest
from app.services.audit_service import log_action


def register_student(payload: RegisterRequest, db: Session) -> dict:
    ma_so = payload.ma_so_truong.strip()
    email = payload.email.strip().lower()

    if db.query(NguoiDung).filter(NguoiDung.MaSoTruong == ma_so).first():
        raise HTTPException(
            status_code=400, detail="Mã sinh viên đã tồn tại trong hệ thống."
        )
    if db.query(NguoiDung).filter(NguoiDung.EmailTruong == email).first():
        raise HTTPException(
            status_code=400, detail="Email đã được sử dụng để đăng ký tài khoản."
        )

    new_user = NguoiDung(
        MaNguoiDung=gen_id("ND"),
        MaSoTruong=ma_so,
        HoTen=payload.ho_ten.strip(),
        EmailTruong=email,
        MatKhauBam=hash_password(payload.mat_khau),
        LoaiNguoiDung="SV",
        KhoaBoMon=payload.khoa_bo_mon.strip(),
        Lop=payload.lop.strip(),
        SoDienThoai=payload.so_dien_thoai.strip(),
        MaVaiTro="SINHVIEN",
        TrangThaiHoSo="HoatDong",
        TrangThaiQuyenMuon="DuocMuon",
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    try:
        log_action(
            db=db,
            ma_nguoi_thao_tac=new_user.MaNguoiDung,
            ten_doi_tuong="NGUOI_DUNG",
            ma_ban_ghi=new_user.MaNguoiDung,
            hanh_dong="REGISTER",
            gia_tri_sau={
                "ma_so_truong": new_user.MaSoTruong,
                "email": new_user.EmailTruong,
                "ma_vai_tro": new_user.MaVaiTro,
            },
            auto_commit=True,
        )
    except Exception:
        db.rollback()

    return {
        "message": "Đăng ký tài khoản thành công. Vui lòng đăng nhập.",
        "ma_nguoi_dung": new_user.MaNguoiDung,
        "ma_so_truong": new_user.MaSoTruong,
        "ho_ten": new_user.HoTen,
        "email": new_user.EmailTruong,
        "ma_vai_tro": new_user.MaVaiTro,
    }


def login_user(payload: LoginRequest, db: Session) -> dict:
    tk = payload.tai_khoan.strip()
    user = (
        db.query(NguoiDung)
        .filter(
            or_(
                NguoiDung.MaSoTruong == tk,
                NguoiDung.EmailTruong == tk.lower(),
                NguoiDung.MaNguoiDung == tk,
            )
        )
        .first()
    )
    if not user or not user.MatKhauBam or not verify_password(payload.mat_khau, user.MatKhauBam):
        raise HTTPException(
            status_code=401, detail="Sai tài khoản hoặc mật khẩu đăng nhập."
        )
    if user.TrangThaiHoSo != "HoatDong":
        raise HTTPException(status_code=403, detail="Tài khoản này đang bị tạm khóa hồ sơ.")

    vai_tro = db.query(VaiTro).filter(VaiTro.MaVaiTro == user.MaVaiTro).first()
    if vai_tro is not None and not vai_tro.ConHieuLuc:
        raise HTTPException(status_code=403, detail="Vai trò tài khoản hiện không còn hiệu lực.")
    quyen = get_user_permissions(db, user.MaVaiTro)
    access_token = create_access_token(user.MaNguoiDung, user.MaVaiTro)

    try:
        log_action(
            db=db,
            ma_nguoi_thao_tac=user.MaNguoiDung,
            ten_doi_tuong="NGUOI_DUNG",
            ma_ban_ghi=user.MaNguoiDung,
            hanh_dong="LOGIN",
            gia_tri_sau={"ma_vai_tro": user.MaVaiTro},
            auto_commit=True,
        )
    except Exception:
        db.rollback()

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "ma_nguoi_dung": user.MaNguoiDung,
        "ma_so_truong": user.MaSoTruong,
        "ho_ten": user.HoTen,
        "email": user.EmailTruong,
        "khoa_bo_mon": user.KhoaBoMon,
        "ma_vai_tro": user.MaVaiTro,
        "ten_vai_tro": vai_tro.TenVaiTro if vai_tro else user.MaVaiTro,
        "quyen_muon": user.TrangThaiQuyenMuon,
        "danh_sach_quyen": quyen,
    }


def logout_user(user: NguoiDung, db: Session) -> dict:
    try:
        log_action(
            db=db,
            ma_nguoi_thao_tac=user.MaNguoiDung,
            ten_doi_tuong="NGUOI_DUNG",
            ma_ban_ghi=user.MaNguoiDung,
            hanh_dong="LOGOUT",
            gia_tri_sau={"ma_vai_tro": user.MaVaiTro},
            auto_commit=True,
        )
    except Exception:
        db.rollback()
    return {"message": "Đăng xuất thành công."}


def get_profile_with_permissions(user: NguoiDung, db: Session) -> dict:
    vai_tro = db.query(VaiTro).filter(VaiTro.MaVaiTro == user.MaVaiTro).first()
    return {
        "ma_nguoi_dung": user.MaNguoiDung,
        "ma_so_truong": user.MaSoTruong,
        "ho_ten": user.HoTen,
        "email": user.EmailTruong,
        "khoa_bo_mon": user.KhoaBoMon,
        "lop": user.Lop,
        "so_dien_thoai": user.SoDienThoai,
        "ma_vai_tro": user.MaVaiTro,
        "ten_vai_tro": vai_tro.TenVaiTro if vai_tro else user.MaVaiTro,
        "trang_thai_ho_so": user.TrangThaiHoSo,
        "quyen_muon": user.TrangThaiQuyenMuon,
        "danh_sach_quyen": get_user_permissions(db, user.MaVaiTro),
    }


def list_roles_and_permissions(db: Session) -> dict:
    roles = db.query(VaiTro).order_by(VaiTro.MaVaiTro).all()
    perms = db.query(QuyenChucNang).order_by(QuyenChucNang.MaChucNangBFD, QuyenChucNang.MaQuyen).all()
    return {
        "vai_tro": [
            {
                "ma_vai_tro": r.MaVaiTro,
                "ten_vai_tro": r.TenVaiTro,
                "mo_ta": r.MoTa,
                "con_hieu_luc": bool(r.ConHieuLuc),
                "danh_sach_quyen": get_user_permissions(db, r.MaVaiTro),
            }
            for r in roles
        ],
        "quyen_chuc_nang": [
            {
                "ma_quyen": q.MaQuyen,
                "ten_quyen": q.TenQuyen,
                "ma_chuc_nang_bfd": q.MaChucNangBFD,
                "mo_ta": q.MoTa,
            }
            for q in perms
        ],
    }


def list_notifications(
    ma_nguoi_dung: str,
    db: Session,
    current_user: Optional[NguoiDung] = None,
) -> list[dict]:
    if not current_user:
        raise HTTPException(status_code=401, detail="Yêu cầu đăng nhập.")
    if current_user.MaVaiTro != "ADMIN" and current_user.MaNguoiDung != ma_nguoi_dung:
        raise HTTPException(
            status_code=403, detail="Bạn không có quyền xem thông báo của người dùng khác."
        )
    items = (
        db.query(ThongBao)
        .filter(ThongBao.MaNguoiNhan == ma_nguoi_dung)
        .order_by(ThongBao.ThoiDiemTao.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "ma_thong_bao": tb.MaThongBao,
            "loai": tb.LoaiThongBao,
            "noi_dung": tb.NoiDung,
            "thoi_diem": tb.ThoiDiemTao.strftime("%H:%M %d/%m/%Y") if tb.ThoiDiemTao else "",
        }
        for tb in items
    ]


def list_users(db: Session) -> list[dict]:
    users = db.query(NguoiDung).order_by(NguoiDung.MaNguoiDung).all()
    return [
        {
            "ma_nguoi_dung": u.MaNguoiDung,
            "ma_so_truong": u.MaSoTruong,
            "ho_ten": u.HoTen,
            "email": u.EmailTruong,
            "khoa_bo_mon": u.KhoaBoMon,
            "ma_vai_tro": u.MaVaiTro,
            "trang_thai_ho_so": u.TrangThaiHoSo,
            "quyen_muon": u.TrangThaiQuyenMuon,
        }
        for u in users
    ]


def toggle_user_status(
    ma_nguoi_dung: str,
    db: Session,
    actor_id: Optional[str] = None,
) -> dict:
    if not actor_id:
        raise HTTPException(status_code=401, detail="Yêu cầu đăng nhập để thực hiện thao tác.")
    if actor_id == ma_nguoi_dung:
        raise HTTPException(
            status_code=400, detail="Không thể tự khóa tài khoản đang đăng nhập."
        )
    user = db.query(NguoiDung).filter(NguoiDung.MaNguoiDung == ma_nguoi_dung).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng.")
    if user.MaVaiTro == "ADMIN":
        raise HTTPException(
            status_code=400, detail="Không thể khóa tài khoản Quản trị viên hệ thống."
        )

    trang_thai_cu = user.TrangThaiHoSo
    if user.TrangThaiHoSo == "HoatDong":
        dang_muon = (
            db.query(PhieuDangKy)
            .filter(
                PhieuDangKy.MaNguoiMuon == ma_nguoi_dung,
                PhieuDangKy.TrangThaiPhieu == "DangSuDung",
            )
            .count()
        )
        con_vp = (
            db.query(ViPham)
            .join(PhieuDangKy, ViPham.MaPhieu == PhieuDangKy.MaPhieu)
            .filter(
                PhieuDangKy.MaNguoiMuon == ma_nguoi_dung,
                ViPham.TrangThaiXuLy != "DaGiaiQuyet",
            )
            .count()
        )
        if dang_muon > 0 or con_vp > 0:
            raise HTTPException(
                status_code=400,
                detail="Không thể khóa tài khoản khi người dùng còn thiết bị đang mượn hoặc vi phạm chưa xử lý.",
            )
        user.TrangThaiHoSo = "TamKhoa"
    else:
        user.TrangThaiHoSo = "HoatDong"

    log_action(
        db=db,
        ma_nguoi_thao_tac=actor_id,
        ten_doi_tuong="NGUOI_DUNG",
        ma_ban_ghi=user.MaNguoiDung,
        hanh_dong="STATUS",
        gia_tri_truoc={"TrangThaiHoSo": trang_thai_cu},
        gia_tri_sau={"TrangThaiHoSo": user.TrangThaiHoSo},
    )
    db.commit()
    return {"message": f"Đã cập nhật trạng thái hồ sơ {user.HoTen} thành {user.TrangThaiHoSo}."}


def get_active_rule(db: Session) -> dict | None:
    qd = (
        db.query(QuyDinhMuon)
        .filter(
            QuyDinhMuon.HieuLucTu <= datetime.now(),
            (QuyDinhMuon.HieuLucDen.is_(None)) | (QuyDinhMuon.HieuLucDen > datetime.now()),
        )
        .order_by(QuyDinhMuon.HieuLucTu.desc())
        .first()
    )
    if not qd:
        return None
    return {
        "ma_quy_dinh": qd.MaQuyDinh,
        "ten_quy_dinh": qd.TenQuyDinh,
        "so_thiet_bi_toi_da": qd.SoThietBiToiDa,
        "phut_cho_nhan": qd.PhutChoNhan,
        "phut_huy_truoc": qd.PhutHuyTruoc,
        "phat_tra_tre_moi_gio": float(qd.PhatTraTreMoiGio),
        "hieu_luc_tu": qd.HieuLucTu.isoformat(),
    }


def update_active_rule(
    payload: CapNhatQuyDinhRequest,
    db: Session,
    actor_id: Optional[str] = None,
) -> dict:
    if not actor_id:
        raise HTTPException(status_code=401, detail="Yêu cầu đăng nhập để ban hành quy định.")
    try:
        now = datetime.now()
        qd_cu = (
            db.query(QuyDinhMuon)
            .filter(
                QuyDinhMuon.HieuLucTu <= now,
                (QuyDinhMuon.HieuLucDen.is_(None)) | (QuyDinhMuon.HieuLucDen > now),
            )
            .all()
        )
        for item in qd_cu:
            item.HieuLucDen = now

        ma_nguoi_cap_nhat = actor_id
        ma_moi = gen_id("QD", max_len=16)
        db.add(
            QuyDinhMuon(
                MaQuyDinh=ma_moi,
                TenQuyDinh=payload.ten_quy_dinh,
                SoThietBiToiDa=payload.so_thiet_bi_toi_da,
                PhutChoNhan=payload.phut_cho_nhan,
                PhutHuyTruoc=payload.phut_huy_truoc,
                PhatTraTreMoiGio=payload.phat_tra_tre_moi_gio,
                HieuLucTu=now,
                MaNguoiCapNhat=ma_nguoi_cap_nhat,
            )
        )
        log_action(
            db=db,
            ma_nguoi_thao_tac=ma_nguoi_cap_nhat,
            ten_doi_tuong="QUY_DINH_MUON",
            ma_ban_ghi=ma_moi,
            hanh_dong="CREATE",
            gia_tri_sau={
                "TenQuyDinh": payload.ten_quy_dinh,
                "SoThietBiToiDa": payload.so_thiet_bi_toi_da,
                "PhutChoNhan": payload.phut_cho_nhan,
                "PhutHuyTruoc": payload.phut_huy_truoc,
                "PhatTraTreMoiGio": payload.phat_tra_tre_moi_gio,
            },
        )
        db.commit()
        return {
            "message": f"Đã ban hành quy định mới ({ma_moi}). Các phiếu cũ vẫn giữ nguyên quy định tại thời điểm đăng ký."
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Lỗi lưu quy định: {str(e)}")
