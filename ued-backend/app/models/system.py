"""Models của Phân hệ 1 & Bổ trợ: Vai trò, Quyền, Người dùng, Quy định, Thông báo & Nhật ký (7 bảng)."""

from datetime import datetime
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from app.core.database import Base


class VaiTro(Base):
    __tablename__ = "VAI_TRO"

    MaVaiTro = Column(String(12), primary_key=True)
    TenVaiTro = Column(String(60), nullable=False, unique=True)
    MoTa = Column(String(255), nullable=True)
    ConHieuLuc = Column(Boolean, nullable=False, default=True)


class QuyenChucNang(Base):
    __tablename__ = "QUYEN_CHUC_NANG"

    MaQuyen = Column(String(30), primary_key=True)
    TenQuyen = Column(String(100), nullable=False, unique=True)
    MaChucNangBFD = Column(String(8), nullable=True)
    MoTa = Column(String(255), nullable=True)


class VaiTroQuyen(Base):
    __tablename__ = "VAI_TRO_QUYEN"

    MaVaiTro = Column(String(12), ForeignKey("VAI_TRO.MaVaiTro"), primary_key=True)
    MaQuyen = Column(String(30), ForeignKey("QUYEN_CHUC_NANG.MaQuyen"), primary_key=True)
    NgayGan = Column(DateTime, nullable=False, default=datetime.now)


class NguoiDung(Base):
    __tablename__ = "NGUOI_DUNG"

    MaNguoiDung = Column(String(20), primary_key=True)
    MaSoTruong = Column(String(25), nullable=False, unique=True)
    HoTen = Column(String(100), nullable=False)
    EmailTruong = Column(String(150), nullable=False, unique=True)
    DinhDanhSSO = Column(String(200), nullable=True, unique=True)
    MatKhauBam = Column(String(255), nullable=True)
    LoaiNguoiDung = Column(String(20), nullable=False)
    KhoaBoMon = Column(String(120), nullable=True)
    Lop = Column(String(50), nullable=True)
    SoDienThoai = Column(String(15), nullable=True)
    MaVaiTro = Column(String(12), ForeignKey("VAI_TRO.MaVaiTro"), nullable=False)
    TrangThaiHoSo = Column(String(20), nullable=False, default="HoatDong")
    TrangThaiQuyenMuon = Column(String(20), nullable=False, default="DuocMuon")
    NgayTao = Column(DateTime, nullable=False, default=datetime.now)
    PhienBanDongThoi = Column(Integer, nullable=False, default=1)

    __table_args__ = (
        CheckConstraint("LoaiNguoiDung IN ('SV', 'GV', 'CB', 'Admin')", name="ck_nd_loai"),
        CheckConstraint("TrangThaiHoSo IN ('HoatDong', 'TamKhoa')", name="ck_nd_hoso"),
        CheckConstraint("TrangThaiQuyenMuon IN ('DuocMuon', 'BiHanChe')", name="ck_nd_quyenmuon"),
    )


class QuyDinhMuon(Base):
    __tablename__ = "QUY_DINH_MUON"

    MaQuyDinh = Column(String(16), primary_key=True)
    TenQuyDinh = Column(String(100), nullable=False)
    SoThietBiToiDa = Column(Integer, nullable=False)
    PhutChoNhan = Column(Integer, nullable=False, default=30)
    PhutHuyTruoc = Column(Integer, nullable=False, default=0)
    PhatTraTreMoiGio = Column(Numeric(18, 2), nullable=False, default=0)
    HieuLucTu = Column(DateTime, nullable=False)
    HieuLucDen = Column(DateTime, nullable=True)
    MaNguoiCapNhat = Column(String(20), ForeignKey("NGUOI_DUNG.MaNguoiDung"), nullable=False)
    NgayCapNhat = Column(DateTime, nullable=False, default=datetime.now)

    __table_args__ = (
        CheckConstraint("SoThietBiToiDa > 0", name="ck_qd_tb_toida"),
        CheckConstraint("PhutChoNhan > 0", name="ck_qd_cho_nhan"),
        CheckConstraint("PhutHuyTruoc >= 0", name="ck_qd_huy_truoc"),
        CheckConstraint("PhatTraTreMoiGio >= 0", name="ck_qd_phat_tre"),
        CheckConstraint("HieuLucDen IS NULL OR HieuLucDen > HieuLucTu", name="ck_qd_hieuluc"),
    )


class ThongBao(Base):
    __tablename__ = "THONG_BAO"

    MaThongBao = Column(String(18), primary_key=True)
    MaNguoiNhan = Column(String(20), ForeignKey("NGUOI_DUNG.MaNguoiDung"), nullable=False)
    MaPhieu = Column(String(18), ForeignKey("PHIEU_DANG_KY.MaPhieu"), nullable=True)
    MaViPham = Column(String(18), ForeignKey("VI_PHAM.MaViPham"), nullable=True)
    MaBaoTri = Column(String(18), ForeignKey("BAO_TRI.MaBaoTri"), nullable=True)
    LoaiThongBao = Column(String(50), nullable=False)
    NoiDung = Column(String(500), nullable=False)
    KenhGui = Column(String(12), nullable=False, default="Web")
    ThoiDiemTao = Column(DateTime, nullable=False, default=datetime.now)
    ThoiDiemGui = Column(DateTime, nullable=True)
    TrangThaiGui = Column(String(20), nullable=False, default="ChoGui")

    __table_args__ = (
        CheckConstraint("KenhGui IN ('Web', 'Email')", name="ck_thongbao_kenh"),
        CheckConstraint("TrangThaiGui IN ('ChoGui', 'ThanhCong', 'ThatBai')", name="ck_thongbao_trangthai"),
    )


class NhatKyHeThong(Base):
    __tablename__ = "NHAT_KY_HE_THONG"

    MaNhatKy = Column(BigInteger, primary_key=True, autoincrement=True)
    MaNguoiThaoTac = Column(String(20), ForeignKey("NGUOI_DUNG.MaNguoiDung"), nullable=True)
    TenDoiTuong = Column(String(60), nullable=False)
    MaBanGhi = Column(String(60), nullable=False)
    HanhDong = Column(String(30), nullable=False)
    GiaTriTruoc = Column(Text, nullable=True)
    GiaTriSau = Column(Text, nullable=True)
    ThoiDiem = Column(DateTime, nullable=False, default=datetime.now)
