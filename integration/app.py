import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template

from sync_service import (
    run_sync,
    check_system_status,
    read_recent_logs
)


# =========================================================
# 1. KHỞI TẠO FLASK VÀ ĐỌC CẤU HÌNH
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

app = Flask(__name__)


# =========================================================
# 2. DASHBOARD
# =========================================================

@app.route("/", methods=["GET"])
def dashboard():
    """Hiển thị giao diện Dashboard."""

    return render_template("dashboard.html")


# =========================================================
# 3. API BẮT ĐẦU ĐỒNG BỘ
# =========================================================

@app.route("/sync", methods=["POST"])
def synchronize():
    """
    Nhận yêu cầu đồng bộ từ Dashboard.

    Gọi hàm run_sync() trong sync_service.py.
    """

    result = run_sync()

    # Một lần đồng bộ khác đang chạy
    if result.get("message", "").startswith(
        "Another synchronization"
    ):
        return jsonify(result), 409

    # Đồng bộ thất bại
    if result.get("status") == "FAILED":
        return jsonify(result), 502

    # SUCCESS hoặc PARTIAL_SUCCESS
    return jsonify(result), 200


# =========================================================
# 4. API XEM LOG
# =========================================================

@app.route("/logs", methods=["GET"])
def get_logs():
    """Trả về các dòng log gần đây."""

    logs = read_recent_logs(limit=200)

    return jsonify({
        "success": True,
        "logs": logs
    }), 200


# =========================================================
# 5. API KIỂM TRA TRẠNG THÁI HỆ THỐNG
# =========================================================

@app.route("/api/sync/status", methods=["GET"])
def get_sync_status():
    """
    Kiểm tra khả năng kết nối đến Academic và LMS.
    """

    systems = check_system_status()

    all_online = all(
        system["online"]
        for system in systems.values()
    )

    return jsonify({
        "success": True,
        "integration": "online",
        "all_online": all_online,
        "systems": systems
    }), 200


# =========================================================
# 6. CHẠY ỨNG DỤNG
# =========================================================

if __name__ == "__main__":

    port = int(
        os.getenv("INTEGRATION_PORT", "5003")
    )

    print("=" * 50)
    print("INTEGRATION SERVICE")
    print(f"Dashboard: http://localhost:{port}")
    print("=" * 50)

    app.run(
        host="0.0.0.0",
        port=port,
        debug=True
    )