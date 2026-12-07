"""Dịch vụ nghiệp vụ Phân hệ 3 & 4: Kho phòng/thiết bị, Bảo trì, Đánh giá & Báo cáo."""

import csv
import io
from datetime import datetime
from typing import Optional
from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.utils import gen_id
from app.models import (
    BaoTri,
    CanhBao,
    DanhGia,
    LoaiThietBi,
    NguoiDung,
    PhieuDangKy,
    PhongTuHoc,
    ThietBi,
    ViPham,
)
from app.services.audit_service import log_action
from app.schemas.management_schema import (
    GuiDanhGiaRequest,
    NghiemThuBaoTriRequest,
    TaoBaoTriRequest,
    ThemPhongRequest,
    ThemThietBiRequest,
)


def add_room(
    payload: ThemPhongRequest,
    db: Session,
    current_user: Optional[NguoiDung] = None,
) -> dict:
    if not current_user or current_user.MaVaiTro not in ("ADMIN", "CANBO"):
        raise HTTPException(
            status_code=403, detail="Chỉ Cán bộ quản lý hoặc Admin mới được thêm phòng."
        )
    if db.query(PhongTuHoc).filter(PhongTuHoc.MaPhong == payload.ma_phong).first():
        raise HTTPException(status_code=400, detail="Mã phòng này đã tồn tại.")
    db.add(
        PhongTuHoc(
            MaPhong=payload.ma_phong,
            TenPhong=payload.ten_phong,
            ToaNha=payload.toa_nha,
            Tang=payload.tang,
            SucChua=payload.suc_chua,
            TrangThaiPhucVu="SanSang",
        )
    )
    log_action(
        db=db,
        ma_nguoi_thao_tac=current_user.MaNguoiDung,
        ten_doi_tuong="PHONG_TU_HOC",
        ma_ban_ghi=payload.ma_phong,
        hanh_dong="CREATE",
        gia_tri_sau={"TenPhong": payload.ten_phong, "SucChua": payload.suc_chua},
    )
    db.commit()
    return {"message": f"Đã thêm mới phòng {payload.ten_phong}."}


def add_device(
    payload: ThemThietBiRequest,
    db: Session,
    current_user: Optional[NguoiDung] = None,
) -> dict:
    if not current_user or current_user.MaVaiTro not in ("ADMIN", "CANBO"):
        raise HTTPException(
            status_code=403, detail="Chỉ Cán bộ quản lý hoặc Admin mới được nhập kho thiết bị."
        )
    if db.query(ThietBi).filter(ThietBi.MaThietBi == payload.ma_thiet_bi).first():
        raise HTTPException(status_code=400, detail="Mã thiết bị này đã tồn tại.")
    if not db.query(LoaiThietBi).filter(LoaiThietBi.MaLoaiThietBi == payload.ma_loai_thiet_bi).first():
        raise HTTPException(
            status_code=400, detail=f"Loại thiết bị {payload.ma_loai_thiet_bi} không tồn tại."
        )
    db.add(
        ThietBi(
            MaThietBi=payload.ma_thiet_bi,
            MaLoaiThietBi=payload.ma_loai_thiet_bi,
            TenThietBi=payload.ten_thiet_bi,
            ViTriLuuTru=payload.vi_tri_luu_tru,
            DonViTinh=payload.don_vi_tinh,
            SoLuongTong=payload.so_luong_tong,
            TrangThaiPhucVu="HoatDong",
        )
    )
    log_action(
        db=db,
        ma_nguoi_thao_tac=current_user.MaNguoiDung,
        ten_doi_tuong="THIET_BI",
        ma_ban_ghi=payload.ma_thiet_bi,
        hanh_dong="CREATE",
        gia_tri_sau={"TenThietBi": payload.ten_thiet_bi, "SoLuongTong": payload.so_luong_tong},
    )
    db.commit()
    return {
        "message": f"Đã nhập kho {payload.ten_thiet_bi} ({payload.so_luong_tong} {payload.don_vi_tinh})."
    }


def create_maintenance(
    payload: TaoBaoTriRequest,
    db: Session,
    current_user: Optional[NguoiDung] = None,
) -> dict:
    if not current_user or current_user.MaVaiTro not in ("ADMIN", "CANBO"):
        raise HTTPException(
            status_code=403, detail="Chỉ Cán bộ quản lý hoặc Admin mới được lập lịch bảo trì."
        )
    if payload.ket_thuc_du_kien <= payload.bat_dau_du_kien:
        raise HTTPException(
            status_code=400, detail="Thời gian kết thúc bảo trì phải sau thời gian bắt đầu."
        )

    ma_phong = None
    ma_tb = None
    sl = 1
    if payload.loai_doi_tuong == "PHONG":
        p = db.query(PhongTuHoc).filter(PhongTuHoc.MaPhong == payload.ma_doi_tuong).first()
        if not p:
            raise HTTPException(
                status_code=404, detail=f"Không tìm thấy mã phòng {payload.ma_doi_tuong}."
            )
        ma_phong = p.MaPhong
    elif payload.loai_doi_tuong == "THIET_BI":
        tb = db.query(ThietBi).filter(ThietBi.MaThietBi == payload.ma_doi_tuong).first()
        if not tb:
            raise HTTPException(
                status_code=404, detail=f"Không tìm thấy mã thiết bị {payload.ma_doi_tuong}."
            )
        if payload.so_luong_anh_huong > tb.SoLuongTong:
            raise HTTPException(
                status_code=400,
                detail=f"Số lượng bảo trì vượt quá tổng tồn kho ({tb.SoLuongTong}).",
            )
        ma_tb = tb.MaThietBi
        sl = payload.so_luong_anh_huong
    else:
        raise HTTPException(
            status_code=400, detail="Loại đối tượng bảo trì chỉ chấp nhận PHONG hoặc THIET_BI."
        )

    ma_bt = gen_id("BT")
    db.add(
        BaoTri(
            MaBaoTri=ma_bt,
            MaPhong=ma_phong,
            MaThietBi=ma_tb,
            LoaiBaoTri="Định kỳ",
            NoiDung=payload.noi_dung,
            SoLuongAnhHuong=sl,
            BatDauDuKien=payload.bat_dau_du_kien,
            KetThucDuKien=payload.ket_thuc_du_kien,
            TrangThaiBaoTri="ChoXuLy",
            MaCanBoPhuTrach=current_user.MaNguoiDung,
        )
    )
    log_action(
        db=db,
        ma_nguoi_thao_tac=current_user.MaNguoiDung,
        ten_doi_tuong="BAO_TRI",
        ma_ban_ghi=ma_bt,
        hanh_dong="CREATE",
        gia_tri_sau={"loai_doi_tuong": payload.loai_doi_tuong, "ma_doi_tuong": payload.ma_doi_tuong},
    )
    db.commit()
    return {
        "message": f"Đã lập lịch bảo trì định kỳ ({ma_bt}) và khóa khả dụng tài nguyên trong khung giờ này."
    }


def list_maintenances(db: Session) -> list[dict]:
    items = db.query(BaoTri).order_by(BaoTri.BatDauDuKien.desc()).all()
    return [
        {
            "ma_bao_tri": bt.MaBaoTri,
            "doi_tuong": bt.MaPhong or bt.MaThietBi,
            "loai_bao_tri": bt.LoaiBaoTri,
            "noi_dung": bt.NoiDung,
            "so_luong_anh_huong": bt.SoLuongAnhHuong,
            "trang_thai": bt.TrangThaiBaoTri,
            "ket_qua_nghiem_thu": bt.KetQuaNghiemThu,
        }
        for bt in items
    ]


def complete_maintenance(
    ma_bao_tri: str,
    payload: NghiemThuBaoTriRequest,
    db: Session,
    current_user: Optional[NguoiDung] = None,
) -> dict:
    if not current_user or current_user.MaVaiTro not in ("ADMIN", "CANBO"):
        raise HTTPException(
            status_code=403, detail="Chỉ Cán bộ quản lý hoặc Admin mới được nghiệm thu bảo trì."
        )
    bt = (
        db.query(BaoTri)
        .filter(BaoTri.MaBaoTri == ma_bao_tri)
        .with_for_update()
        .first()
    )
    if not bt:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu bảo trì.")
    if bt.TrangThaiBaoTri == "DaNghiemThu":
        raise HTTPException(status_code=400, detail="Phiếu bảo trì này đã được nghiệm thu.")

    bt.TrangThaiBaoTri = "DaNghiemThu"
    bt.NgayNghiemThu = datetime.now()
    bt.KetQuaNghiemThu = payload.ket_qua_nghiem_thu
    log_action(
        db=db,
        ma_nguoi_thao_tac=current_user.MaNguoiDung,
        ten_doi_tuong="BAO_TRI",
        ma_ban_ghi=ma_bao_tri,
        hanh_dong="COMPLETE",
        gia_tri_sau={"TrangThaiBaoTri": "DaNghiemThu"},
    )
    db.commit()
    return {
        "message": f"Đã nghiệm thu xong phiếu {ma_bao_tri} và khôi phục số lượng khả dụng vào kho!"
    }


def submit_review(
    payload: GuiDanhGiaRequest,
    db: Session,
    current_user: Optional[NguoiDung] = None,
) -> dict:
    if not current_user:
        raise HTTPException(status_code=401, detail="Yêu cầu đăng nhập để gửi đánh giá.")
    if payload.ma_nguoi_danh_gia and payload.ma_nguoi_danh_gia != current_user.MaNguoiDung:
        raise HTTPException(
            status_code=403, detail="Bạn chỉ được gửi đánh giá bằng tài khoản của chính mình."
        )
    phieu = db.query(PhieuDangKy).filter(PhieuDangKy.MaPhieu == payload.ma_phieu).first()
    if not phieu:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiếu đăng ký.")
    if phieu.MaNguoiMuon != current_user.MaNguoiDung:
        raise HTTPException(
            status_code=403, detail="Bạn chỉ được đánh giá phiếu đăng ký thuộc về mình."
        )
    if phieu.TrangThaiPhieu != "DaHoanThanh":
        raise HTTPException(
            status_code=400, detail="Chỉ có thể đánh giá các phiếu đã hoàn thành trả đồ."
        )
    if db.query(DanhGia).filter(DanhGia.MaPhieu == payload.ma_phieu).first():
        raise HTTPException(status_code=400, detail="Phiếu này đã được đánh giá trước đó.")

    ma_dg = gen_id("DG")
    db.add(
        DanhGia(
            MaDanhGia=ma_dg,
            MaPhieu=payload.ma_phieu,
            MaNguoiDanhGia=current_user.MaNguoiDung,
            Diem=payload.diem,
            NoiDung=payload.noi_dung,
        )
    )
    db.flush()

    canh_bao_msg = ""
    if payload.diem <= 2:
        db.add(
            CanhBao(
                MaCanhBao=gen_id("CB"),
                MaDanhGia=ma_dg,
                NoiDungCanhBao=f"Đánh giá thấp ({payload.diem} sao) từ phiếu {payload.ma_phieu}: {payload.noi_dung}",
                TrangThaiXacMinh="ChuaXacMinh",
            )
        )
        canh_bao_msg = " Hệ thống đã tự động sinh cảnh báo sự cố tới Cán bộ quản lý."

    db.commit()
    return {"message": f"Cảm ơn bạn đã gửi đánh giá {payload.diem} sao!{canh_bao_msg}"}


def verify_warning(
    ma_canh_bao: str,
    db: Session,
    current_user: Optional[NguoiDung] = None,
) -> dict:
    if not current_user or current_user.MaVaiTro not in ("ADMIN", "CANBO"):
        raise HTTPException(
            status_code=403, detail="Chỉ Cán bộ quản lý hoặc Admin mới được xác minh cảnh báo."
        )
    cb = db.query(CanhBao).filter(CanhBao.MaCanhBao == ma_canh_bao).first()
    if not cb:
        raise HTTPException(status_code=404, detail="Không tìm thấy cảnh báo.")
    cb.TrangThaiXacMinh = "DaXacMinh"
    cb.MaCanBoXacMinh = current_user.MaNguoiDung
    cb.ThoiDiemXacMinh = datetime.now()
    cb.KetQuaXacMinh = "Cán bộ kỹ thuật đã tiếp nhận và kiểm tra hiện trường"
    log_action(
        db=db,
        ma_nguoi_thao_tac=current_user.MaNguoiDung,
        ten_doi_tuong="CANH_BAO",
        ma_ban_ghi=ma_canh_bao,
        hanh_dong="VERIFY",
        gia_tri_sau={"TrangThaiXacMinh": "DaXacMinh"},
    )
    db.commit()
    return {"message": f"Đã xác minh tiếp nhận xử lý cảnh báo {ma_canh_bao}."}


def get_dashboard(db: Session) -> dict:
    tong_phieu = db.query(func.count(PhieuDangKy.MaPhieu)).scalar() or 0
    phieu_hoan_thanh = (
        db.query(func.count(PhieuDangKy.MaPhieu))
        .filter(PhieuDangKy.TrangThaiPhieu == "DaHoanThanh")
        .scalar()
        or 0
    )
    tong_tien_phat = db.query(func.coalesce(func.sum(ViPham.SoTienDaThu), 0)).scalar() or 0
    diem_tb = db.query(func.avg(DanhGia.Diem)).scalar()
    canh_baos = db.query(CanhBao).order_by(CanhBao.NgayTao.desc()).limit(10).all()

    return {
        "tong_phieu": tong_phieu,
        "phieu_hoan_thanh": phieu_hoan_thanh,
        "tong_tien_phat_da_thu": float(tong_tien_phat),
        "diem_danh_gia_tb": round(float(diem_tb), 1) if diem_tb else 5.0,
        "canh_bao_moi": [
            {
                "ma_canh_bao": cb.MaCanhBao,
                "noi_dung": cb.NoiDungCanhBao,
                "trang_thai": cb.TrangThaiXacMinh,
            }
            for cb in canh_baos
        ],
    }


def generate_bookings_csv(db: Session) -> str:
    rows = (
        db.query(PhieuDangKy, NguoiDung.MaSoTruong, NguoiDung.HoTen)
        .join(NguoiDung, PhieuDangKy.MaNguoiMuon == NguoiDung.MaNguoiDung)
        .order_by(PhieuDangKy.NgayDangKy.desc())
        .all()
    )

    output = io.StringIO()
    output.write("\ufeff")
    writer = csv.writer(output)
    writer.writerow(
        [
            "Mã Phiếu",
            "Mã Số Trường",
            "Người Mượn",
            "Bắt Đầu Dự Kiến",
            "Kết Thúc Dự Kiến",
            "Mục Đích",
            "Trạng Thái",
        ]
    )
    for p, ma_so, ho_ten in rows:
        writer.writerow(
            [
                p.MaPhieu,
                ma_so,
                ho_ten,
                p.BatDauDuKien.strftime("%Y-%m-%d %H:%M"),
                p.KetThucDuKien.strftime("%Y-%m-%d %H:%M"),
                p.MucDich,
                p.TrangThaiPhieu,
            ]
        )

    return output.getvalue()
