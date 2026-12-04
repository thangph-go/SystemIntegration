-- =====================================================
-- INIT LMS DATABASE
-- Hệ thống quản lý học tập (LMS)
-- =====================================================

-- 1. Tạo cơ sở dữ liệu
CREATE DATABASE IF NOT EXISTS lms_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE lms_db;

-- 2. Tạo bảng students
CREATE TABLE IF NOT EXISTS students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    student_code VARCHAR(20) NOT NULL UNIQUE,
    student_name VARCHAR(100) NOT NULL,
    account_email VARCHAR(100) NOT NULL,
    source_updated_at DATETIME NULL,
    synced_at DATETIME NOT NULL
        DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
);