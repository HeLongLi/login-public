CREATE DATABASE IF NOT EXISTS `api_test_demo` DEFAULT CHARACTER SET utf8mb4;

USE `api_test_demo`;

CREATE TABLE IF NOT EXISTS `test_run` (
    `id` BIGINT PRIMARY KEY AUTO_INCREMENT,
    `run_no` VARCHAR(64) NOT NULL UNIQUE,
    `env` VARCHAR(32) NOT NULL,
    `started_at` DATETIME NOT NULL,
    `finished_at` DATETIME NOT NULL,
    `total` INT NOT NULL,
    `passed` INT NOT NULL,
    `failed` INT NOT NULL,
    `status` VARCHAR(16) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `test_result` (
    `id` BIGINT PRIMARY KEY AUTO_INCREMENT,
    `run_no` VARCHAR(64) NOT NULL,
    `case_id` VARCHAR(64) NOT NULL,
    `case_title` VARCHAR(255) NOT NULL,
    `api_name` VARCHAR(64) NOT NULL,
    `request_method` VARCHAR(16) NOT NULL,
    `request_url` VARCHAR(255) NOT NULL,
    `request_data` JSON NULL,
    `expected_summary` TEXT NULL,
    `actual_status` INT NOT NULL,
    `actual_response` JSON NULL,
    `assertion_result` VARCHAR(16) NOT NULL,
    `error_message` TEXT NULL,
    `response_time_ms` INT NOT NULL,
    `created_at` DATETIME NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
