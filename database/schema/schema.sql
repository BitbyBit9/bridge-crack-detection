-- Database Schema for AI-Based Bridge Crack Detection and Severity Assessment System
-- Group B14 | Savitribai Phule Pune University | Academic Year 2026-2027

-- Users Table
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'engineer',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Bridges Table
CREATE TABLE IF NOT EXISTS bridges (
    id SERIAL PRIMARY KEY,
    bridge_id VARCHAR(100) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    location VARCHAR(255) NOT NULL,
    bridge_type VARCHAR(100) NOT NULL,
    material VARCHAR(100) NOT NULL,
    description TEXT,
    registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Inspections Table
CREATE TABLE IF NOT EXISTS inspections (
    id SERIAL PRIMARY KEY,
    bridge_id INTEGER REFERENCES bridges(id) ON DELETE CASCADE,
    inspection_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    inspector_name VARCHAR(255) NOT NULL,
    method VARCHAR(50) DEFAULT 'Image',
    status VARCHAR(50) DEFAULT 'Completed',
    summary TEXT,
    overall_severity VARCHAR(50) DEFAULT 'Minor',
    crack_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Inspection Media Table
CREATE TABLE IF NOT EXISTS inspection_media (
    id SERIAL PRIMARY KEY,
    inspection_id INTEGER REFERENCES inspections(id) ON DELETE CASCADE,
    media_type VARCHAR(50) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    annotated_path VARCHAR(500),
    filename VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Detections Table
CREATE TABLE IF NOT EXISTS detections (
    id SERIAL PRIMARY KEY,
    inspection_id INTEGER REFERENCES inspections(id) ON DELETE CASCADE,
    media_id INTEGER REFERENCES inspection_media(id) ON DELETE CASCADE,
    crack_id VARCHAR(100) NOT NULL,
    confidence FLOAT NOT NULL,
    bbox_x1 FLOAT NOT NULL,
    bbox_y1 FLOAT NOT NULL,
    bbox_x2 FLOAT NOT NULL,
    bbox_y2 FLOAT NOT NULL,
    pixel_area FLOAT,
    pixel_length FLOAT,
    pixel_width FLOAT,
    physical_length_mm FLOAT,
    physical_width_mm FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Segmentation Results Table
CREATE TABLE IF NOT EXISTS segmentation_results (
    id SERIAL PRIMARY KEY,
    detection_id INTEGER REFERENCES detections(id) ON DELETE CASCADE,
    mask_path VARCHAR(500),
    polygon_data JSONB,
    contour_count INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Severity Assessments Table
CREATE TABLE IF NOT EXISTS severity_assessments (
    id SERIAL PRIMARY KEY,
    inspection_id INTEGER REFERENCES inspections(id) ON DELETE CASCADE,
    detection_id INTEGER REFERENCES detections(id) ON DELETE CASCADE,
    category VARCHAR(50) NOT NULL,
    score FLOAT NOT NULL,
    reason TEXT NOT NULL,
    supporting_evidence JSONB,
    assessment_method VARCHAR(100) DEFAULT 'Rule-based Multi-parameter Crack Analysis',
    is_overridden BOOLEAN DEFAULT FALSE,
    engineer_notes TEXT,
    reviewer_name VARCHAR(255),
    reviewed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Historical Comparisons Table
CREATE TABLE IF NOT EXISTS historical_comparisons (
    id SERIAL PRIMARY KEY,
    bridge_id INTEGER REFERENCES bridges(id) ON DELETE CASCADE,
    inspection_a_id INTEGER REFERENCES inspections(id),
    inspection_b_id INTEGER REFERENCES inspections(id),
    diff_summary TEXT NOT NULL,
    crack_count_delta INTEGER DEFAULT 0,
    severity_shift VARCHAR(100),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Inspection Reports Table
CREATE TABLE IF NOT EXISTS inspection_reports (
    id SERIAL PRIMARY KEY,
    inspection_id INTEGER REFERENCES inspections(id) ON DELETE CASCADE,
    report_number VARCHAR(100) UNIQUE NOT NULL,
    title VARCHAR(255) NOT NULL,
    generated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    pdf_path VARCHAR(500),
    html_content TEXT,
    ai_summary TEXT,
    status VARCHAR(50) DEFAULT 'Approved',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Chat Sessions Table
CREATE TABLE IF NOT EXISTS chat_sessions (
    id SERIAL PRIMARY KEY,
    title VARCHAR(255) DEFAULT 'Bridge Inspection Analysis',
    user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Chat Messages Table
CREATE TABLE IF NOT EXISTS chat_messages (
    id SERIAL PRIMARY KEY,
    session_id INTEGER REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role VARCHAR(50) NOT NULL,
    content TEXT NOT NULL,
    sources JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

