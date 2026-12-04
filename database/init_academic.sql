-- =========================================================
-- Thành viên 1 (Academic System) - Khởi tạo Database & Dữ liệu mẫu
-- Database: academic_db
-- Bảng: students
-- =========================================================

CREATE DATABASE IF NOT EXISTS academic_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE academic_db;

CREATE TABLE IF NOT EXISTS students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_id VARCHAR(20) NOT NULL UNIQUE COMMENT 'Mã sinh viên',
    full_name VARCHAR(100) NOT NULL COMMENT 'Họ và tên sinh viên',
    email VARCHAR(100) NOT NULL COMMENT 'Email chính thức tại Academic',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT 'Thời gian cập nhật gần nhất'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Khởi tạo 12 sinh viên mẫu (dữ liệu giả lập phục vụ demo tích hợp)
INSERT INTO students (student_id, full_name, email, updated_at) VALUES
    ('SV001', 'Nguyen Van An', 'an@gmail.com', '2026-11-30 10:00:00'),
    ('SV002', 'Tran Thi Binh', 'binh.tran@gmail.com', '2026-11-30 10:00:00'),
    ('SV003', 'Le Van Cuong', 'cuong.le@gmail.com', '2026-11-30 10:00:00'),
    ('SV004', 'Pham Minh Duc', 'duc.pham@gmail.com', '2026-11-30 10:00:00'),
    ('SV005', 'Hoang Thi Em', 'em.hoang@gmail.com', '2026-11-30 10:00:00'),
    ('SV006', 'Vo Quoc Gia', 'gia.vo@gmail.com', '2026-11-30 10:00:00'),
    ('SV007', 'Dang Thi Hoa', 'hoa.dang@gmail.com', '2026-11-30 10:00:00'),
    ('SV008', 'Bui Quang Huy', 'huy.bui@gmail.com', '2026-11-30 10:00:00'),
    ('SV009', 'Doan Thi Lan', 'lan.doan@gmail.com', '2026-11-30 10:00:00'),
    ('SV010', 'Ngo Thanh Long', 'long.ngo@gmail.com', '2026-11-30 10:00:00'),
    ('SV011', 'Vuong Thi Mai', 'mai.vuong@gmail.com', '2026-11-30 10:00:00'),
    ('SV012', 'Truong Minh Nam', 'nam.truong@gmail.com', '2026-11-30 10:00:00')
ON DUPLICATE KEY UPDATE
    full_name = VALUES(full_name),
    email = VALUES(email),
    updated_at = VALUES(updated_at);
