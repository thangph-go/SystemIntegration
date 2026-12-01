import os
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func, or_
from sqlalchemy.exc import SQLAlchemyError


# =========================================================
# 1. CẤU HÌNH ỨNG DỤNG & KẾT NỐI MYSQL
# =========================================================

ACADEMIC_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = ACADEMIC_DIR.parent
load_dotenv(PROJECT_ROOT / ".env")

db = SQLAlchemy()

EMAIL_REGEX = re.compile(
    r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
)
STUDENT_ID_REGEX = re.compile(r"^[A-Za-z0-9_-]{1,20}$")


def build_database_uri():
    """Tạo chuỗi kết nối MySQL (hoặc dùng ACADEMIC_DATABASE_URI nếu được cấu hình)."""
    custom_uri = os.getenv("ACADEMIC_DATABASE_URI")
    if custom_uri:
        return custom_uri

    host = os.getenv("ACADEMIC_DB_HOST", "localhost")
    port = os.getenv("ACADEMIC_DB_PORT", "3306")
    user = quote_plus(os.getenv("ACADEMIC_DB_USER", "root"))
    password = quote_plus(os.getenv("ACADEMIC_DB_PASSWORD", ""))
    db_name = os.getenv("ACADEMIC_DB_NAME", "academic_db")

    auth = f"{user}:{password}" if password else user
    return f"mysql+pymysql://{auth}@{host}:{port}/{db_name}?charset=utf8mb4"


def current_timestamp():
    """Trả về thời gian hiện tại làm tròn đến giây để nhất quán chuẩn ISO 8601."""
    return datetime.now().replace(microsecond=0)


# =========================================================
# 2. MÔ HÌNH DỮ LIỆU (ACADEMIC_DB.STUDENTS)
# =========================================================

class Student(db.Model):
    """Bảng students trong cơ sở dữ liệu nguồn academic_db."""

    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    student_id = db.Column(db.String(20), unique=True, nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=current_timestamp
    )

    def to_dict(self):
        """Chuyển đổi bản ghi sang JSON theo quy ước giao tiếp API."""
        updated_str = (
            self.updated_at.strftime("%Y-%m-%dT%H:%M:%S")
            if self.updated_at
            else None
        )
        return {
            "student_id": self.student_id,
            "full_name": self.full_name,
            "email": self.email,
            "updated_at": updated_str
        }


# =========================================================
# 3. CÁC HÀM KIỂM TRA DỮ LIỆU ĐẦU VÀO
# =========================================================

def error_response(message, status_code):
    """Tạo JSON response lỗi chuẩn hóa."""
    return jsonify({
        "success": False,
        "message": message
    }), status_code


def parse_json_body():
    """Đọc và kiểm tra request body phải là JSON object."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return None, error_response(
            "Request body must be a valid JSON object.",
            400
        )
    return payload, None


def validate_student_id(value):
    """Kiểm tra định dạng mã sinh viên."""
    if not isinstance(value, str) or not value.strip():
        return None, "Field 'student_id' is required."

    cleaned = value.strip()
    if len(cleaned) > 20 or not STUDENT_ID_REGEX.match(cleaned):
        return None, (
            "Field 'student_id' must be 1-20 characters "
            "(letters, digits, '_' or '-')."
        )
    return cleaned, None


def validate_full_name(value):
    """Kiểm tra họ tên sinh viên."""
    if not isinstance(value, str) or not value.strip():
        return None, "Field 'full_name' is required."

    cleaned = " ".join(value.strip().split())
    if len(cleaned) > 100:
        return None, "Field 'full_name' must not exceed 100 characters."
    return cleaned, None


def validate_email(value):
    """Kiểm tra định dạng địa chỉ email."""
    if not isinstance(value, str) or not value.strip():
        return None, "Field 'email' is required."

    cleaned = value.strip()
    if len(cleaned) > 100:
        return None, "Field 'email' must not exceed 100 characters."

    if not EMAIL_REGEX.match(cleaned):
        return None, "Field 'email' has an invalid email format."
    return cleaned, None


def find_student_by_code(student_id):
    """Tìm sinh viên theo student_id (không phân biệt hoa thường khi tra cứu)."""
    cleaned = student_id.strip()
    return Student.query.filter(
        func.lower(Student.student_id) == cleaned.lower()
    ).first()


# =========================================================
# 4. KHỞI TẠO FLASK APP & ROUTES
# =========================================================

def create_app(database_uri=None):
    """Khởi tạo Flask app cho Academic System."""
    flask_app = Flask(
        __name__,
        template_folder=str(ACADEMIC_DIR / "templates")
    )
    flask_app.config["SQLALCHEMY_DATABASE_URI"] = (
        database_uri or build_database_uri()
    )
    flask_app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    flask_app.config["JSON_SORT_KEYS"] = False

    db.init_app(flask_app)

    @flask_app.route("/", methods=["GET"])
    def index():
        """Hiển thị giao diện quản lý sinh viên Academic."""
        return render_template(
            "index.html",
            db_name=os.getenv("ACADEMIC_DB_NAME", "academic_db"),
            port=os.getenv("ACADEMIC_PORT", "5001")
        )

    @flask_app.route("/api/students", methods=["GET"])
    def get_students():
        """Lấy danh sách sinh viên (hỗ trợ tìm kiếm qua ?q=)."""
        keyword = (
            request.args.get("q")
            or request.args.get("search")
            or ""
        ).strip()

        try:
            query = Student.query
            if keyword:
                pattern = f"%{keyword}%"
                query = query.filter(
                    or_(
                        Student.student_id.ilike(pattern),
                        Student.full_name.ilike(pattern),
                        Student.email.ilike(pattern)
                    )
                )

            students = query.order_by(Student.id.asc()).all()
            return jsonify({
                "success": True,
                "data": [student.to_dict() for student in students]
            }), 200
        except SQLAlchemyError:
            db.session.rollback()
            return error_response("Database error while fetching students.", 500)

    @flask_app.route("/api/students/<string:student_id>", methods=["GET"])
    def get_student(student_id):
        """Lấy thông tin chi tiết một sinh viên theo student_id."""
        try:
            student = find_student_by_code(student_id)
            if not student:
                return error_response(
                    f"Student '{student_id}' not found.",
                    404
                )

            return jsonify({
                "success": True,
                "data": student.to_dict()
            }), 200
        except SQLAlchemyError:
            db.session.rollback()
            return error_response("Database error while fetching student.", 500)

    @flask_app.route("/api/students", methods=["POST"])
    def create_student():
        """Thêm mới sinh viên vào hệ thống nguồn Academic."""
        payload, err = parse_json_body()
        if err:
            return err

        student_id, id_err = validate_student_id(payload.get("student_id"))
        if id_err:
            return error_response(id_err, 400)

        full_name, name_err = validate_full_name(payload.get("full_name"))
        if name_err:
            return error_response(name_err, 400)

        email, email_err = validate_email(payload.get("email"))
        if email_err:
            return error_response(email_err, 400)

        try:
            existing = find_student_by_code(student_id)
            if existing:
                return error_response(
                    f"Student '{student_id}' already exists.",
                    400
                )

            student = Student(
                student_id=student_id,
                full_name=full_name,
                email=email,
                updated_at=current_timestamp()
            )
            db.session.add(student)
            db.session.commit()

            return jsonify({
                "success": True,
                "message": "Student created successfully.",
                "data": student.to_dict()
            }), 201
        except SQLAlchemyError:
            db.session.rollback()
            return error_response("Database error while creating student.", 500)

    @flask_app.route("/api/students/<string:student_id>", methods=["PUT"])
    def update_student(student_id):
        """Cập nhật thông tin sinh viên và làm mới updated_at khi dữ liệu đổi."""
        payload, err = parse_json_body()
        if err:
            return err

        has_full_name = "full_name" in payload
        has_email = "email" in payload

        if not has_full_name and not has_email:
            return error_response(
                "At least one of 'full_name' or 'email' must be provided.",
                400
            )

        new_full_name = None
        if has_full_name:
            new_full_name, name_err = validate_full_name(payload.get("full_name"))
            if name_err:
                return error_response(name_err, 400)

        new_email = None
        if has_email:
            new_email, email_err = validate_email(payload.get("email"))
            if email_err:
                return error_response(email_err, 400)

        try:
            student = find_student_by_code(student_id)
            if not student:
                return error_response(
                    f"Student '{student_id}' not found.",
                    404
                )

            changed = False
            if has_full_name and new_full_name != student.full_name:
                student.full_name = new_full_name
                changed = True

            if has_email and new_email != student.email:
                student.email = new_email
                changed = True

            if changed:
                student.updated_at = current_timestamp()
                db.session.commit()
                return jsonify({
                    "success": True,
                    "message": "Student updated successfully.",
                    "updated": True,
                    "data": student.to_dict()
                }), 200

            return jsonify({
                "success": True,
                "message": "No changes detected.",
                "updated": False,
                "data": student.to_dict()
            }), 200
        except SQLAlchemyError:
            db.session.rollback()
            return error_response("Database error while updating student.", 500)

    @flask_app.route("/api/students/<string:student_id>", methods=["DELETE"])
    def delete_student(student_id):
        """Xóa một sinh viên khỏi hệ thống nguồn Academic."""
        try:
            student = find_student_by_code(student_id)
            if not student:
                return error_response(
                    f"Student '{student_id}' not found.",
                    404
                )

            deleted_data = student.to_dict()
            db.session.delete(student)
            db.session.commit()

            return jsonify({
                "success": True,
                "message": "Student deleted successfully.",
                "data": deleted_data
            }), 200
        except SQLAlchemyError:
            db.session.rollback()
            return error_response("Database error while deleting student.", 500)

    @flask_app.errorhandler(404)
    def handle_not_found(error):
        if request.path.startswith("/api/"):
            return error_response("API endpoint not found.", 404)
        return error, 404

    @flask_app.errorhandler(405)
    def handle_method_not_allowed(error):
        if request.path.startswith("/api/"):
            return error_response("HTTP method not allowed.", 405)
        return error, 405

    return flask_app


app = create_app()


# =========================================================
# 5. CHẠY ỨNG DỤNG
# =========================================================

if __name__ == "__main__":
    port = int(os.getenv("ACADEMIC_PORT", "5001"))

    print("=" * 50)
    print("ACADEMIC SYSTEM (SYSTEM 1 - SOURCE OF TRUTH)")
    print(f"Web UI & API: http://localhost:{port}")
    print("=" * 50)

    app.run(
        host="0.0.0.0",
        port=port,
        debug=True
    )
