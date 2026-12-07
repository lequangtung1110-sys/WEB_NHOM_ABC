# Bảng phân công và tiến độ thực hiện — Nhóm WEB_NHOM_ABC

**Đề tài:** Xây dựng Website quản lí phòng tự học, thiết bị thực hành cho sinh viên Trường Đại học Sư phạm – Đại học Đà Nẵng  
**Giảng viên hướng dẫn:** TS. Đặng Hùng Vĩ  
**Đặc tả chuẩn:** `NHÓM ABC BÁO CÁO GIỮA KÌ.docx` (4 phân hệ, 10 chức năng, 25 mô đun, 20 yêu cầu chức năng `FR-01..FR-20`, 10 quy tắc nghiệp vụ `BR-01..BR-10`, 19 bảng CSDL)

---

## 1. Phân công phụ trách theo thành viên

| STT | Thành viên | Vai trò / Nhiệm vụ chính | Phân hệ / Mô đun phụ trách |
| --- | --- | --- | --- |
| 1 | **Lê Quang Tùng** (Trưởng nhóm) | CSDL (19 bảng, `schema.sql`, `seed.sql`), kiến trúc MVC, mô đun dùng chung, tích hợp hệ thống & Cloud | `core/`, `models/`, `NHAT_KY_HE_THONG`, tích hợp & triển khai |
| 2 | **Đoàn Trung Đạo** | Quản lý hệ thống và người dùng | Phân hệ 1 (`MOD-01-01` → `MOD-01-07`, `FR-01` → `FR-05`) |
| 3 | **Nguyễn Triệu Phúc Uy** | Quản lý nghiệp vụ mượn – trả | Phân hệ 2 (`MOD-02-01` → `MOD-02-09`, `FR-06` → `FR-14`) |
| 4 | **Ngô Văn Đạt** | Quản lý tài nguyên và bảo trì | Phân hệ 3 (`MOD-03-01` → `MOD-03-05`, `FR-15` → `FR-16`) |
| 5 | **Hồ Sĩ Quân** | Báo cáo, thống kê và đánh giá | Phân hệ 4 (`MOD-04-01` → `MOD-04-04`, `FR-17` → `FR-20`) |

---

## 2. Theo dõi tiến độ thực tế theo giai đoạn

### Giai đoạn 1: Chuẩn hóa dự án — **Hoàn thành (100%)**
| Công việc | Phụ trách dự kiến | Thực hiện thực tế | Trạng thái | Ghi chú |
| --- | --- | --- | --- | --- |
| Đọc báo cáo giữa kỳ & phân tích mã nguồn gốc | Lê Quang Tùng | Lê Quang Tùng | Hoàn thành | Đối chiếu đủ 4 phân hệ, 25 mô đun, 20 FR, 19 bảng |
| Xử lý thư mục `ued-backend/ued-backend` lồng 2 cấp | Lê Quang Tùng | Lê Quang Tùng | Hoàn thành | Giữ nguyên file ZIP gốc và báo cáo trên máy |
| Tạo `.gitignore` & `.env.example` | Lê Quang Tùng | Lê Quang Tùng | Hoàn thành | Loại trừ `venv/`, `*.zip`, `__pycache__/`, `.env`, `*.docx` |
| Tổ chức mã nguồn theo MVC (`core/`, `models/`, `schemas/`, `services/`, `controllers/`, `views/`) | Lê Quang Tùng | Lê Quang Tùng | Hoàn thành | Tách mô đun dùng chung và mô đun riêng theo 4 phân hệ |
| Tạo nhánh tích hợp riêng `integration/hoan-thien-he-thong` | Lê Quang Tùng | Lê Quang Tùng | Hoàn thành | Chưa push lên GitHub khi chưa xác nhận |

### Giai đoạn 2: Cơ sở dữ liệu, Mô đun dùng chung & 25 Mô đun nghiệp vụ — **Đang thực hiện**
| Hạng mục | Mô đun / Bảng | Phụ trách dự kiến | Thực hiện thực tế | Trạng thái | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| Hoàn thiện đủ 19 bảng ORM & ràng buộc đối chiếu Mục 6 | 19 bảng (`VAI_TRO` → `NHAT_KY_HE_THONG`) | Lê Quang Tùng | Lê Quang Tùng | Đang thực hiện | Bổ sung `QUYEN_CHUC_NANG`, `VAI_TRO_QUYEN`, `LOAI_THIET_BI`, `NHAT_KY_HE_THONG` |
| Tạo `database/schema.sql` & `database/seed.sql` | MySQL 8+ UTF8MB4 | Lê Quang Tùng | Lê Quang Tùng | Đang thực hiện | Dữ liệu thử nghiệm, không dùng thông tin cá nhân thật |
| Cơ chế xác thực, phân quyền RBAC & nhật ký dùng chung | `app/core/security.py`, `audit_service.py` | Lê Quang Tùng & Đoàn Trung Đạo | Lê Quang Tùng | Đang thực hiện | Hỗ trợ kiểm tra quyền phía server & ghi `NHAT_KY_HE_THONG` |
| Phân hệ 1: Hệ thống & Người dùng | `MOD-01-01` → `MOD-01-07` | Đoàn Trung Đạo | Đang hoàn thiện | Đã hoàn thiện đăng ký (`POST /api/auth/register`), đăng nhập (`POST /api/auth/login`), đăng xuất (`POST /api/auth/logout`), sửa lỗi 401, tách giao diện `login.html` và `register.html` | Đã loại bỏ đăng nhập nhanh giả lập; kiểm thử tích hợp đang chờ chạy trên host |
| Phân hệ 2: Nghiệp vụ Mượn – Trả | `MOD-02-01` → `MOD-02-09` | Nguyễn Triệu Phúc Uy | Chờ triển khai tiếp | Chưa hoàn thiện | Đã có luồng chính; cần bổ sung chặn bảo trì phòng, hạn hủy/nhận, mất TB |
| Phân hệ 3: Tài nguyên & Bảo trì | `MOD-03-01` → `MOD-03-05` | Ngô Văn Đạt | Chờ triển khai tiếp | Chưa hoàn thiện | Cần bổ sung sửa/đóng/thanh lý tài nguyên, kiểm tra trùng lịch bảo trì |
| Phân hệ 4: Báo cáo, Thống kê & Đánh giá | `MOD-04-01` → `MOD-04-04` | Hồ Sĩ Quân | Chờ triển khai tiếp | Chưa hoàn thiện | Cần bổ sung báo cáo theo kỳ/giờ cao điểm, báo cáo vi phạm, từ khóa cảnh báo |

### Giai đoạn 3: Hoàn thiện giao diện (`HTML`, `CSS`, `JavaScript`) — **Chưa bắt đầu**
- Tách CSS/JS vào `app/views/static/`, giao diện đại học tông xanh dương – trắng, tiếng Việt, phân quyền hiển thị theo vai trò, thay thế `prompt()` bằng modal biểu mẫu, kết nối 100% API thực tế.

### Giai đoạn 4: Kiểm thử tích hợp (MySQL, API, Nghiệp vụ) — **Chưa bắt đầu**
- Kiểm thử kết nối MySQL, xác thực RBAC, đặt trùng lịch, số lượng thiết bị khả dụng, giao/trả, vi phạm, bảo trì, thống kê và chạy thử local.

### Giai đoạn 5: GitHub & Cấu hình Cloud — **Chưa bắt đầu**
- Chia commit sạch trên nhánh tích hợp (đúng tác giả/đóng góp thực tế), cấu hình deploy Cloud (FastAPI + MySQL) và hoàn thiện `README.md`.
