
-- Zone dimension: one row for each distinct recorded KJSL zone value.
--
-- Missing or blank zone values are assigned to Unallocated.
--
-- IMPORTANT:
-- The locality-to-zone mapping from Mr. Verma is still pending.
-- Do not infer or assign zones to non-consumer complaints until
-- the approved mapping is received.
--
-- Source zone variations are preserved for now. Standardisation
-- can be performed after KJSL confirms the approved zone mapping.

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

    UNION

    SELECT 'Unallocated'
)
AS recorded_zones
ON CONFLICT (zone_name) DO NOTHING;
