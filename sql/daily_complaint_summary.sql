-- This table contains one row per summary date, complaint category,
-- and zone, showing daily complaint activity.

CREATE TABLE IF NOT EXISTS daily_complaint_summary (
    summary_date DATE NOT NULL,
    category_id INTEGER NOT NULL,
    zone_id INTEGER NOT NULL,
    complaints_opened INTEGER,
    complaints_marked_resolved INTEGER,
    complaints_marked_closed INTEGER,
    complaints_still_open INTEGER,
    PRIMARY KEY (summary_date, category_id, zone_id)
);