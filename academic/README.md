# Thành viên 1 — Academic System (`academic/`)

## 1. Phạm vi bàn giao của Thành viên 1
- `academic/app.py`: Ứng dụng Flask kết nối MySQL (`academic_db`), mô hình `Student`, giao diện web và REST API.
- `academic/templates/index.html`: Giao diện danh sách, tìm kiếm, thêm mới và sửa thông tin / đổi email sinh viên.
- `academic/postman_collection.json`: Bộ request Postman kiểm thử đầy đủ các API và tình huống lỗi.
- `database/academic_init.sql`: Script SQL tạo database `academic_db`, bảng `students` và 12 sinh viên mẫu (`SV001`–`SV012`).

> **Lưu ý khi ghép code với TV2 & TV3:** Toàn bộ phần việc của TV1 nằm trong `academic/` và `database/academic_init.sql`, không sửa file trong `lms/`, `integration/`, `logs/`. Khi TV2 hoàn thành `lms_db`, nhóm có thể gộp nội dung `database/academic_init.sql` và script của TV2 vào `database/init.sql` nếu cần một file SQL duy nhất.

---

## 2. Hướng dẫn cài đặt và chạy Academic System

### Bước 1: Khởi tạo database MySQL
Chạy script [database/academic_init.sql](../database/academic_init.sql) trong MySQL Server (MySQL Workbench hoặc CLI):

```bash
mysql -u root -p < database/academic_init.sql
```

### Bước 2: Cài đặt thư viện Python
```bash
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Bước 3: Cấu hình biến môi trường (`.env` ở thư mục gốc)
Sao chép `.env.example` thành `.env` (file `.env` đã được `.gitignore` bỏ qua) và bổ sung thông tin MySQL nếu khác mặc định:

```env
ACADEMIC_API_URL=http://localhost:5001
LMS_API_URL=http://localhost:5002
INTEGRATION_PORT=5003
REQUEST_TIMEOUT=10

ACADEMIC_PORT=5001
ACADEMIC_DB_HOST=localhost
ACADEMIC_DB_PORT=3306
ACADEMIC_DB_USER=root
ACADEMIC_DB_PASSWORD=
ACADEMIC_DB_NAME=academic_db
```

### Bước 4: Chạy ứng dụng Academic
```bash
python academic/app.py
```
Truy cập giao diện tại: `http://localhost:5001`

---

## 3. Đặc tả API Academic

| Method | Endpoint | Chức năng | Mã HTTP |
| --- | --- | --- | --- |
| `GET` | `/` | Hiển thị giao diện web Academic | `200` |
| `GET` | `/api/students` | Lấy toàn bộ danh sách sinh viên (hỗ trợ `?q=tu_khoa`) | `200`, `500` |
| `GET` | `/api/students/<student_id>` | Lấy thông tin chi tiết 1 sinh viên | `200`, `404`, `500` |
| `POST` | `/api/students` | Thêm sinh viên mới | `201`, `400`, `500` |
| `PUT` | `/api/students/<student_id>` | Cập nhật thông tin / email và làm mới `updated_at` | `200`, `400`, `404`, `500` |
| `DELETE` | `/api/students/<student_id>` | Xóa sinh viên khỏi cơ sở dữ liệu nguồn | `200`, `404`, `500` |

### Ví dụ payload `GET /api/students`
```json
{
  "success": true,
  "data": [
    {
      "student_id": "SV001",
      "full_name": "Nguyen Van An",
      "email": "an@gmail.com",
      "updated_at": "2026-11-30T10:00:00"
    }
  ]
}
```

### Kiểm thử bằng Postman
1. Mở Postman -> **Import** -> chọn file `academic/postman_collection.json`.
2. Chạy lần lượt 7 request trong collection để kiểm tra: lấy danh sách, tìm kiếm `?q=SV001`, lấy chi tiết `SV001`, cập nhật email `SV001` sang `an_new@gmail.com` (kiểm tra `updated_at` thay đổi), thêm mới `SV013`, và các case lỗi `400` / `404`.

---

## 4. Nội dung phục vụ báo cáo của Thành viên 1

### 4.1. Giới thiệu bài toán
Trong môi trường đại học, hệ thống quản lý đào tạo (**Academic System**) và hệ thống học trực tuyến (**LMS System**) thường vận hành độc lập với cơ sở dữ liệu riêng (`academic_db` và `lms_db`). Khi sinh viên thay đổi email liên hệ chính thức tại Academic (ví dụ `SV001` đổi từ `an@gmail.com` sang `an_new@gmail.com`), LMS vẫn lưu địa chỉ cũ nếu không có cơ chế tích hợp, dẫn đến sai lệch thông tin thông báo học tập.

### 4.2. Data Silos (Ốc đảo dữ liệu)
- **Khái niệm:** Data Silos là tình trạng dữ liệu bị cô lập trong từng hệ thống/phòng ban riêng biệt, không chia sẻ hoặc không đồng bộ tự động với các hệ thống liên quan.
- **Hệ quả trong bài toán:** Cùng một thực thể sinh viên (`SV001`) tồn tại hai bản sao dữ liệu khác nhau giữa `academic_db` và `lms_db`. Nếu xử lý thủ công (nhập lại bằng tay), dễ phát sinh nhầm lẫn, chậm trễ và tốn công sức vận hành.
- **Phân biệt Connection và Integration:** Việc mở kết nối mạng hoặc đọc trực tiếp database của nhau chỉ là *Connection* (kết nối vật lý/kỹ thuật), gây phụ thuộc chặt (tight coupling). *Integration* (tích hợp) xây dựng giao tiếp chuẩn hóa qua REST API + Middleware (Integration Service) để ánh xạ dữ liệu, kiểm tra hợp lệ, xử lý lỗi và ghi log có kiểm soát.

### 4.3. Data Ownership (Quyền sở hữu dữ liệu & Nguồn dữ liệu có thẩm quyền)
- **Hệ thống giữ dữ liệu gốc (Source of Truth):** **Academic System** là hệ thống chịu trách nhiệm quản lý hồ sơ hành chính chính thức của sinh viên do nhà trường cấp/xác nhận, vì vậy Academic giữ quyền sở hữu dữ liệu gốc (`student_id`, `full_name`, `email`).
- **Nguyên tắc áp dụng:**
  1. Chỉ Academic được phép thêm/sửa thông tin gốc và cập nhật mốc thời gian `updated_at`.
  2. LMS đóng vai trò hệ thống đích tiêu thụ dữ liệu (consumer), không tự ý ghi đè email gốc ngược lại Academic.
  3. Integration Service lấy dữ liệu từ Academic qua `GET /api/students`, ánh xạ sang cấu trúc LMS và đẩy sang LMS kèm `source_updated_at` để LMS chỉ cập nhật khi dữ liệu nguồn mới hơn.

### 4.4. Thiết kế & cài đặt thành phần Academic System
- **Database `academic_db` — bảng `students`:** Gồm `id` (PK), `student_id` (`VARCHAR(20)`, `UNIQUE`), `full_name` (`VARCHAR(100)`), `email` (`VARCHAR(100)`), `updated_at` (`DATETIME`).
- **Ứng dụng Flask (`academic/app.py`):** Sử dụng `Flask-SQLAlchemy` + `PyMySQL`, cung cấp giao diện quản lý và các REST API chuẩn JSON với định dạng thời gian ISO 8601 (`YYYY-MM-DDTHH:MM:SS`).
- **Quy tắc toàn vẹn:** Kiểm tra định dạng email, độ dài và tính duy nhất của `student_id`, chỉ cập nhật `updated_at` khi dữ liệu thực sự thay đổi để tránh đồng bộ dư thừa sang LMS.
