"""Schemas của Phân hệ 3 & 4: Tài nguyên, Bảo trì, Đánh giá & Báo cáo."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ThemPhongRequest(BaseModel):
    ma_phong: str = Field(..., min_length=2, max_length=16)
    ten_phong: str = Field(..., min_length=3, max_length=100)
    toa_nha: str = Field(..., min_length=2, max_length=80)
    tang: Optional[str] = "Tầng 1"
    suc_chua: int = Field(..., gt=0)


class ThemThietBiRequest(BaseModel):
    ma_thiet_bi: str = Field(..., min_length=2, max_length=16)
    ma_loai_thiet_bi: str = "LTB_THUCHANH"
    ten_thiet_bi: str = Field(..., min_length=3, max_length=100)
    vi_tri_luu_tru: str = "Kho thiết bị A1-102"
    don_vi_tinh: str = "cái"
    so_luong_tong: int = Field(..., gt=0)


class TaoBaoTriRequest(BaseModel):
    loai_doi_tuong: str = Field(..., description="PHONG hoặc THIET_BI")
    ma_doi_tuong: str = Field(..., min_length=2)
    noi_dung: str = Field(..., min_length=3, max_length=300)
    so_luong_anh_huong: int = Field(1, gt=0)
    bat_dau_du_kien: datetime
    ket_thuc_du_kien: datetime
    ma_can_bo: Optional[str] = None


class NghiemThuBaoTriRequest(BaseModel):
    ket_qua_nghiem_thu: str = Field(..., min_length=2, max_length=300)


class GuiDanhGiaRequest(BaseModel):
    ma_phieu: str
    ma_nguoi_danh_gia: Optional[str] = None
    diem: int = Field(..., ge=1, le=5)
    noi_dung: Optional[str] = ""
