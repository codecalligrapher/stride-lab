CREATE SCHEMA IF NOT EXISTS mart;

CREATE VIEW mart.activities AS
SELECT
    activity_id,
    start_time,
    payload->>'activityName'                          AS name,
    payload->'activityType'->>'typeKey'               AS type,
    (payload->>'distance')::float8 / 1000             AS distance_km,
    (payload->>'movingDuration')::float8 / 60         AS moving_min,
    -- pace in min/km; NULLIF avoids divide-by-zero on non-distance activities
    (payload->>'movingDuration')::float8 / 60
        / NULLIF((payload->>'distance')::float8 / 1000, 0) AS pace_min_per_km,
    (payload->>'averageHR')::int                      AS avg_hr,
    (payload->>'maxHR')::int                          AS max_hr,
    (payload->>'elevationGain')::float8               AS elev_gain_m,
    (payload->>'calories')::float8                    AS calories,
    (payload->>'aerobicTrainingEffect')::float8       AS aerobic_te,
    (payload->>'activityTrainingLoad')::float8        AS training_load
FROM raw.activities;
