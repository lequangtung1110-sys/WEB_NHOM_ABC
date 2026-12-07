"""Controller Phân hệ 3 & 4: Quản lý Kho, Bảo trì, Đánh giá & Báo cáo."""

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.management_schema import (
    GuiDanhGiaRequest,
    NghiemThuBaoTriRequest,
    TaoBaoTriRequest,
    ThemPhongRequest,
    ThemThietBiRequest,
)
from app.services import management_service

router = APIRouter(
    prefix="/api/management",
    tags=["Phân hệ 3 & 4: Kho, Bảo trì, Đánh giá & Báo cáo"],
)


@router.post("/rooms")
def them_phong(payload: ThemPhongRequest, db: Session = Depends(get_db)):
    return management_service.add_room(payload, db)


@router.post("/devices")
def them_thiet_bi(payload: ThemThietBiRequest, db: Session = Depends(get_db)):
    return management_service.add_device(payload, db)


@router.post("/maintenances")
def tao_lich_bao_tri(payload: TaoBaoTriRequest, db: Session = Depends(get_db)):
    return management_service.create_maintenance(payload, db)


@router.get("/maintenances")
def danh_sach_bao_tri(db: Session = Depends(get_db)):
    return management_service.list_maintenances(db)


@router.post("/maintenances/{ma_bao_tri}/complete")
def nghiem_thu_bao_tri(
    ma_bao_tri: str, payload: NghiemThuBaoTriRequest, db: Session = Depends(get_db)
):
    return management_service.complete_maintenance(ma_bao_tri, payload, db)


@router.post("/reviews")
def gui_danh_gia(payload: GuiDanhGiaRequest, db: Session = Depends(get_db)):
    return management_service.submit_review(payload, db)


@router.post("/warnings/{ma_canh_bao}/verify")
def xac_minh_canh_bao(ma_canh_bao: str, db: Session = Depends(get_db)):
    return management_service.verify_warning(ma_canh_bao, db)


@router.get("/dashboard")
def thong_ke_tong_quan(db: Session = Depends(get_db)):
    return management_service.get_dashboard(db)


@router.get("/export/csv")
def xuat_bao_cao_csv(db: Session = Depends(get_db)):
    csv_content = management_service.generate_bookings_csv(db)
    return StreamingResponse(
        iter([csv_content]),
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=BaoCao_MuonPhongThietBi_UED.csv"
        },
    )
