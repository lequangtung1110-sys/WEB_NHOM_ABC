"""Schemas của Phân hệ 2: Tra cứu, Đăng ký, Duyệt, Giao - Nhận & Vi phạm."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class PhongDatItem(BaseModel):
    ma_phong: str
    so_nguoi_du_kien: int = Field(..., gt=0)


class ThietBiDatItem(BaseModel):
    ma_thiet_bi: str
    so_luong_muon: int = Field(..., gt=0)


class TaoPhieuRequest(BaseModel):
    ma_nguoi_muon: Optional[str] = None
    bat_dau_du_kien: datetime
    ket_thuc_du_kien: datetime
    muc_dich: str = Field(..., min_length=3, max_length=250)
    danh_sach_phong: List[PhongDatItem] = []
    danh_sach_thiet_bi: List[ThietBiDatItem] = []


class HuyPhieuRequest(BaseModel):
    ly_do_huy: str = Field(..., min_length=2, max_length=255)


class DuyetPhieuRequest(BaseModel):
    ma_can_bo: Optional[str] = None
    chap_thuan: bool
    ly_do_tu_choi: Optional[str] = None


class CheckInRequest(BaseModel):
    ma_can_bo: Optional[str] = None
    ghi_chu: Optional[str] = "Bàn giao đầy đủ, tài nguyên hoạt động bình thường"


class ThietBiThuHoiItem(BaseModel):
    ma_ct_thiet_bi: int
    so_luong_hu_hong: int = Field(0, ge=0)
    mo_ta: Optional[str] = None


class CheckOutRequest(BaseModel):
    ma_can_bo: Optional[str] = None
    ghi_chu: Optional[str] = "Thu hồi tài nguyên sau sử dụng"
    danh_sach_thiet_bi_tra: List[ThietBiThuHoiItem] = []


class GiaiQuyetViPhamRequest(BaseModel):
    ma_bien_lai: str = Field(..., min_length=2, max_length=60)
