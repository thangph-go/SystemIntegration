
import os
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_
from sqlalchemy.orm import synonym


# =========================================================
# 1. ĐỌC CẤU HÌNH TỪ FILE .ENV
# =========================================================

LMS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = LMS_DIR.parent

# Đọc file .env ở thư mục gốc dự án
load_dotenv(PROJECT_ROOT / ".env")


def build_database_uri():
    """
    Tạo chuỗi kết nối MySQL từ các biến môi trường.
    Có thể sử dụng LMS_DATABASE_URI nếu được cấu hình.
    """

    custom_uri = os.getenv("LMS_DATABASE_URI")

    if custom_uri:
        return custom_uri

    host = os.getenv("LMS_DB_HOST", "localhost")
    port = os.getenv("LMS_DB_PORT", "3306")
    user = quote_plus(os.getenv("LMS_DB_USER", "root"))
    password = os.getenv("LMS_DB_PASSWORD", "")
    db_name = os.getenv("LMS_DB_NAME", "lms_db")

    auth = user

    if password:
        auth += f":{quote_plus(password)}"

    return (
        f"mysql+pymysql://{auth}@{host}:{port}/"
        f"{db_name}?charset=utf8mb4"
    )


LMS_PORT = int(os.getenv("LMS_PORT", "5002"))
LMS_HOST = os.getenv("LMS_HOST", "0.0.0.0")

LMS_DEBUG = os.getenv(
    "LMS_DEBUG", "true"
).lower() in ("true", "1", "yes", "on")


# =========================================================
# 2. KHỞI TẠO FLASK APP VÀ DATABASE
# =========================================================

app = Flask(
    __name__,
    template_folder=str(LMS_DIR / "templates")
)

app.config["SQLALCHEMY_DATABASE_URI"] = build_database_uri()
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JSON_SORT_KEYS"] = False

db = SQLAlchemy(app)


# =========================================================
# 3. MÔ HÌNH DỮ LIỆU STUDENT
# =========================================================

class Student(db.Model):
    __tablename__ = "students"

    # Khóa chính tự tăng
    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    # Mã sinh viên
    student_code = db.Column(
        db.String(20),
        unique=True,
        nullable=False
    )

    # Họ tên sinh viên
    student_name = db.Column(
        db.String(100),
        nullable=False
    )

    # Email tài khoản LMS
    account_email = db.Column(
        db.String(100),
        nullable=False
    )

    # Thời gian cập nhật dữ liệu tại Academic
    source_updated_at = db.Column(
        db.DateTime,
        nullable=True
    )

    # Thời điểm LMS nhận dữ liệu
    synced_at = db.Column(
        db.DateTime,
        nullable=True,
        default=datetime.now,
        onupdate=datetime.now
    )

    # Các tên cũ được giữ làm bí danh để tương thích
    # với template hiện tại nếu template vẫn sử dụng tên cũ.
    student_id = synonym("student_code")
    full_name = synonym("student_name")
    email = synonym("account_email")
    updated_at = synonym("synced_at")


# =========================================================
# 4. HÀM CHUYỂN ĐỔI DỮ LIỆU SINH VIÊN
# =========================================================

def student_to_dict(student):
    """
    Chuyển đối tượng Student thành JSON.
    Sử dụng tên trường theo cấu trúc mới của LMS.
    """

    return {
        "id": student.id,
        "student_code": student.student_code,
        "student_name": student.student_name,
        "account_email": student.account_email,
        "source_updated_at": (
            student.source_updated_at.isoformat()
            if student.source_updated_at else None
        ),
        "synced_at": (
            student.synced_at.isoformat()
            if student.synced_at else None
        )
    }


# =========================================================
# 5. GIAO DIỆN DANH SÁCH SINH VIÊN
# =========================================================

@app.route("/")
def home():

    keyword = request.args.get("q", "").strip()

    query = Student.query

    if keyword:
        search = f"%{keyword}%"

        query = query.filter(
            or_(
                Student.student_code.ilike(search),
                Student.student_name.ilike(search),
                Student.account_email.ilike(search)
            )
        )

    students = query.order_by(
        Student.student_code
    ).all()

    return render_template(
        "students.html",
        students=students,
        keyword=keyword
    )


# =========================================================
# 6. API LẤY DANH SÁCH SINH VIÊN
# =========================================================

@app.route("/api/students", methods=["GET"])
def get_students():

    students = Student.query.order_by(
        Student.student_code
    ).all()

    result = [
        student_to_dict(student)
        for student in students
    ]

    return jsonify(result), 200


# =========================================================
# 7. API NHẬN DỮ LIỆU ĐỒNG BỘ TỪ INTEGRATION
# =========================================================

@app.route("/api/sync/students", methods=["POST"])
def sync_students():

    data = request.get_json(silent=True)

    # Kiểm tra JSON đầu vào
    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "JSON khong hop le"
        }), 400

    students = data.get("students")

    if not isinstance(students, list):
        return jsonify({
            "success": False,
            "message": "Truong students phai la danh sach"
        }), 400

    inserted = 0
    updated = 0
    unchanged = 0
    failed = 0

    results = []

    for item in students:

        student_code = (
            item.get("student_code")
            if isinstance(item, dict)
            else None
        )

        try:

            # -----------------------------------------
            # BƯỚC 1: KIỂM TRA CẤU TRÚC BẢN GHI
            # -----------------------------------------

            if not isinstance(item, dict):
                raise ValueError("Ban ghi khong hop le")

            code = item.get("student_code")
            name = item.get("student_name")
            email = item.get("account_email")
            time_text = item.get("source_updated_at")

            # Kiểm tra các trường bắt buộc
            if not all(
                isinstance(value, str) and value.strip()
                for value in [code, name, email, time_text]
            ):
                raise ValueError("Thieu hoac sai du lieu")

            code = code.strip()
            name = name.strip()
            email = email.strip()
            time_text = time_text.strip()

            student_code = code

            # -----------------------------------------
            # BƯỚC 2: KIỂM TRA ĐỘ DÀI DỮ LIỆU
            # -----------------------------------------

            if (
                len(code) > 20
                or len(name) > 100
                or len(email) > 100
            ):
                raise ValueError("Du lieu qua dai")

            # -----------------------------------------
            # BƯỚC 3: KIỂM TRA EMAIL
            # -----------------------------------------

            if not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+",
                email
            ):
                raise ValueError("Email khong hop le")

            # -----------------------------------------
            # BƯỚC 4: KIỂM TRA THỜI GIAN NGUỒN
            # -----------------------------------------

            try:
                source_time = datetime.strptime(
                    time_text,
                    "%Y-%m-%dT%H:%M:%S"
                )
            except ValueError:
                raise ValueError(
                    "source_updated_at khong hop le"
                )

            # -----------------------------------------
            # BƯỚC 5: TÌM SINH VIÊN TRONG LMS
            # -----------------------------------------

            # Không sử dụng db.session.get() vì khóa chính
            # hiện tại là id (INT), không phải student_code.
            student = Student.query.filter_by(
                student_code=code
            ).first()

            current_time = datetime.now()

            # -----------------------------------------
            # TRƯỜNG HỢP 1:
            # SINH VIÊN CHƯA TỒN TẠI
            # -----------------------------------------

            if student is None:

                student = Student(
                    student_code=code,
                    student_name=name,
                    account_email=email,
                    source_updated_at=source_time,
                    synced_at=current_time
                )

                db.session.add(student)
                db.session.commit()

                inserted += 1

                status = "inserted"
                reason = None

            # -----------------------------------------
            # TRƯỜNG HỢP 2:
            # DỮ LIỆU NGUỒN KHÔNG MỚI HƠN
            # -----------------------------------------

            elif (
                student.source_updated_at is not None
                and source_time <= student.source_updated_at
            ):

                unchanged += 1

                status = "unchanged"
                reason = "source_not_newer"

            # -----------------------------------------
            # TRƯỜNG HỢP 3:
            # THỜI GIAN MỚI HƠN
            # NHƯNG NỘI DUNG KHÔNG THAY ĐỔI
            # -----------------------------------------

            elif (
                student.student_name == name
                and student.account_email == email
            ):

                student.source_updated_at = source_time
                student.synced_at = current_time

                db.session.commit()

                unchanged += 1

                status = "unchanged"
                reason = None

            # -----------------------------------------
            # TRƯỜNG HỢP 4:
            # CẬP NHẬT DỮ LIỆU SINH VIÊN
            # -----------------------------------------

            else:

                student.student_name = name
                student.account_email = email
                student.source_updated_at = source_time
                student.synced_at = current_time

                db.session.commit()

                updated += 1

                status = "updated"
                reason = None

            # -----------------------------------------
            # GHI NHẬN KẾT QUẢ TỪNG SINH VIÊN
            # -----------------------------------------

            result = {
                "student_code": code,
                "status": status
            }

            if reason:
                result["reason"] = reason

            results.append(result)

        # -----------------------------------------
        # XỬ LÝ LỖI DỮ LIỆU ĐẦU VÀO
        # -----------------------------------------

        except ValueError as error:

            db.session.rollback()

            failed += 1

            results.append({
                "student_code": student_code,
                "status": "failed",
                "message": str(error)
            })

        # -----------------------------------------
        # XỬ LÝ LỖI DATABASE HOẶC LỖI KHÁC
        # -----------------------------------------

        except Exception:

            db.session.rollback()

            app.logger.exception(
                "Loi dong bo: %s",
                student_code
            )

            failed += 1

            results.append({
                "student_code": student_code,
                "status": "failed",
                "message": "Loi xu ly du lieu"
            })

    # -----------------------------------------
    # TRẢ KẾT QUẢ ĐỒNG BỘ CHO INTEGRATION
    # -----------------------------------------

    return jsonify({
        "success": failed == 0,
        "total": len(students),
        "inserted": inserted,
        "updated": updated,
        "unchanged": unchanged,
        "failed": failed,
        "results": results
    }), 200


# =========================================================
# 8. API LẤY CHI TIẾT MỘT SINH VIÊN
# =========================================================

@app.route(
    "/api/students/<student_code>",
    methods=["GET"]
)
def get_student(student_code):

    student = Student.query.filter_by(
        student_code=student_code
    ).first()

    if student is None:
        return jsonify({
            "success": False,
            "message": "Khong tim thay sinh vien"
        }), 404

    return jsonify({
        "success": True,
        "data": student_to_dict(student)
    }), 200


# =========================================================
# 9. CHẠY ỨNG DỤNG
# =========================================================

if __name__ == "__main__":

    print("=" * 50)
    print("LMS SYSTEM")
    print(f"Web UI & API: http://localhost:{LMS_PORT}")
    print(f"Database: {os.getenv('LMS_DB_NAME', 'lms_db')}")
    print("=" * 50)

    app.run(
        host=LMS_HOST,
        port=LMS_PORT,
        debug=LMS_DEBUG
    )
