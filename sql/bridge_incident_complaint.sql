-- This table contains one row for each link between an incident and an individual complaint.

CREATE TABLE IF NOT EXISTS bridge_incident_complaint (
    incident_id INTEGER NOT NULL,
    complaint_id VARCHAR NOT NULL,
    PRIMARY KEY (incident_id, complaint_id)
);