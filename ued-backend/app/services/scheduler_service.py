"""Dịch vụ chạy ngầm dùng chung: tự hủy phiếu quá hạn nhận (BR-04) & cảnh báo quá hạn trả."""

from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.core.utils import gen_id
from app.models import (
    CTDangKyPhong,
    CTDangKyThietBi,
    PhieuDangKy,
    QuyDinhMuon,
    ThongBao,
)


def execute_background_tasks(db: Session) -> dict:
    """Quét định kỳ: tự hủy phiếu DaDuyet quá hạn nhận và gửi nhắc hạn phiếu DangSuDung quá giờ trả."""
    now = datetime.now()
    da_huy_list = []
    nhac_han_count = 0

    # 1. Tự hủy phiếu DaDuyet quá thời gian chờ nhận
    phieus_cho = db.query(PhieuDangKy).filter(PhieuDangKy.TrangThaiPhieu == "DaDuyet").all()
    for p in phieus_cho:
        qd = db.query(QuyDinhMuon).filter(QuyDinhMuon.MaQuyDinh == p.MaQuyDinh).first()
        phut_cho = qd.PhutChoNhan if qd else 30
        if now > p.BatDauDuKien + timedelta(minutes=phut_cho):
            p.TrangThaiPhieu = "DaHuy"
            p.LyDoHuy = (
                f"Hệ thống tự động hủy do quá {phut_cho} phút chờ nhận phòng/thiết bị (BR-04)"
            )
            db.query(CTDangKyPhong).filter(CTDangKyPhong.MaPhieu == p.MaPhieu).update(
                {"TrangThaiChiTiet": "DaGiaiPhong"}
            )
            db.query(CTDangKyThietBi).filter(CTDangKyThietBi.MaPhieu == p.MaPhieu).update(
                {"TrangThaiChiTiet": "DaGiaiPhong"}
            )
            da_huy_list.append(p.MaPhieu)
            try:
                db.add(
                    ThongBao(
                        MaThongBao=gen_id("TB"),
                        MaNguoiNhan=p.MaNguoiMuon,
                        MaPhieu=p.MaPhieu,
                        LoaiThongBao="TU_DONG_HUY",
                        NoiDung=(
                            f"Phiếu {p.MaPhieu} đã tự động hủy do quá {phut_cho} phút chờ nhận."
                        ),
                    )
                )
            except Exception:
                pass

    # 2. Cảnh báo quá hạn trả với các phiếu DangSuDung
    phieus_dung = (
        db.query(PhieuDangKy)
        .filter(
            PhieuDangKy.TrangThaiPhieu == "DangSuDung",
            PhieuDangKy.KetThucDuKien < now,
        )
        .all()
    )
    for p in phieus_dung:
        da_bao = (
            db.query(ThongBao)
            .filter(
                ThongBao.MaPhieu == p.MaPhieu,
                ThongBao.LoaiThongBao == "QUA_HAN_TRA",
            )
            .first()
        )
        if not da_bao:
            try:
                db.add(
                    ThongBao(
                        MaThongBao=gen_id("TB"),
                        MaNguoiNhan=p.MaNguoiMuon,
                        MaPhieu=p.MaPhieu,
                        LoaiThongBao="QUA_HAN_TRA",
                        NoiDung=(
                            f"Cảnh báo: Phiếu {p.MaPhieu} đã quá hạn trả lúc "
                            f"{p.KetThucDuKien.strftime('%H:%M %d/%m')}. Vui lòng hoàn trả ngay!"
                        ),
                    )
                )
                nhac_han_count += 1
            except Exception:
                pass

    db.commit()
    return {"da_huy": da_huy_list, "nhac_han": nhac_han_count}
