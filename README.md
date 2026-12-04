# SystemIntegration – Tích hợp dữ liệu giữa Academic và LMS

## 1. Giới thiệu

**SystemIntegration** là hệ thống tích hợp dữ liệu giữa hai hệ thống độc lập Academic và LMS nhằm khắc phục vấn đề Data Silos (ốc đảo dữ liệu).

Trong hệ thống, Academic quản lý thông tin sinh viên và là nguồn dữ liệu chính thức. LMS lưu trữ thông tin sinh viên phục vụ hoạt động học tập. Do hai hệ thống sử dụng cơ sở dữ liệu riêng biệt, thông tin sinh viên có thể không đồng nhất khi được cập nhật ở Academic.

SystemIntegration đóng vai trò trung gian, tự động lấy dữ liệu từ Academic, chuyển đổi và đồng bộ sang LMS thông qua REST API. Hệ thống cũng ghi nhận kết quả mỗi lần đồng bộ để hỗ trợ theo dõi và kiểm tra lỗi.

### Mục tiêu

- Kết nối hai hệ thống có cơ sở dữ liệu độc lập.
- Đồng bộ thông tin sinh viên từ Academic sang LMS.
- Hạn chế dữ liệu trùng lặp và không nhất quán.
- Phát hiện, xử lý và ghi nhận các bản ghi đồng bộ thất bại.
- Theo dõi lịch sử và kết quả đồng bộ thông qua log.

## 2. Kiến trúc hệ thống

Hệ thống gồm ba thành phần chính:

| Thành phần | Cổng | Vai trò |
|---|---:|---|
| Academic | 5001 | Quản lý và cung cấp dữ liệu sinh viên gốc |
| LMS | 5002 | Tiếp nhận, lưu trữ và hiển thị dữ liệu sinh viên |
| Integration | 5003 | Trung gian lấy dữ liệu, chuyển đổi, đồng bộ và ghi log |

### Luồng hoạt động

1. Người dùng thực hiện đồng bộ trên Integration Dashboard.
2. Integration gửi yêu cầu GET đến API của Academic để lấy danh sách sinh viên.
3. Integration chuyển đổi dữ liệu theo cấu trúc API của LMS.
4. Integration gửi dữ liệu đến LMS bằng phương thức POST.
5. LMS kiểm tra từng bản ghi và thực hiện thêm mới, cập nhật hoặc giữ nguyên dữ liệu.
6. Integration tiếp nhận kết quả và ghi nhận trạng thái đồng bộ vào file log.

### Quy tắc quản lý dữ liệu

- Academic là nguồn dữ liệu chính thức (Source of Truth).
- LMS là hệ thống nhận dữ liệu đồng bộ.
- Đồng bộ dữ liệu theo chiều Academic → LMS.
- Dữ liệu cũ không được phép ghi đè dữ liệu mới hơn dựa trên thời gian cập nhật từ Academic.

## 3. Công nghệ sử dụng

| Công nghệ | Mục đích |
|---|---|
| Python | Ngôn ngữ lập trình chính |
| Flask | Xây dựng các ứng dụng web và REST API |
| MySQL | Lưu trữ dữ liệu sinh viên |
| SQLAlchemy | ORM, thao tác với cơ sở dữ liệu |
| Requests | Gửi HTTP request giữa các hệ thống |
| python-dotenv | Đọc cấu hình từ file `.env` |
| HTML/CSS | Xây dựng giao diện web |
| Postman | Kiểm thử API |

## 4. Cấu trúc thư mục

```text
SystemIntegration/
│
├── academic/
│   ├── app.py
│   └── templates/
│       └── index.html
│
├── lms/
│   ├── app.py
│   └── templates/
│       └── index.html
│
├── integration/
│   ├── app.py
│   ├── sync_service.py
│   └── templates/
│       └── dashboard.html
│
├── database/
│   ├── init_academic.sql
│   └── init_lms.sql
│
├── logs/
│   └── sync.log
│
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

**Chức năng các thư mục chính:**

- `academic/`: Ứng dụng quản lý sinh viên và API cung cấp dữ liệu.
- `lms/`: Ứng dụng tiếp nhận, lưu trữ và hiển thị dữ liệu đồng bộ.
- `integration/`: Dashboard và logic xử lý đồng bộ giữa hai hệ thống.
- `database/`: Các file SQL khởi tạo cơ sở dữ liệu và bảng.
- `logs/`: Lưu nhật ký hoạt động đồng bộ.
- `.env`: Lưu cấu hình môi trường và thông tin kết nối.
- `requirements.txt`: Danh sách thư viện Python cần cài đặt.

## 5. Yêu cầu môi trường

Trước khi cài đặt, cần chuẩn bị:

- Windows 10/11.
- Python 3.10 trở lên.
- MySQL Server 8.0 trở lên.
- MySQL Workbench hoặc công cụ quản lý MySQL tương đương.
- Git (nếu tải dự án từ GitHub).

Kiểm tra Python:

```bash
python --version
```

Kiểm tra pip:

```bash
pip --version
```

## 6. Cài đặt hệ thống

### Bước 1: Tải mã nguồn

Clone repository:

```bash
git clone <REPOSITORY_URL>
```

Di chuyển vào thư mục dự án:

```bash
cd SystemIntegration
```

Nếu đã có mã nguồn trên máy, chỉ cần mở terminal tại thư mục gốc dự án.

### Bước 2: Khởi động MySQL

Đảm bảo dịch vụ MySQL Server đang hoạt động.

Trên Windows, có thể kiểm tra trong `Services` và khởi động dịch vụ MySQL nếu chưa chạy.

### Bước 3: Khởi tạo cơ sở dữ liệu

Mở MySQL Workbench và thực thi lần lượt:

```text
database/init_academic.sql
database/init_lms.sql
```

Hai file SQL tạo ra:

- `academic_db`: Cơ sở dữ liệu của Academic, có dữ liệu sinh viên mẫu.
- `lms_db`: Cơ sở dữ liệu của LMS, ban đầu chỉ tạo cấu trúc bảng sinh viên, không chèn dữ liệu mẫu.

**Lưu ý:** Không chèn dữ liệu mẫu vào LMS nếu muốn kiểm thử quá trình đồng bộ lần đầu từ Academic.

### Bước 4: Cấu hình biến môi trường

Tạo file `.env` tại thư mục gốc dự án dựa trên `.env.example`.

Ví dụ:

```dotenv
# INTEGRATION
ACADEMIC_API_URL=http://localhost:5001
LMS_API_URL=http://localhost:5002
INTEGRATION_PORT=5003
REQUEST_TIMEOUT=10

# ACADEMIC DATABASE
ACADEMIC_DB_HOST=localhost
ACADEMIC_DB_PORT=3306
ACADEMIC_DB_USER=root
ACADEMIC_DB_PASSWORD=your_mysql_password
ACADEMIC_DB_NAME=academic_db
ACADEMIC_PORT=5001

# LMS DATABASE
LMS_DB_HOST=localhost
LMS_DB_PORT=3306
LMS_DB_USER=root
LMS_DB_PASSWORD=your_mysql_password
LMS_DB_NAME=lms_db
LMS_PORT=5002
LMS_HOST=0.0.0.0
LMS_DEBUG=true
```

Thay `your_mysql_password` bằng mật khẩu MySQL thực tế.

Nếu sử dụng cổng hoặc tài khoản MySQL khác, cần điều chỉnh các biến tương ứng.

**Bảo mật:** Không đưa file `.env` chứa mật khẩu thật lên GitHub. Chỉ đưa `.env.example` với các giá trị mẫu lên repository.

### Bước 5: Tạo môi trường ảo Python

Tại thư mục gốc dự án, chạy:

```bash
python -m venv venv
```

Kích hoạt môi trường ảo trên Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Nếu sử dụng Command Prompt:

```cmd
venv\Scripts\activate.bat
```

### Bước 6: Cài đặt thư viện

```bash
pip install -r requirements.txt
```

Sau khi cài đặt hoàn tất, hệ thống đã sẵn sàng để khởi chạy.

## 7. Hướng dẫn chạy hệ thống

Cần chạy cả ba ứng dụng trong **ba cửa sổ terminal riêng biệt**. Thực hiện đúng thứ tự: Academic → LMS → Integration.

Mỗi terminal cần chuyển đến thư mục gốc dự án và kích hoạt môi trường ảo.

### Terminal 1 – Academic

```powershell
python academic/app.py
```

Địa chỉ:

- Giao diện: http://localhost:5001/
- API danh sách sinh viên: http://localhost:5001/api/students

### Terminal 2 – LMS

```powershell
python lms/app.py
```

Địa chỉ:

- Giao diện: http://localhost:5002/
- API danh sách sinh viên: http://localhost:5002/api/students

### Terminal 3 – Integration

```powershell
python integration/app.py
```

Địa chỉ:

- Dashboard: http://localhost:5003/

Sau khi cả ba ứng dụng khởi động thành công, mở Integration Dashboard để thực hiện đồng bộ dữ liệu.

**Lưu ý:** Không đóng các cửa sổ terminal trong quá trình sử dụng hệ thống. Để dừng một ứng dụng, nhấn `Ctrl + C` trong terminal tương ứng.

## 8. Các chức năng chính

### 8.1. Academic

- Xem danh sách sinh viên.
- Thêm sinh viên mới.
- Chỉnh sửa thông tin sinh viên.
- Cung cấp dữ liệu sinh viên thông qua REST API.
- Đóng vai trò là nguồn dữ liệu chính thức.

### 8.2. LMS

- Xem danh sách sinh viên đã được đồng bộ.
- Xem thông tin chi tiết sinh viên.
- Tiếp nhận dữ liệu từ Integration.
- Kiểm tra dữ liệu đầu vào.
- Thêm mới sinh viên chưa tồn tại.
- Cập nhật sinh viên khi dữ liệu nguồn mới hơn.
- Giữ nguyên dữ liệu khi không có thay đổi hoặc dữ liệu nguồn cũ hơn.
- Xử lý riêng từng bản ghi để một bản ghi lỗi không làm dừng toàn bộ quá trình.

### 8.3. Integration

- Hiển thị Dashboard quản lý đồng bộ.
- Lấy dữ liệu từ Academic.
- Chuyển đổi cấu trúc dữ liệu giữa hai hệ thống.
- Gửi dữ liệu đến LMS.
- Thống kê số lượng bản ghi thêm mới, cập nhật, không thay đổi và thất bại.
- Ghi nhận kết quả đồng bộ vào file log.
- Phát hiện lỗi khi không kết nối được với Academic hoặc LMS.

### 8.4. Trạng thái đồng bộ

| Trạng thái | Ý nghĩa |
|---|---|
| `STARTED` | Bắt đầu một phiên đồng bộ |
| `SUCCESS` | Toàn bộ bản ghi được xử lý thành công |
| `PARTIAL_SUCCESS` | Có bản ghi thành công và có bản ghi thất bại |
| `FAILED` | Phiên đồng bộ thất bại, không hoàn thành được quá trình xử lý |

Trạng thái xử lý từng bản ghi:

| Trạng thái | Ý nghĩa |
|---|---|
| `INSERTED` | Thêm mới sinh viên |
| `UPDATED` | Cập nhật thông tin sinh viên |
| `UNCHANGED` | Không cần thay đổi dữ liệu |
| `FAILED` | Xử lý bản ghi thất bại |

## 9. Quy ước API

### 9.1. Academic – Lấy danh sách sinh viên

```http
GET http://localhost:5001/api/students
```

Dữ liệu trả về:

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

### 9.2. LMS – Nhận dữ liệu đồng bộ

```http
POST http://localhost:5002/api/sync/students
```

Request body:

```json
{
  "students": [
    {
      "student_code": "SV001",
      "student_name": "Nguyen Van An",
      "account_email": "an@gmail.com",
      "source_updated_at": "2026-11-30T10:00:00"
    }
  ]
}
```

Ví dụ response:

```json
{
  "success": true,
  "total": 1,
  "inserted": 1,
  "updated": 0,
  "unchanged": 0,
  "failed": 0,
  "results": [
    {
      "student_code": "SV001",
      "status": "inserted"
    }
  ]
}
```

### 9.3. Quy tắc chuyển đổi dữ liệu

| Academic | LMS |
|---|---|
| `student_id` | `student_code` |
| `full_name` | `student_name` |
| `email` | `account_email` |
| `updated_at` | `source_updated_at` |

## 10. Kiểm thử hệ thống

Các tình huống đã được thực hiện để đánh giá hoạt động của hệ thống:

| STT | Tình huống kiểm thử | Kết quả |
|---:|---|---|
| 1 | Đồng bộ lần đầu từ Academic sang LMS | Thành công |
| 2 | Cập nhật thông tin sinh viên | Thành công |
| 3 | Đồng bộ khi dữ liệu không thay đổi | Thành công |
| 4 | Thêm sinh viên mới tại Academic | Thành công |
| 5 | LMS ngừng hoạt động khi đồng bộ | Phát hiện lỗi |
| 6 | Đồng bộ lặp lại nhiều lần | Không tạo dữ liệu trùng |
| 7 | Dữ liệu nguồn cũ hơn dữ liệu đã lưu | Không ghi đè dữ liệu mới |
| 8 | Academic ngừng hoạt động | Phát hiện lỗi |
| 9 | Một bản ghi hợp lệ và một bản ghi không hợp lệ | Ghi nhận `PARTIAL_SUCCESS` |

Các kết quả kiểm thử cho thấy hệ thống đáp ứng các chức năng tích hợp và xử lý lỗi trong phạm vi đề tài.

## 11. Nhật ký đồng bộ

Nhật ký được lưu tại:

```text
logs/sync.log
```

Log ghi nhận các thông tin:

- Thời gian thực hiện.
- Mã phiên đồng bộ (`SYNC_ID`).
- Mức độ log.
- Thành phần thực hiện.
- Sự kiện xảy ra.
- Nội dung kết quả hoặc lỗi.

File log hỗ trợ theo dõi lịch sử hoạt động và xác định nguyên nhân khi quá trình đồng bộ gặp sự cố.

## 12. Một số lỗi thường gặp

| Lỗi | Nguyên nhân và cách xử lý |
|---|---|
| MySQL connection error | Kiểm tra MySQL Server, tài khoản và mật khẩu trong `.env` |
| `ModuleNotFoundError` | Kích hoạt môi trường ảo và chạy `pip install -r requirements.txt` |
| Port already in use | Kiểm tra ứng dụng khác đang sử dụng cổng 5001, 5002 hoặc 5003 |
| Academic API không phản hồi | Kiểm tra Academic đã chạy và `ACADEMIC_API_URL` đúng chưa |
| LMS API không phản hồi | Kiểm tra LMS đã chạy và `LMS_API_URL` đúng chưa |
| Không ghi được log | Kiểm tra thư mục `logs/` tồn tại và có quyền ghi |
| Không đồng bộ được dữ liệu | Kiểm tra cấu trúc JSON, timestamp và dữ liệu đầu vào |

## 13. Kết luận

SystemIntegration xây dựng giải pháp tích hợp dữ liệu giữa hai hệ thống độc lập Academic và LMS thông qua REST API.

Hệ thống thực hiện được việc lấy dữ liệu, chuyển đổi cấu trúc, đồng bộ thêm mới và cập nhật thông tin sinh viên, đồng thời kiểm soát dữ liệu cũ, xử lý lỗi từng bản ghi và ghi nhận kết quả đồng bộ.

Qua các tình huống kiểm thử, hệ thống thể hiện khả năng giải quyết vấn đề dữ liệu không đồng nhất giữa các hệ thống, đáp ứng mục tiêu chính của đề tài tích hợp dữ liệu nhằm khắc phục Data Silos.