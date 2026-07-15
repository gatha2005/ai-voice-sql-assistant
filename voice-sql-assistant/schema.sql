-- =============================================================
-- Sample database for the AI Voice-Based SQL Database Assistant
-- Run this once in MySQL to create a demo database you can query.
-- =============================================================

CREATE DATABASE IF NOT EXISTS voice_sql_db;
USE voice_sql_db;

DROP TABLE IF EXISTS employees;

CREATE TABLE employees (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    department    VARCHAR(50)  NOT NULL,
    designation   VARCHAR(50)  NOT NULL,
    salary        DECIMAL(10, 2) NOT NULL,
    age           INT,
    joining_date  DATE
);

INSERT INTO employees (name, department, designation, salary, age, joining_date) VALUES
('Aarav Sharma',   'IT',      'Software Engineer', 65000.00, 26, '2022-03-14'),
('Priya Verma',    'HR',      'HR Manager',        72000.00, 34, '2019-07-01'),
('Rohan Mehta',    'SALES',   'Sales Executive',   45000.00, 24, '2023-01-10'),
('Sneha Iyer',     'IT',      'Data Analyst',      58000.00, 28, '2021-11-05'),
('Karan Kapoor',   'FINANCE', 'Accountant',        51000.00, 30, '2020-06-20'),
('Ananya Das',     'IT',      'Senior Engineer',   95000.00, 32, '2018-09-15'),
('Vikram Singh',   'SALES',   'Sales Manager',     88000.00, 38, '2016-02-28'),
('Neha Gupta',     'HR',      'Recruiter',         42000.00, 25, '2023-05-19'),
('Arjun Nair',     'FINANCE', 'Finance Manager',   99000.00, 41, '2014-04-01'),
('Ishita Rao',     'IT',      'QA Engineer',       55000.00, 27, '2022-08-23');
