import importlib.util
import json
import unittest
from datetime import datetime
from pathlib import Path

# Import tường minh academic/app.py và integration/sync_service.py để tránh trùng tên module app.py
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_module(module_name, file_path):
    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


academic_app = load_module("academic_app", PROJECT_ROOT / "academic" / "app.py")
Student = academic_app.Student
create_app = academic_app.create_app
db = academic_app.db


class AcademicApiTestCase(unittest.TestCase):
    """Kiểm thử API Academic System và khả năng tương thích với Integration."""

    def setUp(self):
        self.app = create_app("sqlite:///:memory:")
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

        with self.app.app_context():
            db.create_all()
            seed_students = [
                Student(
                    student_id=f"SV{i:03d}",
                    full_name=f"Sinh Vien {i:03d}" if i > 1 else "Nguyen Van An",
                    email=f"sv{i:03d}@gmail.com" if i > 1 else "an@gmail.com",
                    updated_at=datetime(2026, 11, 30, 10, 0, 0),
                )
                for i in range(1, 13)
            ]
            db.session.add_all(seed_students)
            db.session.commit()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()

    def test_index_renders_html(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Academic System", response.get_data(as_text=True))

    def test_get_all_students_matches_spec_contract(self):
        response = self.client.get("/api/students")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["success"])
        self.assertEqual(len(payload["data"]), 12)

        first = payload["data"][0]
        self.assertEqual(set(first.keys()), {"student_id", "full_name", "email", "updated_at"})
        self.assertEqual(first["student_id"], "SV001")
        self.assertEqual(first["full_name"], "Nguyen Van An")
        self.assertEqual(first["email"], "an@gmail.com")
        self.assertEqual(first["updated_at"], "2026-11-30T10:00:00")

    def test_search_students(self):
        response = self.client.get("/api/students?q=Nguyen Van An")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(len(payload["data"]), 1)
        self.assertEqual(payload["data"][0]["student_id"], "SV001")

    def test_get_single_student_and_404(self):
        ok_resp = self.client.get("/api/students/sv001")
        self.assertEqual(ok_resp.status_code, 200)
        self.assertEqual(ok_resp.get_json()["data"]["student_id"], "SV001")

        missing_resp = self.client.get("/api/students/SV999")
        self.assertEqual(missing_resp.status_code, 404)
        self.assertFalse(missing_resp.get_json()["success"])

    def test_create_student_and_duplicate_validation(self):
        create_resp = self.client.post(
            "/api/students",
            data=json.dumps({
                "student_id": "SV013",
                "full_name": "Nguyen Thi Nga",
                "email": "nga.nguyen@gmail.com"
            }),
            content_type="application/json"
        )
        self.assertEqual(create_resp.status_code, 201)
        created = create_resp.get_json()
        self.assertTrue(created["success"])
        self.assertEqual(created["data"]["student_id"], "SV013")

        dup_resp = self.client.post(
            "/api/students",
            data=json.dumps({
                "student_id": "sv013",
                "full_name": "Duplicate Student",
                "email": "dup@gmail.com"
            }),
            content_type="application/json"
        )
        self.assertEqual(dup_resp.status_code, 400)
        self.assertFalse(dup_resp.get_json()["success"])

    def test_update_email_updates_timestamp_and_rejects_invalid_email(self):
        update_resp = self.client.put(
            "/api/students/SV001",
            data=json.dumps({"email": "an_new@gmail.com"}),
            content_type="application/json"
        )
        self.assertEqual(update_resp.status_code, 200)
        body = update_resp.get_json()
        self.assertTrue(body["success"])
        self.assertTrue(body["updated"])
        self.assertEqual(body["data"]["email"], "an_new@gmail.com")
        self.assertNotEqual(body["data"]["updated_at"], "2026-11-30T10:00:00")

        # Gửi lại đúng email hiện tại -> không đổi updated_at
        same_resp = self.client.put(
            "/api/students/SV001",
            data=json.dumps({"email": "an_new@gmail.com"}),
            content_type="application/json"
        )
        self.assertEqual(same_resp.status_code, 200)
        self.assertFalse(same_resp.get_json()["updated"])

        # Email sai định dạng -> 400
        bad_resp = self.client.put(
            "/api/students/SV001",
            data=json.dumps({"email": "invalid-email"}),
            content_type="application/json"
        )
        self.assertEqual(bad_resp.status_code, 400)

        # Sinh viên không tồn tại -> 404
        not_found_resp = self.client.put(
            "/api/students/SV999",
            data=json.dumps({"email": "x@gmail.com"}),
            content_type="application/json"
        )
        self.assertEqual(not_found_resp.status_code, 404)

    def test_delete_student_and_404(self):
        delete_resp = self.client.delete("/api/students/SV012")
        self.assertEqual(delete_resp.status_code, 200)
        body = delete_resp.get_json()
        self.assertTrue(body["success"])
        self.assertEqual(body["data"]["student_id"], "SV012")

        # Xác nhận đã xóa khỏi danh sách
        get_deleted = self.client.get("/api/students/SV012")
        self.assertEqual(get_deleted.status_code, 404)

        list_resp = self.client.get("/api/students")
        self.assertEqual(len(list_resp.get_json()["data"]), 11)

        # Xóa sinh viên không tồn tại -> 404
        missing_resp = self.client.delete("/api/students/SV999")
        self.assertEqual(missing_resp.status_code, 404)
        self.assertFalse(missing_resp.get_json()["success"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
