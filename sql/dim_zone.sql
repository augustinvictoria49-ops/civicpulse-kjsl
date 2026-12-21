-- This table contains one row for each recorded KJSL zone value,
-- preserving source variations, plus Unallocated for missing zones.

CREATE TABLE IF NOT EXISTS dim_zone (
    zone_id INTEGER PRIMARY KEY,
    zone_name VARCHAR NOT NULL UNIQUE
);

INSERT INTO dim_zone (zone_id, zone_name)
SELECT
    ROW_NUMBER() OVER (ORDER BY zone_name)::INTEGER AS zone_id,
    zone_name
FROM (
    SELECT DISTINCT
        COALESCE(NULLIF(TRIM(zone), ''), 'Unallocated') AS zone_name
    FROM complaints
)
ON CONFLICT DO NOTHING;