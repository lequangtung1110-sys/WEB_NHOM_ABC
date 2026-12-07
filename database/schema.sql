-- ============================================================================
-- CƠ SỞ DỮ LIỆU: HỆ THỐNG QUẢN LÝ PHÒNG TỰ HỌC & THIẾT BỊ THỰC HÀNH - UED
-- Đối chiếu Mục 6.1 & 6.2 - NHÓM ABC BÁO CÁO GIỮA KÌ (19 bảng)
-- Hệ quản trị: MySQL 8.0+ (utf8mb4_unicode_ci)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS UED_QuanLyPhongThietBi
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE UED_QuanLyPhongThietBi;

-- 1. Bảng VAI_TRO (ENT-02)
CREATE TABLE IF NOT EXISTS VAI_TRO (
    MaVaiTro    VARCHAR(12)  NOT NULL,
    TenVaiTro   VARCHAR(60)  NOT NULL,
    MoTa        VARCHAR(255) NULL,
    ConHieuLuc  TINYINT(1)   NOT NULL DEFAULT 1,
    PRIMARY KEY (MaVaiTro),
    UNIQUE KEY uq_vaitro_ten (TenVaiTro),
    CONSTRAINT ck_vaitro_hieuluc CHECK (ConHieuLuc IN (0, 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Bảng QUYEN_CHUC_NANG (ENT-02)
CREATE TABLE IF NOT EXISTS QUYEN_CHUC_NANG (
    MaQuyen       VARCHAR(30)  NOT NULL,
    TenQuyen      VARCHAR(100) NOT NULL,
    MaChucNangBFD VARCHAR(8)   NULL,
    MoTa          VARCHAR(255) NULL,
    PRIMARY KEY (MaQuyen),
    UNIQUE KEY uq_quyen_ten (TenQuyen)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Bảng VAI_TRO_QUYEN (ENT-02)
CREATE TABLE IF NOT EXISTS VAI_TRO_QUYEN (
    MaVaiTro VARCHAR(12) NOT NULL,
    MaQuyen  VARCHAR(30) NOT NULL,
    NgayGan  DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (MaVaiTro, MaQuyen),
    CONSTRAINT fk_vtq_vaitro FOREIGN KEY (MaVaiTro) REFERENCES VAI_TRO (MaVaiTro),
    CONSTRAINT fk_vtq_quyen  FOREIGN KEY (MaQuyen)  REFERENCES QUYEN_CHUC_NANG (MaQuyen)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Bảng NGUOI_DUNG (ENT-01)
CREATE TABLE IF NOT EXISTS NGUOI_DUNG (
    MaNguoiDung        VARCHAR(20)  NOT NULL,
    MaSoTruong         VARCHAR(25)  NOT NULL,
    HoTen              VARCHAR(100) NOT NULL,
    EmailTruong        VARCHAR(150) NOT NULL,
    DinhDanhSSO        VARCHAR(200) NULL,
    MatKhauBam         VARCHAR(255) NULL COMMENT 'Băm mật khẩu nội bộ (NFR-02); NULL khi dùng SSO',
    LoaiNguoiDung      VARCHAR(20)  NOT NULL,
    KhoaBoMon          VARCHAR(120) NULL,
    Lop                VARCHAR(50)  NULL,
    SoDienThoai        VARCHAR(15)  NULL,
    MaVaiTro           VARCHAR(12)  NOT NULL,
    TrangThaiHoSo      VARCHAR(20)  NOT NULL DEFAULT 'HoatDong',
    TrangThaiQuyenMuon VARCHAR(20)  NOT NULL DEFAULT 'DuocMuon',
    NgayTao            DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PhienBanDongThoi   INT          NOT NULL DEFAULT 1,
    PRIMARY KEY (MaNguoiDung),
    UNIQUE KEY uq_nd_masotruong (MaSoTruong),
    UNIQUE KEY uq_nd_email (EmailTruong),
    UNIQUE KEY uq_nd_sso (DinhDanhSSO),
    CONSTRAINT fk_nd_vaitro FOREIGN KEY (MaVaiTro) REFERENCES VAI_TRO (MaVaiTro),
    CONSTRAINT ck_nd_loai CHECK (LoaiNguoiDung IN ('SV', 'GV', 'CB', 'Admin')),
    CONSTRAINT ck_nd_hoso CHECK (TrangThaiHoSo IN ('HoatDong', 'TamKhoa')),
    CONSTRAINT ck_nd_quyenmuon CHECK (TrangThaiQuyenMuon IN ('DuocMuon', 'BiHanChe'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Bảng QUY_DINH_MUON (ENT-13)
CREATE TABLE IF NOT EXISTS QUY_DINH_MUON (
    MaQuyDinh       VARCHAR(16)    NOT NULL,
    TenQuyDinh      VARCHAR(100)   NOT NULL,
    SoThietBiToiDa  INT            NOT NULL,
    PhutChoNhan     INT            NOT NULL DEFAULT 30,
    PhutHuyTruoc    INT            NOT NULL DEFAULT 0,
    PhatTraTreMoiGio DECIMAL(18,2) NOT NULL DEFAULT 0,
    HieuLucTu       DATETIME       NOT NULL,
    HieuLucDen      DATETIME       NULL,
    MaNguoiCapNhat  VARCHAR(20)    NOT NULL,
    NgayCapNhat     DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (MaQuyDinh),
    CONSTRAINT fk_qd_nguoi FOREIGN KEY (MaNguoiCapNhat) REFERENCES NGUOI_DUNG (MaNguoiDung),
    CONSTRAINT ck_qd_tb_toida CHECK (SoThietBiToiDa > 0),
    CONSTRAINT ck_qd_cho_nhan CHECK (PhutChoNhan > 0),
    CONSTRAINT ck_qd_huy_truoc CHECK (PhutHuyTruoc >= 0),
    CONSTRAINT ck_qd_phat_tre CHECK (PhatTraTreMoiGio >= 0),
    CONSTRAINT ck_qd_hieuluc CHECK (HieuLucDen IS NULL OR HieuLucDen > HieuLucTu)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Bảng PHONG_TU_HOC (ENT-03)
CREATE TABLE IF NOT EXISTS PHONG_TU_HOC (
    MaPhong          VARCHAR(16)  NOT NULL,
    TenPhong         VARCHAR(100) NOT NULL,
    ToaNha           VARCHAR(80)  NOT NULL,
    Tang             VARCHAR(30)  NULL,
    SucChua          INT          NOT NULL,
    TrangThaiPhucVu  VARCHAR(20)  NOT NULL DEFAULT 'SanSang',
    MoTa             VARCHAR(255) NULL,
    PhienBanDongThoi INT          NOT NULL DEFAULT 1,
    PRIMARY KEY (MaPhong),
    CONSTRAINT ck_pth_succhua CHECK (SucChua > 0),
    CONSTRAINT ck_pth_trangthai CHECK (TrangThaiPhucVu IN ('SanSang', 'TamDung', 'NgungPhucVu'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Bảng LOAI_THIET_BI (ENT-04)
CREATE TABLE IF NOT EXISTS LOAI_THIET_BI (
    MaLoaiThietBi VARCHAR(16)  NOT NULL,
    TenLoai       VARCHAR(100) NOT NULL,
    MoTa          VARCHAR(255) NULL,
    PRIMARY KEY (MaLoaiThietBi),
    UNIQUE KEY uq_ltb_ten (TenLoai)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Bảng THIET_BI (ENT-04)
CREATE TABLE IF NOT EXISTS THIET_BI (
    MaThietBi        VARCHAR(16)  NOT NULL,
    MaLoaiThietBi    VARCHAR(16)  NOT NULL,
    TenThietBi       VARCHAR(100) NOT NULL,
    ThongSo          VARCHAR(255) NULL,
    ViTriLuuTru      VARCHAR(120) NOT NULL,
    DonViTinh        VARCHAR(30)  NOT NULL DEFAULT 'cái',
    SoLuongTong      INT          NOT NULL DEFAULT 0,
    TrangThaiPhucVu  VARCHAR(20)  NOT NULL DEFAULT 'HoatDong',
    MoTa             VARCHAR(255) NULL,
    PhienBanDongThoi INT          NOT NULL DEFAULT 1,
    PRIMARY KEY (MaThietBi),
    CONSTRAINT fk_tb_loai FOREIGN KEY (MaLoaiThietBi) REFERENCES LOAI_THIET_BI (MaLoaiThietBi),
    CONSTRAINT ck_tb_sl_tong CHECK (SoLuongTong >= 0),
    CONSTRAINT ck_tb_trangthai CHECK (TrangThaiPhucVu IN ('HoatDong', 'TamDung', 'ThanhLy'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Bảng PHIEU_DANG_KY (ENT-05)
CREATE TABLE IF NOT EXISTS PHIEU_DANG_KY (
    MaPhieu          VARCHAR(18)  NOT NULL,
    MaNguoiMuon      VARCHAR(20)  NOT NULL,
    MaQuyDinh        VARCHAR(16)  NOT NULL,
    NgayDangKy       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    BatDauDuKien     DATETIME     NOT NULL,
    KetThucDuKien    DATETIME     NOT NULL,
    MucDich          VARCHAR(250) NOT NULL,
    TrangThaiPhieu   VARCHAR(25)  NOT NULL DEFAULT 'ChoDuyet',
    LyDoHuy          VARCHAR(255) NULL,
    LyDoTuChoi       VARCHAR(255) NULL,
    MaNguoiDuyet     VARCHAR(20)  NULL,
    ThoiDiemDuyet    DATETIME     NULL,
    ThoiDiemHoanTat  DATETIME     NULL,
    PhienBanDongThoi INT          NOT NULL DEFAULT 1,
    PRIMARY KEY (MaPhieu),
    INDEX idx_pdk_thoigian (TrangThaiPhieu, BatDauDuKien, KetThucDuKien),
    CONSTRAINT fk_pdk_nguoimuon FOREIGN KEY (MaNguoiMuon)  REFERENCES NGUOI_DUNG (MaNguoiDung),
    CONSTRAINT fk_pdk_quydinh   FOREIGN KEY (MaQuyDinh)    REFERENCES QUY_DINH_MUON (MaQuyDinh),
    CONSTRAINT fk_pdk_nguoiduyet FOREIGN KEY (MaNguoiDuyet) REFERENCES NGUOI_DUNG (MaNguoiDung),
    CONSTRAINT ck_pdk_thoigian CHECK (KetThucDuKien > BatDauDuKien),
    CONSTRAINT ck_pdk_trangthai CHECK (
        TrangThaiPhieu IN ('ChoDuyet', 'DaDuyet', 'DangSuDung', 'DaHoanThanh', 'TuChoi', 'DaHuy')
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. Bảng CT_DANG_KY_PHONG (ENT-06)
CREATE TABLE IF NOT EXISTS CT_DANG_KY_PHONG (
    MaCTPhong        BIGINT       NOT NULL AUTO_INCREMENT,
    MaPhieu          VARCHAR(18)  NOT NULL,
    MaPhong          VARCHAR(16)  NOT NULL,
    SoNguoiDuKien    INT          NOT NULL,
    TrangThaiChiTiet VARCHAR(20)  NOT NULL DEFAULT 'TamGiu',
    GhiChu           VARCHAR(255) NULL,
    PRIMARY KEY (MaCTPhong),
    UNIQUE KEY uq_ct_pdk_phong (MaPhieu, MaPhong),
    CONSTRAINT fk_ctp_phieu FOREIGN KEY (MaPhieu) REFERENCES PHIEU_DANG_KY (MaPhieu),
    CONSTRAINT fk_ctp_phong FOREIGN KEY (MaPhong) REFERENCES PHONG_TU_HOC (MaPhong),
    CONSTRAINT ck_ctp_songuoi CHECK (SoNguoiDuKien > 0),
    CONSTRAINT ck_ctp_trangthai CHECK (
        TrangThaiChiTiet IN ('TamGiu', 'DaDuyet', 'DaGiao', 'HoanTat', 'DaGiaiPhong')
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. Bảng CT_DANG_KY_THIET_BI (ENT-06)
CREATE TABLE IF NOT EXISTS CT_DANG_KY_THIET_BI (
    MaCTThietBi      BIGINT       NOT NULL AUTO_INCREMENT,
    MaPhieu          VARCHAR(18)  NOT NULL,
    MaThietBi        VARCHAR(16)  NOT NULL,
    SoLuongMuon      INT          NOT NULL,
    TrangThaiChiTiet VARCHAR(20)  NOT NULL DEFAULT 'TamGiu',
    GhiChu           VARCHAR(255) NULL,
    PRIMARY KEY (MaCTThietBi),
    UNIQUE KEY uq_ct_pdk_tb (MaPhieu, MaThietBi),
    CONSTRAINT fk_cttb_phieu FOREIGN KEY (MaPhieu)   REFERENCES PHIEU_DANG_KY (MaPhieu),
    CONSTRAINT fk_cttb_tb    FOREIGN KEY (MaThietBi) REFERENCES THIET_BI (MaThietBi),
    CONSTRAINT ck_cttb_soluong CHECK (SoLuongMuon > 0),
    CONSTRAINT ck_cttb_trangthai CHECK (
        TrangThaiChiTiet IN ('TamGiu', 'DaDuyet', 'DaGiao', 'HoanTat', 'DaGiaiPhong')
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 12. Bảng BIEN_BAN_GIAO_NHAN (ENT-07)
CREATE TABLE IF NOT EXISTS BIEN_BAN_GIAO_NHAN (
    MaBienBan      VARCHAR(18)  NOT NULL,
    MaPhieu        VARCHAR(18)  NOT NULL,
    LoaiBienBan    VARCHAR(12)  NOT NULL,
    ThoiDiemThucTe DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    MaCanBoXacNhan VARCHAR(20)  NOT NULL,
    MaNguoiNhanTra VARCHAR(20)  NOT NULL,
    GhiChu         VARCHAR(300) NULL,
    PRIMARY KEY (MaBienBan),
    UNIQUE KEY uq_bb_phieu_loai (MaPhieu, LoaiBienBan),
    CONSTRAINT fk_bb_phieu  FOREIGN KEY (MaPhieu)        REFERENCES PHIEU_DANG_KY (MaPhieu),
    CONSTRAINT fk_bb_canbo  FOREIGN KEY (MaCanBoXacNhan) REFERENCES NGUOI_DUNG (MaNguoiDung),
    CONSTRAINT fk_bb_nguoin FOREIGN KEY (MaNguoiNhanTra) REFERENCES NGUOI_DUNG (MaNguoiDung),
    CONSTRAINT ck_bb_loai CHECK (LoaiBienBan IN ('GIAO', 'THUHOI'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 13. Bảng CT_BIEN_BAN (ENT-07)
CREATE TABLE IF NOT EXISTS CT_BIEN_BAN (
    MaCTBienBan    BIGINT       NOT NULL AUTO_INCREMENT,
    MaBienBan      VARCHAR(18)  NOT NULL,
    MaCTPhong      BIGINT       NULL,
    MaCTThietBi    BIGINT       NULL,
    SoLuongThucTe  INT          NOT NULL DEFAULT 1,
    SoLuongHuHong  INT          NOT NULL DEFAULT 0,
    TinhTrang      VARCHAR(100) NOT NULL,
    MoTaChiTiet    VARCHAR(300) NULL,
    PRIMARY KEY (MaCTBienBan),
    CONSTRAINT fk_ctbb_bb    FOREIGN KEY (MaBienBan)   REFERENCES BIEN_BAN_GIAO_NHAN (MaBienBan),
    CONSTRAINT fk_ctbb_ctp   FOREIGN KEY (MaCTPhong)   REFERENCES CT_DANG_KY_PHONG (MaCTPhong),
    CONSTRAINT fk_ctbb_cttb  FOREIGN KEY (MaCTThietBi) REFERENCES CT_DANG_KY_THIET_BI (MaCTThietBi),
    CONSTRAINT ck_ctbb_sl_thucte CHECK (SoLuongThucTe > 0),
    CONSTRAINT ck_ctbb_sl_huhong CHECK (SoLuongHuHong >= 0 AND SoLuongHuHong <= SoLuongThucTe),
    CONSTRAINT ck_ctbb_mot_doi_tuong CHECK (
        (MaCTPhong IS NOT NULL AND MaCTThietBi IS NULL) OR
        (MaCTPhong IS NULL AND MaCTThietBi IS NOT NULL)
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 14. Bảng VI_PHAM (ENT-08)
CREATE TABLE IF NOT EXISTS VI_PHAM (
    MaViPham        VARCHAR(18)   NOT NULL,
    MaPhieu         VARCHAR(18)   NOT NULL,
    MaCTBienBan     BIGINT        NULL,
    LoaiViPham      VARCHAR(25)   NOT NULL,
    NoiDung         VARCHAR(400)  NOT NULL,
    NgayLap         DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    SoLuongAnhHuong INT           NULL,
    SoTienPhaiThu   DECIMAL(18,2) NOT NULL DEFAULT 0,
    SoTienDaThu     DECIMAL(18,2) NOT NULL DEFAULT 0,
    MaBienLai       VARCHAR(60)   NULL,
    TrangThaiXuLy   VARCHAR(20)   NOT NULL DEFAULT 'ChoXuLy',
    NgayGiaiQuyet   DATETIME      NULL,
    MaCanBoXuLy     VARCHAR(20)   NOT NULL,
    PRIMARY KEY (MaViPham),
    CONSTRAINT fk_vp_phieu FOREIGN KEY (MaPhieu)     REFERENCES PHIEU_DANG_KY (MaPhieu),
    CONSTRAINT fk_vp_ctbb  FOREIGN KEY (MaCTBienBan) REFERENCES CT_BIEN_BAN (MaCTBienBan),
    CONSTRAINT fk_vp_canbo FOREIGN KEY (MaCanBoXuLy) REFERENCES NGUOI_DUNG (MaNguoiDung),
    CONSTRAINT ck_vp_loai CHECK (LoaiViPham IN ('Trả trễ', 'Hư hỏng', 'Mất thiết bị')),
    CONSTRAINT ck_vp_sl CHECK (SoLuongAnhHuong IS NULL OR SoLuongAnhHuong > 0),
    CONSTRAINT ck_vp_phaithu CHECK (SoTienPhaiThu >= 0),
    CONSTRAINT ck_vp_dathu CHECK (SoTienDaThu >= 0 AND SoTienDaThu <= SoTienPhaiThu),
    CONSTRAINT ck_vp_trangthai CHECK (TrangThaiXuLy IN ('ChoXuLy', 'DangXuLy', 'DaGiaiQuyet'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 15. Bảng DANH_GIA (ENT-10)
CREATE TABLE IF NOT EXISTS DANH_GIA (
    MaDanhGia         VARCHAR(18)  NOT NULL,
    MaPhieu           VARCHAR(18)  NOT NULL,
    MaNguoiDanhGia    VARCHAR(20)  NOT NULL,
    Diem              TINYINT      NOT NULL,
    NoiDung           VARCHAR(500) NULL,
    MaCTPhong         BIGINT       NULL,
    MaCTThietBi       BIGINT       NULL,
    NgayGui           DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    DuongDanMinhChung VARCHAR(300) NULL,
    PRIMARY KEY (MaDanhGia),
    UNIQUE KEY uq_dg_phieu (MaPhieu),
    CONSTRAINT fk_dg_phieu  FOREIGN KEY (MaPhieu)        REFERENCES PHIEU_DANG_KY (MaPhieu),
    CONSTRAINT fk_dg_nguoi  FOREIGN KEY (MaNguoiDanhGia) REFERENCES NGUOI_DUNG (MaNguoiDung),
    CONSTRAINT fk_dg_ctp    FOREIGN KEY (MaCTPhong)      REFERENCES CT_DANG_KY_PHONG (MaCTPhong),
    CONSTRAINT fk_dg_cttb   FOREIGN KEY (MaCTThietBi)    REFERENCES CT_DANG_KY_THIET_BI (MaCTThietBi),
    CONSTRAINT ck_dg_diem CHECK (Diem BETWEEN 1 AND 5),
    CONSTRAINT ck_dg_mot_ct CHECK (NOT (MaCTPhong IS NOT NULL AND MaCTThietBi IS NOT NULL))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 16. Bảng CANH_BAO (ENT-11)
CREATE TABLE IF NOT EXISTS CANH_BAO (
    MaCanhBao        VARCHAR(18)  NOT NULL,
    MaDanhGia        VARCHAR(18)  NOT NULL,
    MaCTPhong        BIGINT       NULL,
    MaCTThietBi      BIGINT       NULL,
    NoiDungCanhBao   VARCHAR(300) NOT NULL,
    NgayTao          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    TrangThaiXacMinh VARCHAR(25)  NOT NULL DEFAULT 'ChuaXacMinh',
    MaCanBoXacMinh   VARCHAR(20)  NULL,
    ThoiDiemXacMinh  DATETIME     NULL,
    KetQuaXacMinh    VARCHAR(300) NULL,
    PRIMARY KEY (MaCanhBao),
    CONSTRAINT fk_cb_dg    FOREIGN KEY (MaDanhGia)      REFERENCES DANH_GIA (MaDanhGia),
    CONSTRAINT fk_cb_ctp   FOREIGN KEY (MaCTPhong)      REFERENCES CT_DANG_KY_PHONG (MaCTPhong),
    CONSTRAINT fk_cb_cttb  FOREIGN KEY (MaCTThietBi)    REFERENCES CT_DANG_KY_THIET_BI (MaCTThietBi),
    CONSTRAINT fk_cb_canbo FOREIGN KEY (MaCanBoXacMinh) REFERENCES NGUOI_DUNG (MaNguoiDung),
    CONSTRAINT ck_cb_trangthai CHECK (TrangThaiXacMinh IN ('ChuaXacMinh', 'DaXacMinh', 'KhongCoLoi'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 17. Bảng BAO_TRI (ENT-09)
CREATE TABLE IF NOT EXISTS BAO_TRI (
    MaBaoTri        VARCHAR(18)  NOT NULL,
    MaPhong         VARCHAR(16)  NULL,
    MaThietBi       VARCHAR(16)  NULL,
    MaViPham        VARCHAR(18)  NULL,
    MaCanhBao       VARCHAR(18)  NULL,
    LoaiBaoTri      VARCHAR(20)  NOT NULL,
    NoiDung         VARCHAR(300) NOT NULL,
    SoLuongAnhHuong INT          NULL,
    BatDauDuKien    DATETIME     NOT NULL,
    KetThucDuKien   DATETIME     NOT NULL,
    NgayNghiemThu   DATETIME     NULL,
    TrangThaiBaoTri VARCHAR(25)  NOT NULL DEFAULT 'ChoXuLy',
    KetQuaNghiemThu VARCHAR(300) NULL,
    MaCanBoPhuTrach VARCHAR(20)  NOT NULL,
    PRIMARY KEY (MaBaoTri),
    INDEX idx_bt_thoigian (TrangThaiBaoTri, BatDauDuKien, KetThucDuKien),
    CONSTRAINT fk_bt_phong   FOREIGN KEY (MaPhong)         REFERENCES PHONG_TU_HOC (MaPhong),
    CONSTRAINT fk_bt_tb      FOREIGN KEY (MaThietBi)       REFERENCES THIET_BI (MaThietBi),
    CONSTRAINT fk_bt_vp      FOREIGN KEY (MaViPham)        REFERENCES VI_PHAM (MaViPham),
    CONSTRAINT fk_bt_cb      FOREIGN KEY (MaCanhBao)       REFERENCES CANH_BAO (MaCanhBao),
    CONSTRAINT fk_bt_canbo   FOREIGN KEY (MaCanBoPhuTrach) REFERENCES NGUOI_DUNG (MaNguoiDung),
    CONSTRAINT ck_bt_loai CHECK (LoaiBaoTri IN ('Định kỳ', 'Đột xuất')),
    CONSTRAINT ck_bt_sl CHECK (SoLuongAnhHuong IS NULL OR SoLuongAnhHuong > 0),
    CONSTRAINT ck_bt_thoigian CHECK (KetThucDuKien > BatDauDuKien),
    CONSTRAINT ck_bt_trangthai CHECK (TrangThaiBaoTri IN ('ChoXuLy', 'DangLam', 'DaNghiemThu', 'KhongThePhucHoi')),
    CONSTRAINT ck_bt_mot_doi_tuong CHECK (
        (MaPhong IS NOT NULL AND MaThietBi IS NULL) OR
        (MaPhong IS NULL AND MaThietBi IS NOT NULL)
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 18. Bảng THONG_BAO (ENT-12)
CREATE TABLE IF NOT EXISTS THONG_BAO (
    MaThongBao   VARCHAR(18)  NOT NULL,
    MaNguoiNhan  VARCHAR(20)  NOT NULL,
    MaPhieu      VARCHAR(18)  NULL,
    MaViPham     VARCHAR(18)  NULL,
    MaBaoTri     VARCHAR(18)  NULL,
    LoaiThongBao VARCHAR(50)  NOT NULL,
    NoiDung      VARCHAR(500) NOT NULL,
    KenhGui      VARCHAR(12)  NOT NULL DEFAULT 'Web',
    ThoiDiemTao  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ThoiDiemGui  DATETIME     NULL,
    TrangThaiGui VARCHAR(20)  NOT NULL DEFAULT 'ChoGui',
    PRIMARY KEY (MaThongBao),
    CONSTRAINT fk_thongbao_nguoi   FOREIGN KEY (MaNguoiNhan) REFERENCES NGUOI_DUNG (MaNguoiDung),
    CONSTRAINT fk_thongbao_phieu   FOREIGN KEY (MaPhieu)     REFERENCES PHIEU_DANG_KY (MaPhieu),
    CONSTRAINT fk_thongbao_vipham  FOREIGN KEY (MaViPham)    REFERENCES VI_PHAM (MaViPham),
    CONSTRAINT fk_thongbao_baotri  FOREIGN KEY (MaBaoTri)    REFERENCES BAO_TRI (MaBaoTri),
    CONSTRAINT ck_thongbao_kenh CHECK (KenhGui IN ('Web', 'Email')),
    CONSTRAINT ck_thongbao_trangthai CHECK (TrangThaiGui IN ('ChoGui', 'ThanhCong', 'ThatBai'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 19. Bảng NHAT_KY_HE_THONG (Bổ trợ)
CREATE TABLE IF NOT EXISTS NHAT_KY_HE_THONG (
    MaNhatKy       BIGINT       NOT NULL AUTO_INCREMENT,
    MaNguoiThaoTac VARCHAR(20)  NULL,
    TenDoiTuong    VARCHAR(60)  NOT NULL,
    MaBanGhi       VARCHAR(60)  NOT NULL,
    HanhDong       VARCHAR(30)  NOT NULL,
    GiaTriTruoc    TEXT         NULL,
    GiaTriSau      TEXT         NULL,
    ThoiDiem       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (MaNhatKy),
    INDEX idx_nk_doituong (TenDoiTuong, MaBanGhi),
    CONSTRAINT fk_nk_nguoi FOREIGN KEY (MaNguoiThaoTac) REFERENCES NGUOI_DUNG (MaNguoiDung)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
