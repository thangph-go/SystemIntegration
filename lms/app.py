from sqlalchemy import or_
import re
from datetime import datetime
from flask import request
from flask import Flask, jsonify, render_template
from flask_sqlalchemy import SQLAlchemy
from urllib.parse import quote_plus

app = Flask(__name__)


MYSQL_USER = "root"
MYSQL_PASSWORD = "MATKHAU_MYSQL"

app.config["SQLALCHEMY_DATABASE_URI"] = (
    f"mysql+pymysql://{MYSQL_USER}:"
    f"{quote_plus(MYSQL_PASSWORD)}@localhost:3306/lms_db"
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Student(db.Model):
    __tablename__ = "students"

    student_id = db.Column(db.String(20), primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    updated_at = db.Column(db.DateTime)
    source_updated_at = db.Column(db.DateTime, nullable=True)



@app.route("/")
def home():
    keyword = request.args.get("q", "").strip()

    query = Student.query

    if keyword:
        search = f"%{keyword}%"
        query = query.filter(
            or_(
                Student.student_id.ilike(search),
                Student.full_name.ilike(search),
                Student.email.ilike(search)
            )
        )

    students = query.order_by(Student.student_id).all()

    return render_template(
        "students.html",
        students=students,
        keyword=keyword
    )



@app.route("/api/students", methods=["GET"])
def get_students():
    students = Student.query.order_by(Student.student_id).all()

    result = []
    for student in students:
        result.append({
            "student_id": student.student_id,
            "full_name": student.full_name,
            "email": student.email
        })

    return jsonify(result)


@app.route("/api/sync/students", methods=["POST"])
def sync_students():
    data = request.get_json(silent=True)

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
            if isinstance(item, dict) else None
        )

        try:
            if not isinstance(item, dict):
                raise ValueError("Ban ghi khong hop le")

            code = item.get("student_code")
            name = item.get("student_name")
            email = item.get("account_email")
            time_text = item.get("source_updated_at")

            # Kiem tra cac truong bat buoc
            if not all(
                isinstance(x, str) and x.strip()
                for x in [code, name, email, time_text]
            ):
                raise ValueError("Thieu hoac sai du lieu")

            code = code.strip()
            name = name.strip()
            email = email.strip()
            time_text = time_text.strip()
            student_code = code

            if (len(code) > 20 or
                len(name) > 100 or
                len(email) > 100):
                raise ValueError("Du lieu qua dai")

            # Kiem tra email
            if not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+", email
            ):
                raise ValueError("Email khong hop le")

            # Kiem tra thoi gian tu Academic
            try:
                source_time = datetime.strptime(
                    time_text, "%Y-%m-%dT%H:%M:%S"
                )
            except ValueError:
                raise ValueError(
                    "source_updated_at khong hop le"
                )

            student = db.session.get(Student, code)

            if student is None:
                # Sinh vien moi
                student = Student(
                    student_id=code,
                    full_name=name,
                    email=email,
                    source_updated_at=source_time
                )
                db.session.add(student)
                db.session.commit()

                inserted += 1
                status = "inserted"
                reason = None

            elif (
                student.source_updated_at is not None
                and source_time <= student.source_updated_at
            ):
                # Du lieu cu hoac da duoc xu ly
                unchanged += 1
                status = "unchanged"
                reason = "source_not_newer"

            elif (
                student.full_name == name
                and student.email == email
            ):
                # Noi dung khong doi, ghi nhan phien ban moi
                student.source_updated_at = source_time
                db.session.commit()

                unchanged += 1
                status = "unchanged"
                reason = None

            else:
                # Du lieu tu Academic moi hon
                student.full_name = name
                student.email = email
                student.source_updated_at = source_time
                db.session.commit()

                updated += 1
                status = "updated"
                reason = None

            result = {
                "student_code": code,
                "status": status
            }
            if reason:
                result["reason"] = reason

            results.append(result)

        except ValueError as error:
            db.session.rollback()
            failed += 1
            results.append({
                "student_code": student_code,
                "status": "failed",
                "message": str(error)
            })

        except Exception:
            db.session.rollback()
            app.logger.exception(
                "Loi dong bo: %s", student_code
            )
            failed += 1
            results.append({
                "student_code": student_code,
                "status": "failed",
                "message": "Loi xu ly du lieu"
            })

    return jsonify({
        "success": failed == 0,
        "total": len(students),
        "inserted": inserted,
        "updated": updated,
        "unchanged": unchanged,
        "failed": failed,
        "results": results
    }), 200


@app.route("/api/students/<student_code>", methods=["GET"])
def get_student(student_code):
    student = db.session.get(Student, student_code)

    if student is None:
        return jsonify({
            "success": False,
            "message": "Khong tim thay sinh vien"
        }), 404

    return jsonify({
        "success": True,
        "data": {
            "student_id": student.student_id,
            "full_name": student.full_name,
            "email": student.email,
            "updated_at": (
                student.updated_at.isoformat()
                if student.updated_at else None
            ),
            "source_updated_at": (
                student.source_updated_at.isoformat()
                if student.source_updated_at else None
            )
        }
    }), 200


if __name__ == "__main__":
    app.run(debug=True, port=5002)
