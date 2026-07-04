CREATE DATABASE IF NOT EXISTS hrms_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE hrms_db;

-- Company details and branding
CREATE TABLE companies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(10) NOT NULL,
    logo_path VARCHAR(255) DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- User accounts for authentication
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id VARCHAR(20) NOT NULL,
    email VARCHAR(150) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'employee') NOT NULL DEFAULT 'employee',
    is_verified TINYINT(1) DEFAULT 0,
    is_first_login TINYINT(1) DEFAULT 1,
    company_id INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_employee_id (employee_id),
    UNIQUE KEY uq_email (email),
    CONSTRAINT fk_user_company FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Detailed employee profile information
CREATE TABLE employee_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    phone VARCHAR(20) DEFAULT NULL,
    profile_picture VARCHAR(255) DEFAULT NULL,

    -- job info
    job_position VARCHAR(100) DEFAULT NULL,
    department VARCHAR(100) DEFAULT NULL,
    manager_id INT DEFAULT NULL,
    location VARCHAR(100) DEFAULT NULL,
    date_of_joining DATE DEFAULT NULL,

    -- private info
    date_of_birth DATE DEFAULT NULL,
    residing_address TEXT DEFAULT NULL,
    nationality VARCHAR(50) DEFAULT NULL,
    personal_email VARCHAR(150) DEFAULT NULL,
    gender ENUM('male', 'female', 'other') DEFAULT NULL,
    marital_status ENUM('single', 'married', 'divorced', 'widowed') DEFAULT NULL,

    -- bank details
    bank_account_number VARCHAR(30) DEFAULT NULL,
    bank_name VARCHAR(100) DEFAULT NULL,
    ifsc_code VARCHAR(20) DEFAULT NULL,
    pan_number VARCHAR(20) DEFAULT NULL,
    uan_number VARCHAR(20) DEFAULT NULL,
    emp_code VARCHAR(20) DEFAULT NULL,

    -- resume section
    about TEXT DEFAULT NULL,
    love_about_job TEXT DEFAULT NULL,
    interests_hobbies TEXT DEFAULT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_profile_user (user_id),
    CONSTRAINT fk_profile_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_profile_manager FOREIGN KEY (manager_id) REFERENCES employee_profiles(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE INDEX idx_profile_department ON employee_profiles(department);
CREATE INDEX idx_profile_manager ON employee_profiles(manager_id);

-- Employee skills
CREATE TABLE skills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    skill_name VARCHAR(100) NOT NULL,
    CONSTRAINT fk_skill_employee FOREIGN KEY (employee_id) REFERENCES employee_profiles(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Employee certifications
CREATE TABLE certifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    name VARCHAR(200) NOT NULL,
    issued_by VARCHAR(100) DEFAULT NULL,
    issue_date DATE DEFAULT NULL,
    CONSTRAINT fk_cert_employee FOREIGN KEY (employee_id) REFERENCES employee_profiles(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Uploaded documents (contracts, ID proofs, etc.)
CREATE TABLE documents (
    id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    document_name VARCHAR(200) NOT NULL,
    file_path VARCHAR(255) NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_doc_employee FOREIGN KEY (employee_id) REFERENCES employee_profiles(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Salary structure per employee
CREATE TABLE salary_structures (
    id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    wage_type ENUM('fixed') DEFAULT 'fixed',
    monthly_wage DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    working_days_per_week INT DEFAULT 5,
    break_time_hours DECIMAL(4, 2) DEFAULT 1.00,

    -- percentage configs for salary components
    basic_percentage DECIMAL(5, 2) DEFAULT 50.00,
    hra_percentage DECIMAL(5, 2) DEFAULT 50.00,
    standard_allowance DECIMAL(12, 2) DEFAULT 4167.00,
    perf_bonus_percentage DECIMAL(5, 2) DEFAULT 8.33,
    lta_percentage DECIMAL(5, 2) DEFAULT 8.33,

    -- provident fund rates
    pf_employee_pct DECIMAL(5, 2) DEFAULT 12.00,
    pf_employer_pct DECIMAL(5, 2) DEFAULT 12.00,

    -- tax
    professional_tax DECIMAL(10, 2) DEFAULT 200.00,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_salary_employee (employee_id),
    CONSTRAINT fk_salary_employee FOREIGN KEY (employee_id) REFERENCES employee_profiles(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Daily attendance records
CREATE TABLE attendance (
    id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    date DATE NOT NULL,
    check_in TIME DEFAULT NULL,
    check_out TIME DEFAULT NULL,
    work_hours DECIMAL(5, 2) DEFAULT NULL,
    extra_hours DECIMAL(5, 2) DEFAULT 0.00,
    status ENUM('present', 'absent', 'half_day', 'leave') DEFAULT 'absent',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_attendance_day (employee_id, date),
    CONSTRAINT fk_attendance_employee FOREIGN KEY (employee_id) REFERENCES employee_profiles(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE INDEX idx_attendance_date ON attendance(date);

-- Leave categories
CREATE TABLE leave_types (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL,
    default_days INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Yearly leave allocation per employee
CREATE TABLE leave_allocations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    leave_type_id INT NOT NULL,
    year INT NOT NULL,
    total_days INT NOT NULL DEFAULT 0,
    used_days INT DEFAULT 0,
    UNIQUE KEY uq_allocation (employee_id, leave_type_id, year),
    CONSTRAINT fk_alloc_employee FOREIGN KEY (employee_id) REFERENCES employee_profiles(id) ON DELETE CASCADE,
    CONSTRAINT fk_alloc_type FOREIGN KEY (leave_type_id) REFERENCES leave_types(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Leave requests submitted by employees
CREATE TABLE leave_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    employee_id INT NOT NULL,
    leave_type_id INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    days DECIMAL(4, 2) NOT NULL,
    reason TEXT DEFAULT NULL,
    attachment_path VARCHAR(255) DEFAULT NULL,
    status ENUM('pending', 'approved', 'rejected') DEFAULT 'pending',
    admin_comment TEXT DEFAULT NULL,
    reviewed_by INT DEFAULT NULL,
    reviewed_at TIMESTAMP NULL DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_leave_employee FOREIGN KEY (employee_id) REFERENCES employee_profiles(id) ON DELETE CASCADE,
    CONSTRAINT fk_leave_type FOREIGN KEY (leave_type_id) REFERENCES leave_types(id),
    CONSTRAINT fk_leave_reviewer FOREIGN KEY (reviewed_by) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE INDEX idx_leave_status ON leave_requests(status);
CREATE INDEX idx_leave_dates ON leave_requests(start_date, end_date);

-- Tracks the last serial number used per company per year for employee ID generation
CREATE TABLE id_serial_tracker (
    id INT AUTO_INCREMENT PRIMARY KEY,
    company_id INT NOT NULL,
    year INT NOT NULL,
    last_serial INT DEFAULT 0,
    UNIQUE KEY uq_serial (company_id, year),
    CONSTRAINT fk_serial_company FOREIGN KEY (company_id) REFERENCES companies(id) ON DELETE CASCADE
) ENGINE=InnoDB;
