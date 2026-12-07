"""Schemas của Phân hệ 1: Đăng ký, Đăng nhập, Quản trị tài khoản & Quy định."""

import re
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class LoginRequest(BaseModel):
    tai_khoan: str = Field(..., min_length=2, max_length=150, description="Mã số trường hoặc Email @ued.udn.vn")
    mat_khau: str = Field(..., min_length=1, max_length=100, description="Mật khẩu đăng nhập")


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ho_ten: str = Field(..., min_length=2, max_length=100)
    ma_so_truong: str = Field(..., min_length=3, max_length=25)
    email: str = Field(..., min_length=5, max_length=150)
    khoa_bo_mon: str = Field(..., min_length=2, max_length=120)
    lop: str = Field(..., min_length=2, max_length=50)
    so_dien_thoai: str = Field(..., min_length=9, max_length=15)
    mat_khau: str = Field(..., min_length=6, max_length=100)
    xac_nhan_mat_khau: str = Field(..., min_length=6, max_length=100)

    @field_validator("ma_so_truong")
    @classmethod
    def validate_ma_so(cls, v: str) -> str:
        val = v.strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]{3,25}", val):
            raise ValueError("Mã sinh viên chỉ được chứa chữ cái, số, dấu gạch ngang hoặc gạch dưới.")
        return val

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        val = v.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", val):
            raise ValueError("Địa chỉ email không đúng định dạng.")
        return val

    @field_validator("so_dien_thoai")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        val = v.strip()
        if not re.fullmatch(r"(\+84|0)[0-9]{8,12}", val):
            raise ValueError("Số điện thoại không hợp lệ (ví dụ: 0905123456).")
        return val

    @model_validator(mode="after")
    def validate_passwords_match(self):
        if self.mat_khau != self.xac_nhan_mat_khau:
            raise ValueError("Mật khẩu xác nhận không khớp.")
        return self


class CapNhatQuyDinhRequest(BaseModel):
    ten_quy_dinh: str = Field(..., min_length=3, max_length=100)
    so_thiet_bi_toi_da: int = Field(..., gt=0)
    phut_cho_nhan: int = Field(..., ge=5)
    phut_huy_truoc: int = Field(60, ge=0)
    phat_tra_tre_moi_gio: float = Field(..., ge=0)
    ma_admin: Optional[str] = None
