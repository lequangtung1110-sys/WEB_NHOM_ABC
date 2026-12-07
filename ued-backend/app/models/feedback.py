"""Models của Phân hệ 4: Đánh giá sau sử dụng & Cảnh báo sự cố (2 bảng)."""

from datetime import datetime
from sqlalchemy import BigInteger, CheckConstraint, Column, DateTime, ForeignKey, Integer, String
from app.core.database import Base


class DanhGia(Base):
    __tablename__ = "DANH_GIA"

    MaDanhGia = Column(String(18), primary_key=True)
    MaPhieu = Column(String(18), ForeignKey("PHIEU_DANG_KY.MaPhieu"), nullable=False, unique=True)
    MaNguoiDanhGia = Column(String(20), ForeignKey("NGUOI_DUNG.MaNguoiDung"), nullable=False)
    Diem = Column(Integer, nullable=False)
    NoiDung = Column(String(500), nullable=True)
    MaCTPhong = Column(BigInteger, ForeignKey("CT_DANG_KY_PHONG.MaCTPhong"), nullable=True)
    MaCTThietBi = Column(BigInteger, ForeignKey("CT_DANG_KY_THIET_BI.MaCTThietBi"), nullable=True)
    NgayGui = Column(DateTime, nullable=False, default=datetime.now)
    DuongDanMinhChung = Column(String(300), nullable=True)

    __table_args__ = (
        CheckConstraint("Diem BETWEEN 1 AND 5", name="ck_dg_diem"),
        CheckConstraint(
            "NOT (MaCTPhong IS NOT NULL AND MaCTThietBi IS NOT NULL)",
            name="ck_dg_mot_ct",
        ),
    )


class CanhBao(Base):
    __tablename__ = "CANH_BAO"

    MaCanhBao = Column(String(18), primary_key=True)
    MaDanhGia = Column(String(18), ForeignKey("DANH_GIA.MaDanhGia"), nullable=False)
    MaCTPhong = Column(BigInteger, ForeignKey("CT_DANG_KY_PHONG.MaCTPhong"), nullable=True)
    MaCTThietBi = Column(BigInteger, ForeignKey("CT_DANG_KY_THIET_BI.MaCTThietBi"), nullable=True)
    NoiDungCanhBao = Column(String(300), nullable=False)
    NgayTao = Column(DateTime, nullable=False, default=datetime.now)
    TrangThaiXacMinh = Column(String(25), nullable=False, default="ChuaXacMinh")
    MaCanBoXacMinh = Column(String(20), ForeignKey("NGUOI_DUNG.MaNguoiDung"), nullable=True)
    ThoiDiemXacMinh = Column(DateTime, nullable=True)
    KetQuaXacMinh = Column(String(300), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "TrangThaiXacMinh IN ('ChuaXacMinh', 'DaXacMinh', 'KhongCoLoi')",
            name="ck_cb_trangthai",
        ),
    )
