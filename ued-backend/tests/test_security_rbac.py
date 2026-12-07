"""Kiểm thử tích hợp bảo mật: xác thực JWT/HMAC, phân quyền 4 vai trò RBAC và chống IDOR."""

import asyncio
import json
import os
import sys
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SECRET_KEY"] = "test-only-secret-key-for-rbac-suite"

from sqlalchemy import BigInteger, create_engine  # noqa: E402
from sqlalchemy.ext.compiler import compiles  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core.database import Base, get_db  # noqa: E402
from app.core.security import create_access_token, hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import (  # noqa: E402
    LoaiThietBi,
    NguoiDung,
    PhongTuHoc,
    QuyDinhMuon,
    QuyenChucNang,
    ThietBi,
    ThongBao,
    VaiTro,
    VaiTroQuyen,
)


@compiles(BigInteger, "sqlite")
def _compile_big_int_sqlite(type_, compiler, **kw):
    return "INTEGER"


class _ResponseObj:
    def __init__(self, status_code: int, body: bytes, headers: dict):
        self.status_code = status_code
        self._body = body
        self.headers = headers

    @property
    def text(self) -> str:
        return self._body.decode("utf-8", errors="replace")

    def json(self):
        return json.loads(self.text)


class _ASGIClient:
    """ASGI client nhẹ dùng trực tiếp với Starlette/FastAPI mà không cần thư viện ngoài."""

    def __init__(self, asgi_app):
        self.app = asgi_app

    async def _request_async(
        self, method: str, url: str, json_body=None, headers=None
    ) -> _ResponseObj:
        parsed = urlsplit(url)
        body_bytes = b""
        req_headers = []
        if headers:
            for k, v in headers.items():
                req_headers.append((k.lower().encode("latin-1"), v.encode("latin-1")))
        if json_body is not None:
            body_bytes = json.dumps(json_body).encode("utf-8")
            req_headers.append((b"content-type", b"application/json"))
            req_headers.append((b"content-length", str(len(body_bytes)).encode("ascii")))

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method.upper(),
            "scheme": "http",
            "path": parsed.path,
            "raw_path": parsed.path.encode("ascii"),
            "query_string": parsed.query.encode("ascii"),
            "headers": req_headers,
            "client": ("127.0.0.1", 12345),
            "server": ("testserver", 80),
        }

        sent = False
        status_code = 500
        resp_headers = {}
        chunks = []

        async def receive():
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": body_bytes, "more_body": False}
            return {"type": "http.disconnect"}

        async def send(message):
            nonlocal status_code, resp_headers
            if message["type"] == "http.response.start":
                status_code = message["status"]
                resp_headers = {
                    k.decode("latin-1").lower(): v.decode("latin-1")
                    for k, v in message.get("headers", [])
                }
            elif message["type"] == "http.response.body":
                chunks.append(message.get("body", b""))

        await self.app(scope, receive, send)
        return _ResponseObj(status_code, b"".join(chunks), resp_headers)

    def request(self, method: str, url: str, json=None, headers=None) -> _ResponseObj:
        return asyncio.run(
            self._request_async(method, url, json_body=json, headers=headers)
        )

    def get(self, url: str, headers=None) -> _ResponseObj:
        return self.request("GET", url, headers=headers)

    def post(self, url: str, json=None, headers=None) -> _ResponseObj:
        return self.request("POST", url, json=json, headers=headers)


class SecurityRBACTestCase(unittest.TestCase):
    """Kiểm thử toàn diện xác thực, phân quyền RBAC và cô lập quyền sở hữu."""

    @classmethod
    def setUpClass(cls):
        engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        cls.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base.metadata.create_all(bind=engine)

        db = cls.SessionLocal()
        try:
            db.add_all(
                [
                    VaiTro(MaVaiTro="SINHVIEN", TenVaiTro="Sinh viên", ConHieuLuc=True),
                    VaiTro(MaVaiTro="GIANGVIEN", TenVaiTro="Giảng viên", ConHieuLuc=True),
                    VaiTro(MaVaiTro="CANBO", TenVaiTro="Cán bộ quản lý", ConHieuLuc=True),
                    VaiTro(MaVaiTro="ADMIN", TenVaiTro="Quản trị viên", ConHieuLuc=True),
                ]
            )
            db.add_all(
                [
                    QuyenChucNang(
                        MaQuyen="PHAN_QUYEN_RBAC", TenQuyen="RBAC", MaChucNangBFD="1.2.2"
                    ),
                    QuyenChucNang(
                        MaQuyen="NHAT_KY_XEM", TenQuyen="Audit", MaChucNangBFD="1.1.2"
                    ),
                ]
            )
            db.add_all(
                [
                    VaiTroQuyen(MaVaiTro="ADMIN", MaQuyen="PHAN_QUYEN_RBAC"),
                    VaiTroQuyen(MaVaiTro="ADMIN", MaQuyen="NHAT_KY_XEM"),
                ]
            )

            pw = hash_password("TestPass@2026")
            db.add_all(
                [
                    NguoiDung(
                        MaNguoiDung="ND001",
                        MaSoTruong="ADMIN01",
                        HoTen="Admin Test",
                        EmailTruong="admin.test@ued.udn.vn",
                        MatKhauBam=pw,
                        LoaiNguoiDung="Admin",
                        MaVaiTro="ADMIN",
                        TrangThaiHoSo="HoatDong",
                        TrangThaiQuyenMuon="DuocMuon",
                    ),
                    NguoiDung(
                        MaNguoiDung="ND002",
                        MaSoTruong="CB001",
                        HoTen="CanBo Test",
                        EmailTruong="canbo.test@ued.udn.vn",
                        MatKhauBam=pw,
                        LoaiNguoiDung="CB",
                        MaVaiTro="CANBO",
                        TrangThaiHoSo="HoatDong",
                        TrangThaiQuyenMuon="DuocMuon",
                    ),
                    NguoiDung(
                        MaNguoiDung="ND003",
                        MaSoTruong="GV001",
                        HoTen="GiangVien Test",
                        EmailTruong="gv.test@ued.udn.vn",
                        MatKhauBam=pw,
                        LoaiNguoiDung="GV",
                        MaVaiTro="GIANGVIEN",
                        TrangThaiHoSo="HoatDong",
                        TrangThaiQuyenMuon="DuocMuon",
                    ),
                    NguoiDung(
                        MaNguoiDung="ND004",
                        MaSoTruong="24SPT001",
                        HoTen="SinhVien 1",
                        EmailTruong="sv1.test@ued.udn.vn",
                        MatKhauBam=pw,
                        LoaiNguoiDung="SV",
                        KhoaBoMon="Khoa Toan-Tin",
                        Lop="24SPT",
                        MaVaiTro="SINHVIEN",
                        TrangThaiHoSo="HoatDong",
                        TrangThaiQuyenMuon="DuocMuon",
                    ),
                    NguoiDung(
                        MaNguoiDung="ND005",
                        MaSoTruong="24CNTT01",
                        HoTen="SinhVien 2",
                        EmailTruong="sv2.test@ued.udn.vn",
                        MatKhauBam=pw,
                        LoaiNguoiDung="SV",
                        KhoaBoMon="Khoa Toan-Tin",
                        Lop="24CNTT1",
                        MaVaiTro="SINHVIEN",
                        TrangThaiHoSo="HoatDong",
                        TrangThaiQuyenMuon="DuocMuon",
                    ),
                ]
            )
            db.add(
                QuyDinhMuon(
                    MaQuyDinh="QD_TEST",
                    TenQuyDinh="Quy dinh Test",
                    SoThietBiToiDa=5,
                    PhutChoNhan=30,
                    PhutHuyTruoc=60,
                    PhatTraTreMoiGio=20000,
                    HieuLucTu=datetime.now() - timedelta(days=1),
                    HieuLucDen=None,
                    MaNguoiCapNhat="ND001",
                )
            )
            db.add(
                PhongTuHoc(
                    MaPhong="P_TH01",
                    TenPhong="Phong 01",
                    ToaNha="A1",
                    Tang="Tang 1",
                    SucChua=12,
                    TrangThaiPhucVu="SanSang",
                )
            )
            db.add(LoaiThietBi(MaLoaiThietBi="LTB_THUCHANH", TenLoai="Thiet bi thuc hanh"))
            db.add(
                ThietBi(
                    MaThietBi="TB_MC01",
                    MaLoaiThietBi="LTB_THUCHANH",
                    TenThietBi="May chieu 01",
                    ViTriLuuTru="Kho A1",
                    DonViTinh="cai",
                    SoLuongTong=5,
                    TrangThaiPhucVu="HoatDong",
                )
            )
            db.add(
                ThongBao(
                    MaThongBao="TB_TEST_01",
                    MaNguoiNhan="ND004",
                    LoaiThongBao="TEST",
                    NoiDung="Thong bao rieng SV1",
                )
            )
            db.commit()
        finally:
            db.close()

        def _override_get_db():
            session = cls.SessionLocal()
            try:
                yield session
            finally:
                session.close()

        app.dependency_overrides[get_db] = _override_get_db
        cls.client = _ASGIClient(app)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.pop(get_db, None)

    def _login(self, account: str) -> str:
        res = self.client.post(
            "/api/auth/login",
            json={"tai_khoan": account, "mat_khau": "TestPass@2026"},
        )
        self.assertEqual(res.status_code, 200, res.text)
        return res.json()["access_token"]

    @staticmethod
    def _auth(token: str) -> dict:
        return {"Authorization": f"Bearer {token}"}

    def test_01_unauthenticated_and_invalid_tokens_return_401(self):
        unauth_cases = [
            ("GET", "/api/auth/me", None),
            ("POST", "/api/auth/logout", None),
            ("GET", "/api/auth/permissions", None),
            ("GET", "/api/auth/audit-logs", None),
            ("GET", "/api/auth/notifications/ND004", None),
            ("GET", "/api/auth/users", None),
            ("POST", "/api/auth/users/ND004/toggle-status", None),
            ("GET", "/api/auth/rules", None),
            (
                "POST",
                "/api/auth/rules",
                {
                    "ten_quy_dinh": "Hack",
                    "so_thiet_bi_toi_da": 99,
                    "phut_cho_nhan": 10,
                    "phat_tra_tre_moi_gio": 0,
                },
            ),
            ("POST", "/api/auth/run-cronjob", None),
            (
                "GET",
                "/api/bookings/available?bat_dau=2026-12-20T08:00:00&ket_thuc=2026-12-20T10:00:00",
                None,
            ),
            (
                "POST",
                "/api/bookings",
                {
                    "bat_dau_du_kien": "2026-12-20T08:00:00",
                    "ket_thuc_du_kien": "2026-12-20T10:00:00",
                    "muc_dich": "Test",
                    "danh_sach_phong": [{"ma_phong": "P_TH01", "so_nguoi_du_kien": 2}],
                },
            ),
            ("GET", "/api/bookings", None),
            ("POST", "/api/bookings/PDK1/cancel", {"ly_do_huy": "Test"}),
            ("POST", "/api/bookings/PDK1/review", {"chap_thuan": True}),
            ("POST", "/api/bookings/PDK1/checkin", {}),
            ("POST", "/api/bookings/PDK1/checkout", {}),
            ("GET", "/api/bookings/violations", None),
            ("POST", "/api/bookings/violations/VP1/resolve", {"ma_bien_lai": "BL1"}),
            (
                "POST",
                "/api/management/rooms",
                {"ma_phong": "P_NEW", "ten_phong": "Phong Moi", "toa_nha": "A1", "suc_chua": 10},
            ),
            (
                "POST",
                "/api/management/devices",
                {"ma_thiet_bi": "TB_NEW", "ten_thiet_bi": "TB Moi", "so_luong_tong": 2},
            ),
            (
                "POST",
                "/api/management/maintenances",
                {
                    "loai_doi_tuong": "PHONG",
                    "ma_doi_tuong": "P_TH01",
                    "noi_dung": "Bao tri",
                    "bat_dau_du_kien": "2026-12-25T08:00:00",
                    "ket_thuc_du_kien": "2026-12-25T10:00:00",
                },
            ),
            ("GET", "/api/management/maintenances", None),
            (
                "POST",
                "/api/management/maintenances/BT1/complete",
                {"ket_qua_nghiem_thu": "OK"},
            ),
            ("POST", "/api/management/reviews", {"ma_phieu": "PDK1", "diem": 5}),
            ("POST", "/api/management/warnings/CB1/verify", None),
            ("GET", "/api/management/dashboard", None),
            ("GET", "/api/management/export/csv", None),
        ]
        for method, path, body in unauth_cases:
            r = self.client.request(method, path, json=body)
            self.assertEqual(
                r.status_code,
                401,
                f"Expected 401 for unauth {method} {path}, got {r.status_code}: {r.text}",
            )

        self.assertEqual(
            self.client.get("/api/auth/me", headers=self._auth("invalid.token.value")).status_code,
            401,
        )
        expired_tok = create_access_token("ND004", "SINHVIEN", expires_seconds=-10)
        self.assertEqual(
            self.client.get("/api/auth/me", headers=self._auth(expired_tok)).status_code,
            401,
        )

    def test_02_register_blocks_privilege_escalation(self):
        reg_payload = {
            "ho_ten": "Sinh Vien Moi",
            "ma_so_truong": "24NEW01",
            "email": "newsv@ued.udn.vn",
            "khoa_bo_mon": "Khoa Toan-Tin",
            "lop": "24CNTT",
            "so_dien_thoai": "0905123456",
            "mat_khau": "StrongPass123",
            "xac_nhan_mat_khau": "StrongPass123",
        }
        self.assertEqual(
            self.client.post("/api/auth/register", json={**reg_payload, "ma_vai_tro": "ADMIN"}).status_code,
            422,
        )
        self.assertEqual(
            self.client.post("/api/auth/register", json={**reg_payload, "loai_nguoi_dung": "Admin"}).status_code,
            422,
        )
        r_reg = self.client.post("/api/auth/register", json=reg_payload)
        self.assertEqual(r_reg.status_code, 201, r_reg.text)
        self.assertEqual(r_reg.json()["ma_vai_tro"], "SINHVIEN")

    def test_03_rbac_wrong_roles_return_403(self):
        tok_cb = self._login("CB001")
        tok_gv = self._login("GV001")
        tok_sv1 = self._login("24SPT001")

        staff_or_admin_only = [
            ("POST", "/api/bookings/PDK_X/review", {"chap_thuan": True}),
            ("POST", "/api/bookings/PDK_X/checkin", {}),
            ("POST", "/api/bookings/PDK_X/checkout", {}),
            ("GET", "/api/bookings/violations", None),
            ("POST", "/api/bookings/violations/VP_X/resolve", {"ma_bien_lai": "BL"}),
            (
                "POST",
                "/api/management/rooms",
                {"ma_phong": "P_X", "ten_phong": "PX", "toa_nha": "A1", "suc_chua": 5},
            ),
            (
                "POST",
                "/api/management/devices",
                {"ma_thiet_bi": "TB_X", "ten_thiet_bi": "TBX", "so_luong_tong": 1},
            ),
            (
                "POST",
                "/api/management/maintenances",
                {
                    "loai_doi_tuong": "PHONG",
                    "ma_doi_tuong": "P_TH01",
                    "noi_dung": "Test",
                    "bat_dau_du_kien": "2026-12-26T08:00:00",
                    "ket_thuc_du_kien": "2026-12-26T10:00:00",
                },
            ),
            ("GET", "/api/management/maintenances", None),
            (
                "POST",
                "/api/management/maintenances/BT_X/complete",
                {"ket_qua_nghiem_thu": "OK"},
            ),
            ("POST", "/api/management/warnings/CB_X/verify", None),
            ("GET", "/api/management/dashboard", None),
            ("GET", "/api/management/export/csv", None),
        ]
        admin_only = [
            ("GET", "/api/auth/permissions", None),
            ("GET", "/api/auth/audit-logs", None),
            ("GET", "/api/auth/users", None),
            ("POST", "/api/auth/users/ND005/toggle-status", None),
            (
                "POST",
                "/api/auth/rules",
                {
                    "ten_quy_dinh": "Rule Test",
                    "so_thiet_bi_toi_da": 3,
                    "phut_cho_nhan": 20,
                    "phat_tra_tre_moi_gio": 10000,
                },
            ),
            ("POST", "/api/auth/run-cronjob", None),
        ]

        for role_name, tok in [("SINHVIEN", tok_sv1), ("GIANGVIEN", tok_gv)]:
            for method, path, body in staff_or_admin_only + admin_only:
                r = self.client.request(method, path, json=body, headers=self._auth(tok))
                self.assertEqual(
                    r.status_code,
                    403,
                    f"Expected 403 for {role_name} on {method} {path}, got {r.status_code}",
                )

        for method, path, body in admin_only:
            r = self.client.request(method, path, json=body, headers=self._auth(tok_cb))
            self.assertEqual(
                r.status_code,
                403,
                f"Expected 403 for CANBO on {method} {path}, got {r.status_code}",
            )

    def test_04_ownership_and_authorized_workflows(self):
        tok_admin = self._login("ADMIN01")
        tok_cb = self._login("CB001")
        tok_gv = self._login("GV001")
        tok_sv1 = self._login("24SPT001")
        tok_sv2 = self._login("24CNTT01")

        # Sinh vien khong duoc dat ho sinh vien khac
        r_idor = self.client.post(
            "/api/bookings",
            json={
                "ma_nguoi_muon": "ND005",
                "bat_dau_du_kien": "2026-12-20T08:00:00",
                "ket_thuc_du_kien": "2026-12-20T10:00:00",
                "muc_dich": "Impersonate",
                "danh_sach_phong": [{"ma_phong": "P_TH01", "so_nguoi_du_kien": 3}],
            },
            headers=self._auth(tok_sv1),
        )
        self.assertEqual(r_idor.status_code, 403)

        r_b1 = self.client.post(
            "/api/bookings",
            json={
                "bat_dau_du_kien": "2026-12-20T08:00:00",
                "ket_thuc_du_kien": "2026-12-20T10:00:00",
                "muc_dich": "SV1 hoc nhom",
                "danh_sach_phong": [{"ma_phong": "P_TH01", "so_nguoi_du_kien": 4}],
                "danh_sach_thiet_bi": [{"ma_thiet_bi": "TB_MC01", "so_luong_muon": 1}],
            },
            headers=self._auth(tok_sv1),
        )
        self.assertEqual(r_b1.status_code, 200, r_b1.text)
        pdk_sv1 = r_b1.json()["ma_phieu"]

        time.sleep(1.1)
        r_b2 = self.client.post(
            "/api/bookings",
            json={
                "bat_dau_du_kien": "2026-12-21T08:00:00",
                "ket_thuc_du_kien": "2026-12-21T10:00:00",
                "muc_dich": "SV2 hoc nhom",
                "danh_sach_thiet_bi": [{"ma_thiet_bi": "TB_MC01", "so_luong_muon": 1}],
            },
            headers=self._auth(tok_sv2),
        )
        self.assertEqual(r_b2.status_code, 200, r_b2.text)
        pdk_sv2 = r_b2.json()["ma_phieu"]

        # Co lap danh sach phieu & thong bao theo chu so huu
        list_sv1 = self.client.get("/api/bookings", headers=self._auth(tok_sv1)).json()
        list_sv2 = self.client.get("/api/bookings", headers=self._auth(tok_sv2)).json()
        self.assertTrue(all(b["ma_nguoi_muon"] == "ND004" for b in list_sv1))
        self.assertTrue(any(b["ma_phieu"] == pdk_sv1 for b in list_sv1))
        self.assertTrue(all(b["ma_nguoi_muon"] == "ND005" for b in list_sv2))
        self.assertTrue(any(b["ma_phieu"] == pdk_sv2 for b in list_sv2))

        self.assertEqual(
            self.client.post(
                f"/api/bookings/{pdk_sv1}/cancel",
                json={"ly_do_huy": "Hack"},
                headers=self._auth(tok_sv2),
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get("/api/auth/notifications/ND004", headers=self._auth(tok_sv2)).status_code,
            403,
        )
        self.assertEqual(
            self.client.get("/api/auth/notifications/ND004", headers=self._auth(tok_sv1)).status_code,
            200,
        )

        # Luong GIANGVIEN
        self.assertEqual(
            self.client.get("/api/auth/rules", headers=self._auth(tok_gv)).status_code, 200
        )
        self.assertEqual(
            self.client.get(
                "/api/bookings/available?bat_dau=2026-12-22T08:00:00&ket_thuc=2026-12-22T10:00:00",
                headers=self._auth(tok_gv),
            ).status_code,
            200,
        )
        r_gv = self.client.post(
            "/api/bookings",
            json={
                "bat_dau_du_kien": "2026-12-22T08:00:00",
                "ket_thuc_du_kien": "2026-12-22T10:00:00",
                "muc_dich": "Giang vien giang day",
                "danh_sach_phong": [{"ma_phong": "P_TH01", "so_nguoi_du_kien": 5}],
            },
            headers=self._auth(tok_gv),
        )
        self.assertEqual(r_gv.status_code, 200, r_gv.text)
        pdk_gv = r_gv.json()["ma_phieu"]
        self.assertEqual(
            self.client.post(
                f"/api/bookings/{pdk_gv}/cancel",
                json={"ly_do_huy": "Doi lich"},
                headers=self._auth(tok_gv),
            ).status_code,
            200,
        )

        # Luong CANBO: duyet, check-in, check-out, xu ly vi pham, bao tri, dashboard, CSV
        self.assertEqual(
            self.client.post(
                f"/api/bookings/{pdk_sv1}/review",
                json={"ma_can_bo": "SPOOF", "chap_thuan": True},
                headers=self._auth(tok_cb),
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                f"/api/bookings/{pdk_sv1}/checkin",
                json={},
                headers=self._auth(tok_cb),
            ).status_code,
            200,
        )
        sv1_detail = [
            b
            for b in self.client.get("/api/bookings", headers=self._auth(tok_cb)).json()
            if b["ma_phieu"] == pdk_sv1
        ][0]
        ct_tb_id = sv1_detail["chi_tiet_thiet_bi"][0]["ma_ct_thiet_bi"]
        r_co = self.client.post(
            f"/api/bookings/{pdk_sv1}/checkout",
            json={
                "danh_sach_thiet_bi_tra": [
                    {"ma_ct_thiet_bi": ct_tb_id, "so_luong_hu_hong": 1, "mo_ta": "Hong"}
                ]
            },
            headers=self._auth(tok_cb),
        )
        self.assertEqual(r_co.status_code, 200)
        self.assertTrue(r_co.json()["co_vi_pham"])

        vps = self.client.get("/api/bookings/violations", headers=self._auth(tok_cb)).json()
        self.assertGreaterEqual(len(vps), 1)
        self.assertEqual(
            self.client.post(
                f"/api/bookings/violations/{vps[0]['ma_vi_pham']}/resolve",
                json={"ma_bien_lai": "BL-001"},
                headers=self._auth(tok_cb),
            ).status_code,
            200,
        )

        # Chi chu phieu moi duoc danh gia
        self.assertEqual(
            self.client.post(
                "/api/management/reviews",
                json={"ma_phieu": pdk_sv1, "diem": 2, "noi_dung": "Co su co"},
                headers=self._auth(tok_sv2),
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                "/api/management/reviews",
                json={"ma_phieu": pdk_sv1, "diem": 2, "noi_dung": "May chieu mo"},
                headers=self._auth(tok_sv1),
            ).status_code,
            200,
        )

        dash = self.client.get("/api/management/dashboard", headers=self._auth(tok_cb))
        self.assertEqual(dash.status_code, 200)
        cb_id = dash.json()["canh_bao_moi"][0]["ma_canh_bao"]
        self.assertEqual(
            self.client.post(
                f"/api/management/warnings/{cb_id}/verify", headers=self._auth(tok_cb)
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.get("/api/management/export/csv", headers=self._auth(tok_cb)).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                "/api/management/rooms",
                json={"ma_phong": "P_TH99", "ten_phong": "Phong 99", "toa_nha": "C1", "suc_chua": 20},
                headers=self._auth(tok_cb),
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                "/api/management/devices",
                json={"ma_thiet_bi": "TB_NEW99", "ten_thiet_bi": "Loa 99", "so_luong_tong": 4},
                headers=self._auth(tok_cb),
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                "/api/management/maintenances",
                json={
                    "loai_doi_tuong": "PHONG",
                    "ma_doi_tuong": "P_TH99",
                    "noi_dung": "Bao tri dinh ky",
                    "bat_dau_du_kien": "2026-12-27T08:00:00",
                    "ket_thuc_du_kien": "2026-12-27T12:00:00",
                },
                headers=self._auth(tok_cb),
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                "/api/bookings",
                json={
                    "bat_dau_du_kien": "2026-12-27T09:00:00",
                    "ket_thuc_du_kien": "2026-12-27T11:00:00",
                    "muc_dich": "Test bao tri",
                    "danh_sach_phong": [{"ma_phong": "P_TH99", "so_nguoi_du_kien": 5}],
                },
                headers=self._auth(tok_sv1),
            ).status_code,
            409,
        )
        bts = self.client.get("/api/management/maintenances", headers=self._auth(tok_cb)).json()
        self.assertEqual(
            self.client.post(
                f"/api/management/maintenances/{bts[0]['ma_bao_tri']}/complete",
                json={"ket_qua_nghiem_thu": "Tot"},
                headers=self._auth(tok_cb),
            ).status_code,
            200,
        )

        # Luong ADMIN
        self.assertEqual(
            self.client.get("/api/auth/users", headers=self._auth(tok_admin)).status_code, 200
        )
        self.assertEqual(
            self.client.get("/api/auth/permissions", headers=self._auth(tok_admin)).status_code, 200
        )
        self.assertEqual(
            self.client.get("/api/auth/audit-logs", headers=self._auth(tok_admin)).status_code, 200
        )
        self.assertEqual(
            self.client.post(
                "/api/auth/rules",
                json={
                    "ten_quy_dinh": "Quy dinh moi",
                    "so_thiet_bi_toi_da": 6,
                    "phut_cho_nhan": 25,
                    "phat_tra_tre_moi_gio": 15000,
                },
                headers=self._auth(tok_admin),
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post("/api/auth/run-cronjob", headers=self._auth(tok_admin)).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                "/api/auth/users/ND001/toggle-status", headers=self._auth(tok_admin)
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.post(
                "/api/auth/users/ND005/toggle-status", headers=self._auth(tok_admin)
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.get("/api/auth/me", headers=self._auth(tok_sv2)).status_code, 403
        )
        self.assertEqual(
            self.client.post(
                "/api/auth/login",
                json={"tai_khoan": "24CNTT01", "mat_khau": "TestPass@2026"},
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                "/api/auth/users/ND005/toggle-status", headers=self._auth(tok_admin)
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.post("/api/auth/logout", headers=self._auth(tok_sv1)).status_code, 200
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
