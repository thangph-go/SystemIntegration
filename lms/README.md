Các chức năng của LMS:
- Hiển thị danh sách sinh viên trên giao diện web.
- Tìm kiếm theo mã sinh viên, họ tên hoặc email.
- API GET danh sách và chi tiết sinh viên.
- API POST nhận một danh sách sinh viên để đồng bộ.
- Kiểm tra dữ liệu đầu vào và định dạng email.
- Thêm sinh viên mới, cập nhật bản ghi mới hơn hoặc giữ nguyên dữ liệu không đổi/cũ hơn.
- Trả kết quả theo từng bản ghi cùng số lượng thêm mới, cập nhật, không đổi và thất bại.
2. Công nghệ sử dụng
- Ngôn ngữ: Python 3
- Backend: Flask, Flask-SQLAlchemy, PyMySQL
- Cơ sở dữ liệu: MySQL (lms_db)
- Giao diện: HTML/CSS
- API: REST, JSON
- Kiểm thử: Postman
3. Cấu trúc thư mục
lms/
├── app.py                 # Ứng dụng Flask và các API
├── init_lms.sql           # Khởi tạo database, bảng và 12 sinh viên mẫu
├── requirements.txt       # Danh sách thư viện Python
├── README.md              # Hướng dẫn này
└── templates/
    └── students.html      # Giao diện danh sách, tìm kiếm sinh viên
4. Cài đặt và chạy LMS
Bước 1. Chuẩn bị
Máy cần có Python 3, MySQL Server và một công cụ chạy SQL như MySQL Workbench.
Bước 2. Khởi tạo cơ sở dữ liệu
Mở init_lms.sql trong MySQL Workbench và chạy toàn bộ script. Khi chạy trên cơ sở dữ liệu trống, script tạo database lms_db, bảng students và 12 sinh viên mẫu.

Kiểm tra:
SELECT COUNT(*) AS total_students FROM lms_db.students;
SELECT * FROM lms_db.students ORDER BY student_id;
Lưu ý: Script không xóa hay ghi đè các bản ghi đã có. Dữ liệu mẫu cần được thống nhất trước khi demo chung.
Bước 3. Cài thư viện
Mở Terminal tại thư mục lms:
python -m pip install -r requirements.txt
Nội dung requirements.txt cần có: Flask, Flask-SQLAlchemy, PyMySQL.
Bước 4. Cấu hình kết nối MySQL
Mở app.py, kiểm tra các thông số kết nối:
- Host: localhost
- Cổng MySQL: 3306 (hoặc cổng thực tế)
- Database: lms_db
- Tên người dùng và mật khẩu MySQL trên máy chạy LMS

Bước 5. Chạy ứng dụng
Trước khi chạy ứng dụng LMS, mở file app.py và thay "MATKHAU_MYSQL" bằng mật khẩu MySQL trên máy 
python app.py
Theo cấu hình dự án, LMS chạy tại:
http://127.0.0.1:5002/
Mở địa chỉ trên bằng trình duyệt để xem giao diện LMS. Đây là server thử nghiệm của Flask, không dùng để triển khai production.
5. API của LMS
Base URL: http://127.0.0.1:5002
Phương thức	Đường dẫn	Chức năng
GET	/	Hiển thị danh sách, tìm kiếm qua tham số ?q=SV001
GET	/api/students	Lấy toàn bộ danh sách sinh viên
GET	/api/students/SV001	Lấy chi tiết sinh viên SV001; trả 404 nếu không tồn tại
POST	/api/sync/students	Nhận và xử lý một lô dữ liệu sinh viên


Ví dụ gọi API POST
URL: http://127.0.0.1:5002/api/sync/students
Header: Content-Type: application/json

Body mẫu:
{
  "students": [
    {
      "student_code": "SV001",
      "student_name": "Nguyen Van An",
      "account_email": "an_new@gmail.com",
      "source_updated_at": "2026-12-04T10:05:00"
    }
  ]
}
Các trường JSON được lưu tương ứng vào bảng students:
Trường JSON	Cột MySQL
student_code	student_id
student_name	full_name
account_email	email
source_updated_at	source_updated_at


LMS xử lý từng bản ghi theo một trong bốn trạng thái:
- inserted: sinh viên chưa tồn tại, thêm mới.
- updated: dữ liệu mới hơn và nội dung thay đổi, cập nhật.
- unchanged: nội dung không đổi hoặc phiên bản dữ liệu gửi đến không mới hơn, giữ nguyên.
- failed: thiếu/sai dữ liệu hoặc có lỗi khi xử lý bản ghi.
Ví dụ phản hồi khi cập nhật một sinh viên:
{
  "success": true,
  "total": 1,
  "inserted": 0,
  "updated": 1,
  "unchanged": 0,
  "failed": 0,
  "results": [
    {"student_code": "SV001", "status": "updated"}
  ]
}
Kết quả thực tế tùy thuộc dữ liệu đã có trong lms_db. JSON sai cấu trúc có thể nhận HTTP 400; bản ghi sai trong một lô đúng cấu trúc được thống kê vào failed trong kết quả trả về