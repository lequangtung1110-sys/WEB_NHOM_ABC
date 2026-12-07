"""Dịch vụ nghiệp vụ Phân hệ 2: Tra cứu, Đặt/Hủy, Duyệt, Bàn giao, Thu hồi & Vi phạm."""

import math
from datetime import datetime, timedelta
from typing import Optional
from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.constants import TRANG_THAI_BAO_TRI_KHOA, TRANG_THAI_GIU_CHO
from app.core.utils import gen_id
from app.services.audit_service import log_action
from app.models import (
    BaoTri,
    BienBanGiaoNhan,
    CTBienBan,
    CTDangKyPhong,
    CTDangKyThietBi,
    NguoiDung,
    PhieuDangKy,
    PhongTuHoc,
    QuyDinhMuon,
    ThietBi,
    ThongBao,
    ViPham,
)
from app.schemas.booking_schema import (
    CheckInRequest,
    CheckOutRequest,
    DuyetPhieuRequest,
    GiaiQuyetViPhamRequest,
    HuyPhieuRequest,
    TaoPhieuRequest,
)


def query_available_resources(
    bat_dau: datetime,
    ket_thuc: datetime,
    suc_chua_toi_thieu: Optional[int],
    db: Session,
) -> dict:
    if ket_thuc <= bat_dau:
        raise HTTPException(status_code=400, detail="Giờ kết thúc phải lớn hơn giờ bắt đầu.")

    phong_ban_ids = {
        row[0]
        for row in db.query(CTDangKyPhong.MaPhong)
        .join(PhieuDangKy, CTDangKyPhong.MaPhieu == PhieuDangKy.MaPhieu)
        .filter(
            PhieuDangKy.TrangThaiPhieu.in_(TRANG_THAI_GIU_CHO),
            PhieuDangKy.BatDauDuKien < ket_thuc,
            PhieuDangKy.KetThucDuKien > bat_dau,
        )
        .all()
    }
    phong_bao_tri_ids = {
        row[0]
        for row in db.query(BaoTri.MaPhong)
        .filter(
            BaoTri.MaPhong.isnot(None),
            BaoTri.TrangThaiBaoTri.in_(TRANG_THAI_BAO_TRI_KHOA),
            BaoTri.BatDauDuKien < ket_thuc,
            BaoTri.KetThucDuKien > bat_dau,
        )
        .all()
    }

    q_phong = db.query(PhongTuHoc).filter(PhongTuHoc.TrangThaiPhucVu == "SanSang")
    if suc_chua_toi_thieu:
        q_phong = q_phong.filter(PhongTuHoc.SucChua >= suc_chua_toi_thieu)

    ds_phong = [
        {
            "ma_phong": p.MaPhong,
            "ten_phong": p.TenPhong,
            "toa_nha": p.ToaNha,
            "suc_chua": p.SucChua,
            "kha_dung": (p.MaPhong not in phong_ban_ids) and (p.MaPhong not in phong_bao_tri_ids),
        }
        for p in q_phong.all()
    ]

    ds_thiet_bi = []
    for tb in db.query(ThietBi).filter(ThietBi.TrangThaiPhucVu == "HoatDong").all():
        dang_giu = (
            db.query(func.coalesce(func.sum(CTDangKyThietBi.SoLuongMuon), 0))
            .join(PhieuDangKy, CTDangKyThietBi.MaPhieu == PhieuDangKy.MaPhieu)
            .filter(
                CTDangKyThietBi.MaThietBi == tb.MaThietBi,
                PhieuDangKy.TrangThaiPhieu.in_(TRANG_THAI_GIU_CHO),
                PhieuDangKy.BatDauDuKien < ket_thuc,
                PhieuDangKy.KetThucDuKien > bat_dau,
            )
            .scalar()
        )

        dang_bao_tri = (
            db.query(func.coalesce(func.sum(BaoTri.SoLuongAnhHuong), 0))
            .filter(
                BaoTri.MaThietBi == tb.MaThietBi,
                BaoTri.TrangThaiBaoTri.in_(TRANG_THAI_BAO_TRI_KHOA),
                BaoTri.BatDauDuKien < ket_thuc,
                BaoTri.KetThucDuKien > bat_dau,
            )
            .scalar()
        )

        kha_dung_sl = max(0, tb.SoLuongTong - int(dang_giu) - int(dang_bao_tri))
        ds_thiet_bi.append(
            {
                "ma_thiet_bi": tb.MaThietBi,
                "ten_thiet_bi": tb.TenThietBi,
                "so_luong_tong": tb.SoLuongTong,
                "so_luong_kha_dung": kha_dung_sl,
                "don_vi_tinh": tb.DonViTinh,
            }
        )

    return {"phong_tu_hoc": ds_phong, "thiet_bi": ds_thiet_bi}


def create_booking(
    payload: TaoPhieuRequest,
    db: Session,
    current_user: Optional[NguoiDung] = None,
) -> dict:
    if not current_user:
        raise HTTPException(status_code=401, detail="Yêu cầu đăng nhập để tạo phiếu đăng ký.")
    if payload.ket_thuc_du_kien <= payload.bat_dau_du_kien:
        raise HTTPException(
            status_code=400, detail="Thời gian trả dự kiến phải sau thời gian nhận."
        )
    if not payload.danh_sach_phong and not payload.danh_sach_thiet_bi:
        raise HTTPException(
            status_code=400, detail="Phiếu phải chọn ít nhất 1 phòng hoặc 1 thiết bị."
        )

    if current_user.MaVaiTro in ("SINHVIEN", "GIANGVIEN"):
        if payload.ma_nguoi_muon and payload.ma_nguoi_muon != current_user.MaNguoiDung:
            raise HTTPException(
                status_code=403,
                detail="Bạn chỉ được phép tạo phiếu đăng ký thuộc về chính mình.",
            )
        ma_nguoi_muon = current_user.MaNguoiDung
    else:
        ma_nguoi_muon = payload.ma_nguoi_muon or current_user.MaNguoiDung

    phong_ids = [item.ma_phong for item in payload.danh_sach_phong]
    if len(phong_ids) != len(set(phong_ids)):
        raise HTTPException(status_code=400, detail="Danh sách phòng đăng ký bị trùng mã phòng.")
    thiet_bi_ids = [item.ma_thiet_bi for item in payload.danh_sach_thiet_bi]
    if len(thiet_bi_ids) != len(set(thiet_bi_ids)):
        raise HTTPException(status_code=400, detail="Danh sách thiết bị đăng ký bị trùng mã thiết bị.")

    try:
        nguoi_muon = (
            db.query(NguoiDung).filter(NguoiDung.MaNguoiDung == ma_nguoi_muon).first()
        )
        if not nguoi_muon or nguoi_muon.TrangThaiHoSo != "HoatDong":
            raise HTTPException(
                status_code=403, detail="Tài khoản không tồn tại hoặc đang bị tạm khóa."
            )
        if nguoi_muon.TrangThaiQuyenMuon != "DuocMuon":
            raise HTTPException(
                status_code=403,
                detail="Tài khoản đang bị hạn chế quyền mượn do có vi phạm chưa giải quyết.",
            )

        quy_dinh = (
            db.query(QuyDinhMuon)
            .filter(
                QuyDinhMuon.HieuLucTu <= datetime.now(),
                (QuyDinhMuon.HieuLucDen.is_(None)) | (QuyDinhMuon.HieuLucDen > datetime.now()),
            )
            .order_by(QuyDinhMuon.HieuLucTu.desc())
            .first()
        )
        if not quy_dinh:
            raise HTTPException(status_code=500, detail="Chưa cấu hình quy định mượn hiệu lực.")

        tong_tb_dat = sum(item.so_luong_muon for item in payload.danh_sach_thiet_bi)
        if tong_tb_dat > quy_dinh.SoThietBiToiDa:
            raise HTTPException(
                status_code=400,
                detail=f"Vượt định mức tối đa ({tong_tb_dat}/{quy_dinh.SoThietBiToiDa} thiết bị).",
            )

        for p_item in payload.danh_sach_phong:
            phong = (
                db.query(PhongTuHoc)
                .filter(PhongTuHoc.MaPhong == p_item.ma_phong)
                .with_for_update()
                .first()
            )
            if not phong or phong.TrangThaiPhucVu != "SanSang":
                raise HTTPException(
                    status_code=400, detail=f"Phòng {p_item.ma_phong} không sẵn sàng."
                )
            if p_item.so_nguoi_du_kien > phong.SucChua:
                raise HTTPException(
                    status_code=400,
                    detail=f"Số người vượt sức chứa phòng {phong.TenPhong} ({phong.SucChua} người).",
                )

            trung_lich = (
                db.query(CTDangKyPhong)
                .join(PhieuDangKy, CTDangKyPhong.MaPhieu == PhieuDangKy.MaPhieu)
                .filter(
                    CTDangKyPhong.MaPhong == p_item.ma_phong,
                    PhieuDangKy.TrangThaiPhieu.in_(TRANG_THAI_GIU_CHO),
                    PhieuDangKy.BatDauDuKien < payload.ket_thuc_du_kien,
                    PhieuDangKy.KetThucDuKien > payload.bat_dau_du_kien,
                )
                .first()
            )
            if trung_lich:
                raise HTTPException(
                    status_code=409,
                    detail=f"Phòng {phong.TenPhong} đã có người đặt trong khung giờ này.",
                )

            dang_bao_tri_phong = (
                db.query(BaoTri)
                .filter(
                    BaoTri.MaPhong == p_item.ma_phong,
                    BaoTri.TrangThaiBaoTri.in_(TRANG_THAI_BAO_TRI_KHOA),
                    BaoTri.BatDauDuKien < payload.ket_thuc_du_kien,
                    BaoTri.KetThucDuKien > payload.bat_dau_du_kien,
                )
                .first()
            )
            if dang_bao_tri_phong:
                raise HTTPException(
                    status_code=409,
                    detail=f"Phòng {phong.TenPhong} đang có lịch bảo trì trong khung giờ này.",
                )

        for tb_item in payload.danh_sach_thiet_bi:
            tb = (
                db.query(ThietBi)
                .filter(ThietBi.MaThietBi == tb_item.ma_thiet_bi)
                .with_for_update()
                .first()
            )
            if not tb or tb.TrangThaiPhucVu != "HoatDong":
                raise HTTPException(
                    status_code=400, detail=f"Thiết bị {tb_item.ma_thiet_bi} không hoạt động."
                )

            dang_giu = (
                db.query(func.coalesce(func.sum(CTDangKyThietBi.SoLuongMuon), 0))
                .join(PhieuDangKy, CTDangKyThietBi.MaPhieu == PhieuDangKy.MaPhieu)
                .filter(
                    CTDangKyThietBi.MaThietBi == tb.MaThietBi,
                    PhieuDangKy.TrangThaiPhieu.in_(TRANG_THAI_GIU_CHO),
                    PhieuDangKy.BatDauDuKien < payload.ket_thuc_du_kien,
                    PhieuDangKy.KetThucDuKien > payload.bat_dau_du_kien,
                )
                .scalar()
            )

            dang_bao_tri = (
                db.query(func.coalesce(func.sum(BaoTri.SoLuongAnhHuong), 0))
                .filter(
                    BaoTri.MaThietBi == tb.MaThietBi,
                    BaoTri.TrangThaiBaoTri.in_(TRANG_THAI_BAO_TRI_KHOA),
                    BaoTri.BatDauDuKien < payload.ket_thuc_du_kien,
                    BaoTri.KetThucDuKien > payload.bat_dau_du_kien,
                )
                .scalar()
            )

            kha_dung = tb.SoLuongTong - int(dang_giu) - int(dang_bao_tri)
            if tb_item.so_luong_muon > kha_dung:
                raise HTTPException(
                    status_code=409,
                    detail=f"Thiết bị {tb.TenThietBi} chỉ còn {max(0, kha_dung)} {tb.DonViTinh} khả dụng.",
                )

        ma_phieu = gen_id("PDK")
        db.add(
            PhieuDangKy(
                MaPhieu=ma_phieu,
                MaNguoiMuon=ma_nguoi_muon,
                MaQuyDinh=quy_dinh.MaQuyDinh,
                BatDauDuKien=payload.bat_dau_du_kien,
                KetThucDuKien=payload.ket_thuc_du_kien,
                MucDich=payload.muc_dich,
                TrangThaiPhieu="ChoDuyet",
            )
        )
        db.flush()

        for p_item in payload.danh_sach_phong:
            db.add(
                CTDangKyPhong(
                    MaPhieu=ma_phieu,
                    MaPhong=p_item.ma_phong,
                    SoNguoiDuKien=p_item.so_nguoi_du_kien,
                    TrangThaiChiTiet="TamGiu",
                )
            )
        for tb_item in payload.danh_sach_thiet_bi:
            db.add(
                CTDangKyThietBi(
                    MaPhieu=ma_phieu,
                    MaThietBi=tb_item.ma_thiet_bi,
                    SoLuongMuon=tb_item.so_luong_muon,
                    TrangThaiChiTiet="TamGiu",
                )
            )

        log_action(
            db=db,
            ma_nguoi_thao_tac=current_user.MaNguoiDung,
            ten_doi_tuong="PHIEU_DANG_KY",
            ma_ban_ghi=ma_phieu,
            hanh_dong="CREATE",
            gia_tri_sau={
                "ma_nguoi_muon": ma_nguoi_muon,
                "trang_thai": "ChoDuyet",
            },
        )
        db.commit()
        return {
            "message": "Đăng ký thành công, phiếu đang chờ cán bộ phê duyệt.",
            "ma_phieu": ma_phieu,
            "trang_thai": "ChoDuyet",
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi hệ thống: {str(e)}")


def list_bookings(db: Session, current_user: Optional[NguoiDung] = None) -> list[dict]:
    if not current_user:
        raise HTTPException(status_code=401, detail="Yêu cầu đăng nhập.")
    q = (
        db.query(PhieuDangKy, NguoiDung.HoTen, NguoiDung.TrangThaiQuyenMuon)
        .join(NguoiDung, PhieuDangKy.MaNguoiMuon == NguoiDung.MaNguoiDung)
    )
    if current_user.MaVaiTro not in ("ADMIN", "CANBO"):
        q = q.filter(PhieuDangKy.MaNguoiMuon == current_user.MaNguoiDung)
    phieus = q.order_by(PhieuDangKy.NgayDangKy.desc()).all()

    ket_qua = []
    for p, ho_ten, quyen_muon in phieus:
        tai_nguyen = []
        ds_p = (
            db.query(CTDangKyPhong, PhongTuHoc.TenPhong)
            .join(PhongTuHoc, CTDangKyPhong.MaPhong == PhongTuHoc.MaPhong)
            .filter(CTDangKyPhong.MaPhieu == p.MaPhieu)
            .all()
        )
        for ct_p, ten_p in ds_p:
            tai_nguyen.append(f"Phòng: {ten_p} ({ct_p.SoNguoiDuKien} người)")

        ds_tb = (
            db.query(CTDangKyThietBi, ThietBi.TenThietBi)
            .join(ThietBi, CTDangKyThietBi.MaThietBi == ThietBi.MaThietBi)
            .filter(CTDangKyThietBi.MaPhieu == p.MaPhieu)
            .all()
        )
        chi_tiet_tb = []
        for ct_tb, ten_tb in ds_tb:
            tai_nguyen.append(f"Thiết bị: {ten_tb} (x{ct_tb.SoLuongMuon})")
            chi_tiet_tb.append(
                {
                    "ma_ct_thiet_bi": ct_tb.MaCTThietBi,
                    "ten_thiet_bi": ten_tb,
                    "so_luong_muon": ct_tb.SoLuongMuon,
                }
            )

        ket_qua.append(
            {
                "ma_phieu": p.MaPhieu,
                "ma_nguoi_muon": p.MaNguoiMuon,
                "nguoi_muon": ho_ten,
                "quyen_muon": quyen_muon,
                "bat_dau": p.BatDauDuKien.isoformat(),
                "ket_thuc": p.KetThucDuKien.isoformat(),
                "muc_dich": p.MucDich,
                "trang_thai": p.TrangThaiPhieu,
                "ly_do_huy": p.LyDoHuy,
                "ly_do_tu_choi": p.LyDoTuChoi,
                "tai_nguyen": tai_nguyen,
                "chi_tiet_thiet_bi": chi_tiet_tb,
            }
        )
    return ket_qua


def cancel_booking(
    ma_phieu: str,
    payload: HuyPhieuRequest,
    db: Session,
    current_user: Optional[NguoiDung] = None,
) -> dict:
    if not current_user:
        raise HTTPException(status_code=401, detail="Yêu cầu đăng nhập để hủy phiếu.")
    try:
        phieu = (
            db.query(PhieuDangKy)
            .filter(PhieuDangKy.MaPhieu == ma_phieu)
            .with_for_update()
            .first()
        )
        if not phieu:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiếu đăng ký.")
        if (
            current_user.MaVaiTro not in ("ADMIN", "CANBO")
            and phieu.MaNguoiMuon != current_user.MaNguoiDung
        ):
            raise HTTPException(
                status_code=403,
                detail="Bạn chỉ được phép hủy phiếu đăng ký thuộc về mình.",
            )
        if phieu.TrangThaiPhieu not in ["ChoDuyet", "DaDuyet"]:
            raise HTTPException(
                status_code=400,
                detail="Chỉ có thể hủy phiếu ở trạng thái Chờ duyệt hoặc Đã duyệt.",
            )

        trang_thai_cu = phieu.TrangThaiPhieu
        phieu.TrangThaiPhieu = "DaHuy"
        phieu.LyDoHuy = payload.ly_do_huy
        db.query(CTDangKyPhong).filter(CTDangKyPhong.MaPhieu == ma_phieu).update(
            {"TrangThaiChiTiet": "DaGiaiPhong"}
        )
        db.query(CTDangKyThietBi).filter(CTDangKyThietBi.MaPhieu == ma_phieu).update(
            {"TrangThaiChiTiet": "DaGiaiPhong"}
        )
        log_action(
            db=db,
            ma_nguoi_thao_tac=current_user.MaNguoiDung,
            ten_doi_tuong="PHIEU_DANG_KY",
            ma_ban_ghi=ma_phieu,
            hanh_dong="CANCEL",
            gia_tri_truoc={"TrangThaiPhieu": trang_thai_cu},
            gia_tri_sau={"TrangThaiPhieu": "DaHuy", "LyDoHuy": payload.ly_do_huy},
        )
        db.commit()
        return {"message": f"Đã hủy phiếu {ma_phieu} và giải phóng tài nguyên."}
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi hủy phiếu: {str(e)}")


def review_booking(
    ma_phieu: str,
    payload: DuyetPhieuRequest,
    db: Session,
    current_user: Optional[NguoiDung] = None,
) -> dict:
    if not current_user or current_user.MaVaiTro not in ("ADMIN", "CANBO"):
        raise HTTPException(
            status_code=403, detail="Chỉ Cán bộ quản lý hoặc Admin mới được duyệt phiếu."
        )
    try:
        phieu = (
            db.query(PhieuDangKy)
            .filter(PhieuDangKy.MaPhieu == ma_phieu)
            .with_for_update()
            .first()
        )
        if not phieu:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiếu.")
        if phieu.TrangThaiPhieu != "ChoDuyet":
            raise HTTPException(
                status_code=400, detail="Phiếu này không ở trạng thái Chờ duyệt."
            )

        phieu.MaNguoiDuyet = current_user.MaNguoiDung
        phieu.ThoiDiemDuyet = datetime.now()

        if payload.chap_thuan:
            phieu.TrangThaiPhieu = "DaDuyet"
            db.query(CTDangKyPhong).filter(CTDangKyPhong.MaPhieu == ma_phieu).update(
                {"TrangThaiChiTiet": "DaDuyet"}
            )
            db.query(CTDangKyThietBi).filter(CTDangKyThietBi.MaPhieu == ma_phieu).update(
                {"TrangThaiChiTiet": "DaDuyet"}
            )
            noi_dung_tb = (
                f"Phiếu {ma_phieu} của bạn đã được phê duyệt. Mã check-in QR: {ma_phieu}."
            )
            msg = f"Đã phê duyệt phiếu {ma_phieu} và sinh mã QR check-in."
        else:
            if not payload.ly_do_tu_choi:
                raise HTTPException(status_code=400, detail="Vui lòng nhập lý do từ chối.")
            phieu.TrangThaiPhieu = "TuChoi"
            phieu.LyDoTuChoi = payload.ly_do_tu_choi
            db.query(CTDangKyPhong).filter(CTDangKyPhong.MaPhieu == ma_phieu).update(
                {"TrangThaiChiTiet": "DaGiaiPhong"}
            )
            db.query(CTDangKyThietBi).filter(CTDangKyThietBi.MaPhieu == ma_phieu).update(
                {"TrangThaiChiTiet": "DaGiaiPhong"}
            )
            noi_dung_tb = f"Phiếu {ma_phieu} bị từ chối. Lý do: {payload.ly_do_tu_choi}."
            msg = f"Đã từ chối phiếu {ma_phieu} và giải phóng tài nguyên."

        log_action(
            db=db,
            ma_nguoi_thao_tac=current_user.MaNguoiDung,
            ten_doi_tuong="PHIEU_DANG_KY",
            ma_ban_ghi=ma_phieu,
            hanh_dong="APPROVE" if payload.chap_thuan else "REJECT",
            gia_tri_truoc={"TrangThaiPhieu": "ChoDuyet"},
            gia_tri_sau={"TrangThaiPhieu": phieu.TrangThaiPhieu},
        )
        db.commit()

        try:
            db.add(
                ThongBao(
                    MaThongBao=gen_id("TB"),
                    MaNguoiNhan=phieu.MaNguoiMuon,
                    MaPhieu=ma_phieu,
                    LoaiThongBao="KET_QUA_DUYET",
                    NoiDung=noi_dung_tb,
                )
            )
            db.commit()
        except Exception:
            db.rollback()

        return {"message": msg, "qr_code": ma_phieu if payload.chap_thuan else None}
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi duyệt phiếu: {str(e)}")


def checkin_booking(
    ma_phieu: str,
    payload: CheckInRequest,
    db: Session,
    current_user: Optional[NguoiDung] = None,
) -> dict:
    if not current_user or current_user.MaVaiTro not in ("ADMIN", "CANBO"):
        raise HTTPException(
            status_code=403, detail="Chỉ Cán bộ quản lý hoặc Admin mới được check-in bàn giao."
        )
    try:
        phieu = (
            db.query(PhieuDangKy)
            .filter(PhieuDangKy.MaPhieu == ma_phieu)
            .with_for_update()
            .first()
        )
        if not phieu:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiếu.")
        if phieu.TrangThaiPhieu != "DaDuyet":
            raise HTTPException(
                status_code=400,
                detail="Chỉ check-in được phiếu đã được phê duyệt (DaDuyet).",
            )

        ma_cb = current_user.MaNguoiDung
        ma_bb = gen_id("BBG")
        db.add(
            BienBanGiaoNhan(
                MaBienBan=ma_bb,
                MaPhieu=ma_phieu,
                LoaiBienBan="GIAO",
                ThoiDiemThucTe=datetime.now(),
                MaCanBoXacNhan=ma_cb,
                MaNguoiNhanTra=phieu.MaNguoiMuon,
                GhiChu=payload.ghi_chu,
            )
        )
        db.flush()

        for ct_p in db.query(CTDangKyPhong).filter(CTDangKyPhong.MaPhieu == ma_phieu).all():
            ct_p.TrangThaiChiTiet = "DaGiao"
            db.add(
                CTBienBan(
                    MaBienBan=ma_bb,
                    MaCTPhong=ct_p.MaCTPhong,
                    SoLuongThucTe=1,
                    SoLuongHuHong=0,
                    TinhTrang="Nguyên vẹn",
                )
            )

        for ct_tb in db.query(CTDangKyThietBi).filter(CTDangKyThietBi.MaPhieu == ma_phieu).all():
            ct_tb.TrangThaiChiTiet = "DaGiao"
            db.add(
                CTBienBan(
                    MaBienBan=ma_bb,
                    MaCTThietBi=ct_tb.MaCTThietBi,
                    SoLuongThucTe=ct_tb.SoLuongMuon,
                    SoLuongHuHong=0,
                    TinhTrang="Bình thường",
                )
            )

        phieu.TrangThaiPhieu = "DangSuDung"
        log_action(
            db=db,
            ma_nguoi_thao_tac=current_user.MaNguoiDung,
            ten_doi_tuong="PHIEU_DANG_KY",
            ma_ban_ghi=ma_phieu,
            hanh_dong="CHECKIN",
            gia_tri_truoc={"TrangThaiPhieu": "DaDuyet"},
            gia_tri_sau={"TrangThaiPhieu": "DangSuDung", "MaBienBan": ma_bb},
        )
        db.commit()
        return {"message": f"Check-in thành công! Đã lập biên bản giao {ma_bb}."}
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi check-in: {str(e)}")


def checkout_booking(
    ma_phieu: str,
    payload: CheckOutRequest,
    db: Session,
    current_user: Optional[NguoiDung] = None,
) -> dict:
    if not current_user or current_user.MaVaiTro not in ("ADMIN", "CANBO"):
        raise HTTPException(
            status_code=403, detail="Chỉ Cán bộ quản lý hoặc Admin mới được check-out thu hồi."
        )
    try:
        phieu = (
            db.query(PhieuDangKy)
            .filter(PhieuDangKy.MaPhieu == ma_phieu)
            .with_for_update()
            .first()
        )
        if not phieu:
            raise HTTPException(status_code=404, detail="Không tìm thấy phiếu.")
        if phieu.TrangThaiPhieu != "DangSuDung":
            raise HTTPException(
                status_code=400,
                detail="Chỉ check-out được phiếu đang sử dụng (DangSuDung).",
            )

        ma_cb = current_user.MaNguoiDung
        now = datetime.now()
        ma_bb = gen_id("BBT")
        db.add(
            BienBanGiaoNhan(
                MaBienBan=ma_bb,
                MaPhieu=ma_phieu,
                LoaiBienBan="THUHOI",
                ThoiDiemThucTe=now,
                MaCanBoXacNhan=ma_cb,
                MaNguoiNhanTra=phieu.MaNguoiMuon,
                GhiChu=payload.ghi_chu,
            )
        )
        db.flush()

        for ct_p in db.query(CTDangKyPhong).filter(CTDangKyPhong.MaPhieu == ma_phieu).all():
            ct_p.TrangThaiChiTiet = "HoanTat"
            db.add(
                CTBienBan(
                    MaBienBan=ma_bb,
                    MaCTPhong=ct_p.MaCTPhong,
                    SoLuongThucTe=1,
                    SoLuongHuHong=0,
                    TinhTrang="Đã trả phòng sạch sẽ",
                )
            )

        map_tra = {item.ma_ct_thiet_bi: item for item in payload.danh_sach_thiet_bi_tra}
        co_vi_pham = False
        canh_bao_list = []

        if now > phieu.KetThucDuKien:
            gio_tre = math.ceil((now - phieu.KetThucDuKien).total_seconds() / 3600)
            qd = db.query(QuyDinhMuon).filter(QuyDinhMuon.MaQuyDinh == phieu.MaQuyDinh).first()
            don_gia_phat = float(qd.PhatTraTreMoiGio) if qd else 20000.0
            tien_phat = gio_tre * don_gia_phat
            db.add(
                ViPham(
                    MaViPham=gen_id("VP"),
                    MaPhieu=ma_phieu,
                    LoaiViPham="Trả trễ",
                    NoiDung=(
                        f"Trả tài nguyên trễ {gio_tre} giờ so với hạn "
                        f"{phieu.KetThucDuKien.strftime('%H:%M %d/%m/%Y')}"
                    ),
                    SoTienPhaiThu=tien_phat,
                    TrangThaiXuLy="ChoXuLy",
                    MaCanBoXuLy=ma_cb,
                )
            )
            co_vi_pham = True
            canh_bao_list.append(
                f"Lập biên bản trả trễ {gio_tre} giờ (Phạt: {tien_phat:,.0f}đ)"
            )

        for ct_tb in db.query(CTDangKyThietBi).filter(CTDangKyThietBi.MaPhieu == ma_phieu).all():
            ct_tb.TrangThaiChiTiet = "HoanTat"
            item_tra = map_tra.get(ct_tb.MaCTThietBi)
            sl_hong = item_tra.so_luong_hu_hong if item_tra else 0
            if sl_hong > ct_tb.SoLuongMuon:
                raise HTTPException(
                    status_code=400,
                    detail="Số lượng hư hỏng không được lớn hơn số lượng mượn.",
                )

            ct_bb = CTBienBan(
                MaBienBan=ma_bb,
                MaCTThietBi=ct_tb.MaCTThietBi,
                SoLuongThucTe=ct_tb.SoLuongMuon,
                SoLuongHuHong=sl_hong,
                TinhTrang="Hư hỏng" if sl_hong > 0 else "Bình thường",
                MoTaChiTiet=item_tra.mo_ta if item_tra else None,
            )
            db.add(ct_bb)
            db.flush()

            if sl_hong > 0:
                tb_obj = db.query(ThietBi).filter(ThietBi.MaThietBi == ct_tb.MaThietBi).first()
                ten_tb = tb_obj.TenThietBi if tb_obj else ct_tb.MaThietBi
                ma_vp = gen_id("VP")
                tien_den_bu = sl_hong * 250000
                db.add(
                    ViPham(
                        MaViPham=ma_vp,
                        MaPhieu=ma_phieu,
                        MaCTBienBan=ct_bb.MaCTBienBan,
                        LoaiViPham="Hư hỏng",
                        NoiDung=f"Làm hư hỏng {sl_hong} {ten_tb} khi trả đồ",
                        SoLuongAnhHuong=sl_hong,
                        SoTienPhaiThu=tien_den_bu,
                        TrangThaiXuLy="ChoXuLy",
                        MaCanBoXuLy=ma_cb,
                    )
                )
                db.flush()
                db.add(
                    BaoTri(
                        MaBaoTri=gen_id("BT"),
                        MaThietBi=ct_tb.MaThietBi,
                        MaViPham=ma_vp,
                        LoaiBaoTri="Đột xuất",
                        NoiDung=f"Sửa chữa {sl_hong} {ten_tb} hư hỏng từ phiếu {ma_phieu}",
                        SoLuongAnhHuong=sl_hong,
                        BatDauDuKien=now,
                        KetThucDuKien=now + timedelta(days=3),
                        TrangThaiBaoTri="ChoXuLy",
                        MaCanBoPhuTrach=ma_cb,
                    )
                )
                co_vi_pham = True
                canh_bao_list.append(
                    f"Lập biên bản hư hỏng {sl_hong} {ten_tb} & tự động tạo phiếu bảo trì"
                )

        phieu.TrangThaiPhieu = "DaHoanThanh"
        phieu.ThoiDiemHoanTat = now

        if co_vi_pham:
            nguoi_muon = (
                db.query(NguoiDung).filter(NguoiDung.MaNguoiDung == phieu.MaNguoiMuon).first()
            )
            if nguoi_muon:
                nguoi_muon.TrangThaiQuyenMuon = "BiHanChe"

        log_action(
            db=db,
            ma_nguoi_thao_tac=current_user.MaNguoiDung,
            ten_doi_tuong="PHIEU_DANG_KY",
            ma_ban_ghi=ma_phieu,
            hanh_dong="CHECKOUT",
            gia_tri_truoc={"TrangThaiPhieu": "DangSuDung"},
            gia_tri_sau={
                "TrangThaiPhieu": "DaHoanThanh",
                "MaBienBan": ma_bb,
                "co_vi_pham": co_vi_pham,
            },
        )
        db.commit()
        return {
            "message": f"Check-out hoàn tất! Biên bản thu hồi: {ma_bb}.",
            "co_vi_pham": co_vi_pham,
            "chi_tiet_xu_ly": canh_bao_list,
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi check-out: {str(e)}")


def list_violations(db: Session) -> list[dict]:
    rows = (
        db.query(ViPham, PhieuDangKy.MaNguoiMuon, NguoiDung.HoTen)
        .join(PhieuDangKy, ViPham.MaPhieu == PhieuDangKy.MaPhieu)
        .join(NguoiDung, PhieuDangKy.MaNguoiMuon == NguoiDung.MaNguoiDung)
        .order_by(ViPham.NgayLap.desc())
        .all()
    )
    return [
        {
            "ma_vi_pham": vp.MaViPham,
            "ma_phieu": vp.MaPhieu,
            "nguoi_vi_pham": ho_ten,
            "loai_vi_pham": vp.LoaiViPham,
            "noi_dung": vp.NoiDung,
            "so_tien_phai_thu": float(vp.SoTienPhaiThu),
            "so_tien_da_thu": float(vp.SoTienDaThu),
            "ma_bien_lai": vp.MaBienLai,
            "trang_thai": vp.TrangThaiXuLy,
        }
        for vp, _, ho_ten in rows
    ]


def resolve_violation(
    ma_vi_pham: str,
    payload: GiaiQuyetViPhamRequest,
    db: Session,
    current_user: Optional[NguoiDung] = None,
) -> dict:
    if not current_user or current_user.MaVaiTro not in ("ADMIN", "CANBO"):
        raise HTTPException(
            status_code=403, detail="Chỉ Cán bộ quản lý hoặc Admin mới được giải quyết vi phạm."
        )
    try:
        vp = (
            db.query(ViPham)
            .filter(ViPham.MaViPham == ma_vi_pham)
            .with_for_update()
            .first()
        )
        if not vp:
            raise HTTPException(status_code=404, detail="Không tìm thấy biên bản vi phạm.")
        if vp.TrangThaiXuLy == "DaGiaiQuyet":
            raise HTTPException(
                status_code=400, detail="Biên bản này đã được giải quyết trước đó."
            )

        vp.SoTienDaThu = vp.SoTienPhaiThu
        vp.MaBienLai = payload.ma_bien_lai
        vp.TrangThaiXuLy = "DaGiaiQuyet"
        vp.NgayGiaiQuyet = datetime.now()
        vp.MaCanBoXuLy = current_user.MaNguoiDung
        db.flush()

        phieu = db.query(PhieuDangKy).filter(PhieuDangKy.MaPhieu == vp.MaPhieu).first()
        con_no = (
            db.query(ViPham)
            .join(PhieuDangKy, ViPham.MaPhieu == PhieuDangKy.MaPhieu)
            .filter(
                PhieuDangKy.MaNguoiMuon == phieu.MaNguoiMuon,
                ViPham.TrangThaiXuLy != "DaGiaiQuyet",
            )
            .count()
        )

        mo_khoa = False
        if con_no == 0:
            nguoi_muon = (
                db.query(NguoiDung).filter(NguoiDung.MaNguoiDung == phieu.MaNguoiMuon).first()
            )
            if nguoi_muon:
                nguoi_muon.TrangThaiQuyenMuon = "DuocMuon"
                mo_khoa = True

        log_action(
            db=db,
            ma_nguoi_thao_tac=current_user.MaNguoiDung,
            ten_doi_tuong="VI_PHAM",
            ma_ban_ghi=ma_vi_pham,
            hanh_dong="RESOLVE",
            gia_tri_sau={"MaBienLai": payload.ma_bien_lai, "MoKhoaQuyenMuon": mo_khoa},
        )
        db.commit()
        return {
            "message": f"Đã xác nhận biên lai {payload.ma_bien_lai}."
            + (" Đã tự động mở khóa quyền mượn cho sinh viên!" if mo_khoa else "")
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý vi phạm: {str(e)}")
