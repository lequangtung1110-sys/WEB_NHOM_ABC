"""Models của Phân hệ 2: Phiếu đăng ký, Chi tiết phòng/thiết bị, Biên bản giao nhận & Vi phạm (6 bảng)."""

from datetime import datetime
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from app.core.database import Base


class PhieuDangKy(Base):
    __tablename__ = "PHIEU_DANG_KY"

    MaPhieu = Column(String(18), primary_key=True)
    MaNguoiMuon = Column(String(20), ForeignKey("NGUOI_DUNG.MaNguoiDung"), nullable=False)
    MaQuyDinh = Column(String(16), ForeignKey("QUY_DINH_MUON.MaQuyDinh"), nullable=False)
    NgayDangKy = Column(DateTime, nullable=False, default=datetime.now)
    BatDauDuKien = Column(DateTime, nullable=False)
    KetThucDuKien = Column(DateTime, nullable=False)
    MucDich = Column(String(250), nullable=False)
    TrangThaiPhieu = Column(String(25), nullable=False, default="ChoDuyet")
    LyDoHuy = Column(String(255), nullable=True)
    LyDoTuChoi = Column(String(255), nullable=True)
    MaNguoiDuyet = Column(String(20), ForeignKey("NGUOI_DUNG.MaNguoiDung"), nullable=True)
    ThoiDiemDuyet = Column(DateTime, nullable=True)
    ThoiDiemHoanTat = Column(DateTime, nullable=True)
    PhienBanDongThoi = Column(Integer, nullable=False, default=1)

    __table_args__ = (
        CheckConstraint("KetThucDuKien > BatDauDuKien", name="ck_pdk_thoigian"),
        CheckConstraint(
            "TrangThaiPhieu IN ('ChoDuyet', 'DaDuyet', 'DangSuDung', 'DaHoanThanh', 'TuChoi', 'DaHuy')",
            name="ck_pdk_trangthai",
        ),
    )


class CTDangKyPhong(Base):
    __tablename__ = "CT_DANG_KY_PHONG"

    MaCTPhong = Column(BigInteger, primary_key=True, autoincrement=True)
    MaPhieu = Column(String(18), ForeignKey("PHIEU_DANG_KY.MaPhieu"), nullable=False)
    MaPhong = Column(String(16), ForeignKey("PHONG_TU_HOC.MaPhong"), nullable=False)
    SoNguoiDuKien = Column(Integer, nullable=False)
    TrangThaiChiTiet = Column(String(20), nullable=False, default="TamGiu")
    GhiChu = Column(String(255), nullable=True)

    __table_args__ = (
        UniqueConstraint("MaPhieu", "MaPhong", name="uq_ct_pdk_phong"),
        CheckConstraint("SoNguoiDuKien > 0", name="ck_ctp_songuoi"),
        CheckConstraint(
            "TrangThaiChiTiet IN ('TamGiu', 'DaDuyet', 'DaGiao', 'HoanTat', 'DaGiaiPhong')",
            name="ck_ctp_trangthai",
        ),
    )


class CTDangKyThietBi(Base):
    __tablename__ = "CT_DANG_KY_THIET_BI"

    MaCTThietBi = Column(BigInteger, primary_key=True, autoincrement=True)
    MaPhieu = Column(String(18), ForeignKey("PHIEU_DANG_KY.MaPhieu"), nullable=False)
    MaThietBi = Column(String(16), ForeignKey("THIET_BI.MaThietBi"), nullable=False)
    SoLuongMuon = Column(Integer, nullable=False)
    TrangThaiChiTiet = Column(String(20), nullable=False, default="TamGiu")
    GhiChu = Column(String(255), nullable=True)

    __table_args__ = (
        UniqueConstraint("MaPhieu", "MaThietBi", name="uq_ct_pdk_tb"),
        CheckConstraint("SoLuongMuon > 0", name="ck_cttb_soluong"),
        CheckConstraint(
            "TrangThaiChiTiet IN ('TamGiu', 'DaDuyet', 'DaGiao', 'HoanTat', 'DaGiaiPhong')",
            name="ck_cttb_trangthai",
        ),
    )


class BienBanGiaoNhan(Base):
    __tablename__ = "BIEN_BAN_GIAO_NHAN"

    MaBienBan = Column(String(18), primary_key=True)
    MaPhieu = Column(String(18), ForeignKey("PHIEU_DANG_KY.MaPhieu"), nullable=False)
    LoaiBienBan = Column(String(12), nullable=False)
    ThoiDiemThucTe = Column(DateTime, nullable=False, default=datetime.now)
    MaCanBoXacNhan = Column(String(20), ForeignKey("NGUOI_DUNG.MaNguoiDung"), nullable=False)
    MaNguoiNhanTra = Column(String(20), ForeignKey("NGUOI_DUNG.MaNguoiDung"), nullable=False)
    GhiChu = Column(String(300), nullable=True)

    __table_args__ = (
        UniqueConstraint("MaPhieu", "LoaiBienBan", name="uq_bb_phieu_loai"),
        CheckConstraint("LoaiBienBan IN ('GIAO', 'THUHOI')", name="ck_bb_loai"),
    )


class CTBienBan(Base):
    __tablename__ = "CT_BIEN_BAN"

    MaCTBienBan = Column(BigInteger, primary_key=True, autoincrement=True)
    MaBienBan = Column(String(18), ForeignKey("BIEN_BAN_GIAO_NHAN.MaBienBan"), nullable=False)
    MaCTPhong = Column(BigInteger, ForeignKey("CT_DANG_KY_PHONG.MaCTPhong"), nullable=True)
    MaCTThietBi = Column(BigInteger, ForeignKey("CT_DANG_KY_THIET_BI.MaCTThietBi"), nullable=True)
    SoLuongThucTe = Column(Integer, nullable=False, default=1)
    SoLuongHuHong = Column(Integer, nullable=False, default=0)
    TinhTrang = Column(String(100), nullable=False)
    MoTaChiTiet = Column(String(300), nullable=True)

    __table_args__ = (
        CheckConstraint("SoLuongThucTe > 0", name="ck_ctbb_sl_thucte"),
        CheckConstraint(
            "SoLuongHuHong >= 0 AND SoLuongHuHong <= SoLuongThucTe",
            name="ck_ctbb_sl_huhong",
        ),
        CheckConstraint(
            "(MaCTPhong IS NOT NULL AND MaCTThietBi IS NULL) OR "
            "(MaCTPhong IS NULL AND MaCTThietBi IS NOT NULL)",
            name="ck_ctbb_mot_doi_tuong",
        ),
    )


class ViPham(Base):
    __tablename__ = "VI_PHAM"

    MaViPham = Column(String(18), primary_key=True)
    MaPhieu = Column(String(18), ForeignKey("PHIEU_DANG_KY.MaPhieu"), nullable=False)
    MaCTBienBan = Column(BigInteger, ForeignKey("CT_BIEN_BAN.MaCTBienBan"), nullable=True)
    LoaiViPham = Column(String(25), nullable=False)
    NoiDung = Column(String(400), nullable=False)
    NgayLap = Column(DateTime, nullable=False, default=datetime.now)
    SoLuongAnhHuong = Column(Integer, nullable=True)
    SoTienPhaiThu = Column(Numeric(18, 2), nullable=False, default=0)
    SoTienDaThu = Column(Numeric(18, 2), nullable=False, default=0)
    MaBienLai = Column(String(60), nullable=True)
    TrangThaiXuLy = Column(String(20), nullable=False, default="ChoXuLy")
    NgayGiaiQuyet = Column(DateTime, nullable=True)
    MaCanBoXuLy = Column(String(20), ForeignKey("NGUOI_DUNG.MaNguoiDung"), nullable=False)

    __table_args__ = (
        CheckConstraint(
            "LoaiViPham IN ('Trả trễ', 'Hư hỏng', 'Mất thiết bị')",
            name="ck_vp_loai",
        ),
        CheckConstraint(
            "SoLuongAnhHuong IS NULL OR SoLuongAnhHuong > 0", name="ck_vp_sl"
        ),
        CheckConstraint("SoTienPhaiThu >= 0", name="ck_vp_phaithu"),
        CheckConstraint(
            "SoTienDaThu >= 0 AND SoTienDaThu <= SoTienPhaiThu", name="ck_vp_dathu"
        ),
        CheckConstraint(
            "TrangThaiXuLy IN ('ChoXuLy', 'DangXuLy', 'DaGiaiQuyet')",
            name="ck_vp_trangthai",
        ),
    )
