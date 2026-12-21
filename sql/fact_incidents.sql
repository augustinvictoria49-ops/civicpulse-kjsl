-- This table contains one row for each grouped service incident.

CREATE TABLE IF NOT EXISTS fact_incidents (
    incident_id INTEGER PRIMARY KEY,
    category_id INTEGER,
    zone_id INTEGER,
    locality VARCHAR,
    first_complaint_time TIMESTAMP,
    last_complaint_time TIMESTAMP,
    complaint_count INTEGER
);