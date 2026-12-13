CREATE VIEW mart.hrv AS
SELECT
    calendar_date,
    (payload->>'lastNightAvg')::int                   AS last_night_avg_ms,
    (payload->>'lastNight5MinHigh')::int              AS last_night_5min_high_ms,
    (payload->>'weeklyAvg')::int                      AS weekly_avg_ms,
    (payload->'baseline'->>'balancedLow')::int        AS baseline_low_ms,
    (payload->'baseline'->>'balancedUpper')::int      AS baseline_high_ms,
    payload->>'status'                                AS status   -- BALANCED | UNBALANCED | LOW | POOR
FROM raw.hrv;
