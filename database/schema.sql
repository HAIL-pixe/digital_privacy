-- Digital Privacy Protection — MySQL schema (practicum deployment)
-- Run in MySQL Workbench after creating/selecting your server, or:
--   mysql -u root -p < database/schema.sql
-- For the zero-setup local demo you do NOT need this file:
-- the app defaults to SQLite (DB_ENGINE=sqlite) and creates its tables itself.

CREATE DATABASE IF NOT EXISTS digital_privacy_protection;
USE digital_privacy_protection;

CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    telegram_chat_id VARCHAR(64),          -- optional: enables bot DM alerts
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS cases (
    case_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    description TEXT,
    platform VARCHAR(50) DEFAULT 'Telegram',
    content_type VARCHAR(50),
    message_reference VARCHAR(500),
    status ENUM('open','under_review','reported','closed') DEFAULT 'open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
) ENGINE=InnoDB;

-- Registered Telegram groups and channels (bot must be a member)
CREATE TABLE IF NOT EXISTS telegram_sources (
    source_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    chat_id VARCHAR(50) NOT NULL,
    chat_title VARCHAR(255),
    chat_type ENUM('group', 'supergroup', 'channel'),
    username VARCHAR(255),                 -- optional, used to build https://t.me/<username>/<id> links
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_source_user (user_id, chat_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
) ENGINE=InnoDB;

-- Telegram message references (metadata only — no text/media copies)
CREATE TABLE IF NOT EXISTS telegram_events (
    event_id INT AUTO_INCREMENT PRIMARY KEY,
    source_id INT NOT NULL,
    case_id INT NULL,
    update_id BIGINT UNIQUE NOT NULL,
    message_id BIGINT NOT NULL,
    content_type VARCHAR(50),
    message_reference VARCHAR(500),
    review_status ENUM('new','under_review','potential_harm','not_harmful','reported') DEFAULT 'new',
    received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (source_id) REFERENCES telegram_sources(source_id),
    FOREIGN KEY (case_id) REFERENCES cases(case_id)
) ENGINE=InnoDB;

-- Telegram removal report tracking
CREATE TABLE IF NOT EXISTS telegram_reports (
    telegram_report_id INT AUTO_INCREMENT PRIMARY KEY,
    case_id INT NOT NULL,
    event_id INT NOT NULL,
    report_status ENUM('draft','ready','submitted','under_review','removed','rejected') DEFAULT 'draft',
    platform_reference VARCHAR(255),
    report_text TEXT,                      -- generated draft (extension of the spec ERD)
    submitted_at DATETIME NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (case_id) REFERENCES cases(case_id),
    FOREIGN KEY (event_id) REFERENCES telegram_events(event_id)
) ENGINE=InnoDB;

-- Telegram notifications
CREATE TABLE IF NOT EXISTS telegram_notifications (
    notification_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    event_id INT,
    message TEXT NOT NULL,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (event_id) REFERENCES telegram_events(event_id)
) ENGINE=InnoDB;
