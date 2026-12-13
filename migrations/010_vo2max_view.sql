CREATE VIEW mart.vo2max AS
SELECT
    calendar_date,
    (payload->'generic'->>'vo2MaxPreciseValue')::numeric(4,1) AS vo2max,          -- running/walking
    payload->'generic'->>'sport'                              AS sport,
    (payload->'cycling'->>'vo2MaxPreciseValue')::numeric(4,1) AS vo2max_cycling   -- NULL unless you ride with power
FROM raw.vo2max;
