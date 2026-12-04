import logging
import os
import threading
import uuid
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv


# =========================================================
# 1. CẤU HÌNH
# =========================================================

# Xác định thư mục gốc SystemIntegration/
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Đọc cấu hình từ file .env ở thư mục gốc
load_dotenv(PROJECT_ROOT / ".env")

ACADEMIC_API_URL = os.getenv(
    "ACADEMIC_API_URL",
    "http://localhost:5001"
).rstrip("/")

LMS_API_URL = os.getenv(
    "LMS_API_URL",
    "http://localhost:5002"
).rstrip("/")

REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "10"))

# Đường dẫn file log
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "sync.log"

# Tự động tạo thư mục logs nếu chưa tồn tại
LOG_DIR.mkdir(parents=True, exist_ok=True)


# =========================================================
# 2. KHỞI TẠO LOGGER
# =========================================================

logger = logging.getLogger("integration")
logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:
    file_handler = logging.FileHandler(
        LOG_FILE,
        encoding="utf-8"
    )

    file_handler.setFormatter(
        logging.Formatter("%(message)s")
    )

    logger.addHandler(file_handler)


# Ngăn hai lần đồng bộ chạy đồng thời
sync_lock = threading.Lock()


# =========================================================
# 3. CÁC HÀM HỖ TRỢ
# =========================================================

def generate_sync_id():
    """Tạo mã định danh riêng cho mỗi lần đồng bộ."""

    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    random_code = uuid.uuid4().hex[:6].upper()

    return f"SYNC-{timestamp}-{random_code}"


def write_log(sync_id, level, component, event, message):
    """
    Ghi log theo định dạng:

    [TIMESTAMP] [LEVEL] [SYNC_ID] [COMPONENT] [EVENT] MESSAGE
    """

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    log_message = (
        f"[{timestamp}] "
        f"[{level}] "
        f"[{sync_id}] "
        f"[{component}] "
        f"[{event}] "
        f"{message}"
    )

    if level == "ERROR":
        logger.error(log_message)

    elif level == "WARNING":
        logger.warning(log_message)

    else:
        logger.info(log_message)


def map_student(student):
    """
    Chuyển đổi dữ liệu Academic sang cấu trúc LMS.

    Academic:
        student_id
        full_name
        email
        updated_at

    LMS:
        student_code
        student_name
        account_email
        source_updated_at
    """

    if not isinstance(student, dict):
        raise ValueError("Student record must be a JSON object")

    required_fields = [
        "student_id",
        "full_name",
        "email",
        "updated_at"
    ]

    missing_fields = [
        field
        for field in required_fields
        if field not in student or student[field] is None
    ]

    if missing_fields:
        raise ValueError(
            "Missing required fields: "
            + ", ".join(missing_fields)
        )

    return {
        "student_code": student["student_id"],
        "student_name": student["full_name"],
        "account_email": student["email"],
        "source_updated_at": student["updated_at"]
    }


# =========================================================
# 4. LẤY DỮ LIỆU TỪ ACADEMIC
# =========================================================

def fetch_academic_students(sync_id):
    """Gọi API Academic để lấy danh sách sinh viên."""

    url = f"{ACADEMIC_API_URL}/api/students"

    write_log(
        sync_id,
        "INFO",
        "INTEGRATION",
        "ACADEMIC_FETCH_STARTED",
        f"Fetching students from {url}"
    )

    try:
        response = requests.get(
            url,
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        data = response.json()

    except requests.exceptions.Timeout as error:
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "ACADEMIC_FETCH_FAILED",
            f"Request timeout: {error}"
        )

        raise RuntimeError("ACADEMIC_TIMEOUT")

    except requests.exceptions.ConnectionError as error:
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "ACADEMIC_FETCH_FAILED",
            f"Connection error: {error}"
        )

        raise RuntimeError("ACADEMIC_UNAVAILABLE")

    except requests.exceptions.HTTPError as error:
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "ACADEMIC_FETCH_FAILED",
            f"HTTP error: {error}"
        )

        raise RuntimeError("ACADEMIC_HTTP_ERROR")

    except (requests.exceptions.RequestException, ValueError) as error:
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "ACADEMIC_FETCH_FAILED",
            f"Invalid response: {error}"
        )

        raise RuntimeError("ACADEMIC_INVALID_RESPONSE")

    # Kiểm tra cấu trúc JSON
    if not isinstance(data, dict):
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "ACADEMIC_FETCH_FAILED",
            "Response must be a JSON object"
        )

        raise RuntimeError("ACADEMIC_INVALID_RESPONSE")

    if data.get("success") is not True:
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "ACADEMIC_FETCH_FAILED",
            "Academic returned success=false"
        )

        raise RuntimeError("ACADEMIC_RESPONSE_FAILED")

    students = data.get("data")

    if not isinstance(students, list):
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "ACADEMIC_FETCH_FAILED",
            "Response field 'data' must be a list"
        )

        raise RuntimeError("ACADEMIC_INVALID_DATA")

    write_log(
        sync_id,
        "INFO",
        "INTEGRATION",
        "ACADEMIC_FETCH_SUCCESS",
        f"Fetched {len(students)} students"
    )

    return students


# =========================================================
# 5. GỬI DỮ LIỆU SANG LMS
# =========================================================

def send_students_to_lms(sync_id, students):
    """Gửi danh sách sinh viên sang API LMS."""

    url = f"{LMS_API_URL}/api/sync/students"

    write_log(
        sync_id,
        "INFO",
        "INTEGRATION",
        "LMS_SEND_STARTED",
        f"Sending {len(students)} students to LMS"
    )

    try:
        response = requests.post(
            url,
            json={
                "students": students
            },
            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        data = response.json()

    except requests.exceptions.Timeout as error:
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "LMS_SEND_FAILED",
            f"Request timeout: {error}"
        )

        raise RuntimeError("LMS_TIMEOUT")

    except requests.exceptions.ConnectionError as error:
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "LMS_SEND_FAILED",
            f"Connection error: {error}"
        )

        raise RuntimeError("LMS_UNAVAILABLE")

    except requests.exceptions.HTTPError as error:
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "LMS_SEND_FAILED",
            f"HTTP error: {error}"
        )

        raise RuntimeError("LMS_HTTP_ERROR")

    except (requests.exceptions.RequestException, ValueError) as error:
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "LMS_SEND_FAILED",
            f"Invalid response: {error}"
        )

        raise RuntimeError("LMS_INVALID_RESPONSE")

    # Kiểm tra response (success=False vẫn hợp lệ khi có bản ghi lỗi riêng lẻ)
    if not isinstance(data, dict) or not isinstance(data.get("success"), bool):
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "LMS_SEND_FAILED",
            "LMS returned an unsuccessful response"
        )

        raise RuntimeError("LMS_RESPONSE_FAILED")

    # Kiểm tra các trường thống kê
    count_fields = [
        "total",
        "inserted",
        "updated",
        "unchanged",
        "failed"
    ]

    for field in count_fields:
        value = data.get(field)

        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            write_log(
                sync_id,
                "ERROR",
                "INTEGRATION",
                "LMS_SEND_FAILED",
                f"Invalid count field: {field}"
            )

            raise RuntimeError("LMS_INVALID_COUNTS")

    # Kiểm tra tổng số bản ghi
    calculated_total = (
        data["inserted"]
        + data["updated"]
        + data["unchanged"]
        + data["failed"]
    )

    if calculated_total != data["total"]:
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "LMS_SEND_FAILED",
            "LMS response counts do not match total"
        )

        raise RuntimeError("LMS_INCONSISTENT_COUNTS")

    # Kiểm tra tính nhất quán giữa success và failed
    expected_success = data["failed"] == 0

    if data["success"] != expected_success:
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "LMS_SEND_FAILED",
            "LMS success field does not match failed count"
        )

        raise RuntimeError("LMS_INCONSISTENT_SUCCESS_STATUS")

    if data["total"] != len(students):
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "LMS_SEND_FAILED",
            "LMS processed count does not match submitted count"
        )

        raise RuntimeError("LMS_INCOMPLETE_BATCH")

    results = data.get("results")

    if not isinstance(results, list):
        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "LMS_SEND_FAILED",
            "LMS response field 'results' must be a list"
        )

        raise RuntimeError("LMS_INVALID_RESULTS")

    write_log(
        sync_id,
        "INFO",
        "INTEGRATION",
        "LMS_SEND_SUCCESS",
        f"LMS processed {data['total']} student records"
    )

    return data


# =========================================================
# 6. GHI LOG KẾT QUẢ TỪNG SINH VIÊN
# =========================================================

def log_student_results(sync_id, results):
    """Ghi log cho từng sinh viên theo kết quả LMS trả về."""

    valid_statuses = {
        "inserted": "RECORD_INSERTED",
        "updated": "RECORD_UPDATED",
        "unchanged": "RECORD_UNCHANGED",
        "failed": "RECORD_FAILED"
    }

    for result in results:

        student_code = result.get(
            "student_code",
            "UNKNOWN"
        )

        status = str(
            result.get("status", "")
        ).lower()

        message = result.get("message", "")

        event = valid_statuses.get(status)

        if status in ("inserted", "updated", "unchanged"):
            write_log(
                sync_id,
                "INFO",
                "LMS",
                event,
                f"Student {student_code} {status}"
            )

        elif status == "failed":
            write_log(
                sync_id,
                "WARNING",
                "LMS",
                event,
                f"Student {student_code} failed: {message}"
            )

        else:
            write_log(
                sync_id,
                "WARNING",
                "LMS",
                "RECORD_FAILED",
                f"Student {student_code} returned unknown status: {status}"
            )


# =========================================================
# 7. HÀM ĐỒNG BỘ CHÍNH
# =========================================================

def run_sync():
    """
    Thực hiện toàn bộ quy trình:

    1. Lấy dữ liệu Academic.
    2. Ánh xạ dữ liệu.
    3. Gửi dữ liệu sang LMS.
    4. Nhận kết quả.
    5. Ghi log.
    6. Trả kết quả cho Dashboard.
    """

    # Không cho phép hai lần đồng bộ chạy đồng thời
    if not sync_lock.acquire(blocking=False):
        return {
            "success": False,
            "status": "FAILED",
            "message": "Another synchronization is already running."
        }

    sync_id = generate_sync_id()

    write_log(
        sync_id,
        "INFO",
        "INTEGRATION",
        "SYNC_STARTED",
        "Synchronization started"
    )

    try:

        # -------------------------------------------------
        # BƯỚC 1: LẤY DỮ LIỆU ACADEMIC
        # -------------------------------------------------

        source_students = fetch_academic_students(sync_id)

        total_source = len(source_students)

        # -------------------------------------------------
        # BƯỚC 2: ÁNH XẠ DỮ LIỆU
        # -------------------------------------------------

        write_log(
            sync_id,
            "INFO",
            "INTEGRATION",
            "DATA_MAPPING_STARTED",
            f"Mapping {total_source} student records"
        )

        mapped_students = []
        mapping_failed = []

        for student in source_students:

            try:
                mapped_student = map_student(student)
                mapped_students.append(mapped_student)

            except (ValueError, TypeError) as error:

                student_code = (
                    student.get("student_id", "UNKNOWN")
                    if isinstance(student, dict)
                    else "UNKNOWN"
                )

                mapping_failed.append({
                    "student_code": student_code,
                    "status": "failed",
                    "message": str(error)
                })

                write_log(
                    sync_id,
                    "WARNING",
                    "INTEGRATION",
                    "RECORD_FAILED",
                    f"Student {student_code} mapping failed: {error}"
                )

        write_log(
            sync_id,
            "INFO",
            "INTEGRATION",
            "DATA_MAPPING_SUCCESS",
            f"Mapped {len(mapped_students)} records; "
            f"mapping_failed={len(mapping_failed)}"
        )

        # -------------------------------------------------
        # BƯỚC 3: GỬI DỮ LIỆU SANG LMS
        # -------------------------------------------------

        if mapped_students:
            lms_result = send_students_to_lms(
                sync_id,
                mapped_students
            )

        else:
            # Không có bản ghi hợp lệ để gửi sang LMS
            lms_result = {
                "total": 0,
                "inserted": 0,
                "updated": 0,
                "unchanged": 0,
                "failed": 0,
                "results": []
            }

        # -------------------------------------------------
        # BƯỚC 4: GHI LOG KẾT QUẢ TỪNG SINH VIÊN
        # -------------------------------------------------

        log_student_results(
            sync_id,
            lms_result["results"]
        )

        # -------------------------------------------------
        # BƯỚC 5: TỔNG HỢP KẾT QUẢ
        # -------------------------------------------------

        inserted = lms_result["inserted"]
        updated = lms_result["updated"]
        unchanged = lms_result["unchanged"]

        failed = (
            lms_result["failed"]
            + len(mapping_failed)
        )

        successful = inserted + updated + unchanged

        total = total_source

        all_results = (
            mapping_failed
            + lms_result["results"]
        )

        if failed == 0:
            final_status = "SUCCESS"
            final_level = "INFO"
            final_event = "SYNC_COMPLETED"

        elif successful > 0:
            final_status = "PARTIAL_SUCCESS"
            final_level = "WARNING"
            final_event = "SYNC_PARTIAL_SUCCESS"

        else:
            final_status = "FAILED"
            final_level = "ERROR"
            final_event = "SYNC_FAILED"

        summary = {
            "success": failed == 0,
            "sync_id": sync_id,
            "status": final_status,
            "total": total,
            "inserted": inserted,
            "updated": updated,
            "unchanged": unchanged,
            "failed": failed,
            "results": all_results,
            "message": "Synchronization finished."
        }

        write_log(
            sync_id,
            final_level,
            "INTEGRATION",
            final_event,
            f"Status={final_status}, "
            f"Total={total}, "
            f"Inserted={inserted}, "
            f"Updated={updated}, "
            f"Unchanged={unchanged}, "
            f"Failed={failed}"
        )

        return summary

    # -----------------------------------------------------
    # BƯỚC 6: XỬ LÝ LỖI TOÀN BỘ LẦN ĐỒNG BỘ
    # -----------------------------------------------------

    except RuntimeError as error:

        reason = str(error)

        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "SYNC_FAILED",
            f"Status=FAILED, Reason={reason}"
        )

        return {
            "success": False,
            "sync_id": sync_id,
            "status": "FAILED",
            "total": 0,
            "inserted": 0,
            "updated": 0,
            "unchanged": 0,
            "failed": 0,
            "results": [],
            "message": reason
        }

    except Exception as error:

        write_log(
            sync_id,
            "ERROR",
            "INTEGRATION",
            "SYNC_FAILED",
            f"Status=FAILED, Reason=UNEXPECTED_ERROR, Detail={error}"
        )

        return {
            "success": False,
            "sync_id": sync_id,
            "status": "FAILED",
            "total": 0,
            "inserted": 0,
            "updated": 0,
            "unchanged": 0,
            "failed": 0,
            "results": [],
            "message": "Unexpected integration error."
        }

    finally:
        sync_lock.release()


# =========================================================
# 8. KIỂM TRA TRẠNG THÁI ACADEMIC VÀ LMS
# =========================================================

def check_system_status():
    """
    Kiểm tra khả năng truy cập API Academic và LMS.

    Không sử dụng database trực tiếp.
    """

    systems = {
        "academic": f"{ACADEMIC_API_URL}/api/students",
        "lms": f"{LMS_API_URL}/api/students"
    }

    status = {}

    for name, url in systems.items():

        try:
            response = requests.get(
                url,
                timeout=REQUEST_TIMEOUT
            )

            response.raise_for_status()

            status[name] = {
                "online": True,
                "http_status": response.status_code,
                "message": "Connected"
            }

        except requests.exceptions.Timeout:

            status[name] = {
                "online": False,
                "http_status": None,
                "message": "Timeout"
            }

        except requests.exceptions.ConnectionError:

            status[name] = {
                "online": False,
                "http_status": None,
                "message": "Unavailable"
            }

        except requests.exceptions.RequestException as error:

            status[name] = {
                "online": False,
                "http_status": getattr(
                    getattr(error, "response", None),
                    "status_code",
                    None
                ),
                "message": "Request failed"
            }

    return status


# =========================================================
# 9. ĐỌC FILE LOG
# =========================================================

def read_recent_logs(limit=200):
    """Đọc các dòng log mới nhất để hiển thị trên Dashboard."""

    if not LOG_FILE.exists():
        return []

    try:
        lines = LOG_FILE.read_text(
            encoding="utf-8"
        ).splitlines()

        return lines[-limit:]

    except OSError:
        return []