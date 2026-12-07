"""Models của Phân hệ 3: Phòng tự học, Loại thiết bị, Thiết bị & Bảo trì (4 bảng)."""

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, String
from app.core.database import Base


class PhongTuHoc(Base):
    __tablename__ = "PHONG_TU_HOC"

    MaPhong = Column(String(16), primary_key=True)
    TenPhong = Column(String(100), nullable=False)
    ToaNha = Column(String(80), nullable=False)
    Tang = Column(String(30), nullable=True)
    SucChua = Column(Integer, nullable=False)
    TrangThaiPhucVu = Column(String(20), nullable=False, default="SanSang")
    MoTa = Column(String(255), nullable=True)
    PhienBanDongThoi = Column(Integer, nullable=False, default=1)

    __table_args__ = (
        CheckConstraint("SucChua > 0", name="ck_pth_succhua"),
        CheckConstraint(
            "TrangThaiPhucVu IN ('SanSang', 'TamDung', 'NgungPhucVu')",
            name="ck_pth_trangthai",
        ),
    )


class LoaiThietBi(Base):
    __tablename__ = "LOAI_THIET_BI"

    MaLoaiThietBi = Column(String(16), primary_key=True)
    TenLoai = Column(String(100), nullable=False, unique=True)
    MoTa = Column(String(255), nullable=True)


class ThietBi(Base):
    __tablename__ = "THIET_BI"

    MaThietBi = Column(String(16), primary_key=True)
    MaLoaiThietBi = Column(
        String(16), ForeignKey("LOAI_THIET_BI.MaLoaiThietBi"), nullable=False
    )
    TenThietBi = Column(String(100), nullable=False)
    ThongSo = Column(String(255), nullable=True)
    ViTriLuuTru = Column(String(120), nullable=False)
    DonViTinh = Column(String(30), nullable=False, default="cái")
    SoLuongTong = Column(Integer, nullable=False, default=0)
    TrangThaiPhucVu = Column(String(20), nullable=False, default="HoatDong")
    MoTa = Column(String(255), nullable=True)
    PhienBanDongThoi = Column(Integer, nullable=False, default=1)

    __table_args__ = (
        CheckConstraint("SoLuongTong >= 0", name="ck_tb_sl_tong"),
        CheckConstraint(
            "TrangThaiPhucVu IN ('HoatDong', 'TamDung', 'ThanhLy')",
            name="ck_tb_trangthai",
        ),
    )


class BaoTri(Base):
    __tablename__ = "BAO_TRI"

    MaBaoTri = Column(String(18), primary_key=True)
    MaPhong = Column(String(16), ForeignKey("PHONG_TU_HOC.MaPhong"), nullable=True)
    MaThietBi = Column(String(16), ForeignKey("THIET_BI.MaThietBi"), nullable=True)
    MaViPham = Column(String(18), ForeignKey("VI_PHAM.MaViPham"), nullable=True)
    MaCanhBao = Column(String(18), ForeignKey("CANH_BAO.MaCanhBao"), nullable=True)
    LoaiBaoTri = Column(String(20), nullable=False)
    NoiDung = Column(String(300), nullable=False)
    SoLuongAnhHuong = Column(Integer, nullable=True)
    BatDauDuKien = Column(DateTime, nullable=False)
    KetThucDuKien = Column(DateTime, nullable=False)
    NgayNghiemThu = Column(DateTime, nullable=True)
    TrangThaiBaoTri = Column(String(25), nullable=False, default="ChoXuLy")
    KetQuaNghiemThu = Column(String(300), nullable=True)
    MaCanBoPhuTrach = Column(String(20), ForeignKey("NGUOI_DUNG.MaNguoiDung"), nullable=False)

    __table_args__ = (
        CheckConstraint("LoaiBaoTri IN ('Định kỳ', 'Đột xuất')", name="ck_bt_loai"),
        CheckConstraint(
            "SoLuongAnhHuong IS NULL OR SoLuongAnhHuong > 0", name="ck_bt_sl"
        ),
        CheckConstraint("KetThucDuKien > BatDauDuKien", name="ck_bt_thoigian"),
        CheckConstraint(
            "TrangThaiBaoTri IN ('ChoXuLy', 'DangLam', 'DaNghiemThu', 'KhongThePhucHoi')",
            name="ck_bt_trangthai",
        ),
        CheckConstraint(
            "(MaPhong IS NOT NULL AND MaThietBi IS NULL) OR "
            "(MaPhong IS NULL AND MaThietBi IS NOT NULL)",
            name="ck_bt_mot_doi_tuong",
        ),
    )
