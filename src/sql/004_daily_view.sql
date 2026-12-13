CREATE VIEW mart.daily AS
SELECT
    calendar_date,
    (payload->'movement'->'steps'->>'value')::int         AS steps,
    (payload->'movement'->'steps'->>'goal')::int          AS steps_goal,
    (payload->'heartRate'->>'restingValue')::int          AS resting_hr,
    (payload->'calories'->>'burnedTotal')::int            AS kcal_total,
    (payload->'calories'->>'burnedActive')::int           AS kcal_active,
    (payload->'intensityMinutes'->>'moderate')::int
      + 2 * (payload->'intensityMinutes'->>'vigorous')::int AS intensity_min,  -- Garmin counts vigorous x2
    (payload->'stress'->>'avgLevel')::int                 AS stress_avg,
    payload->'stress'->>'qualifier'                       AS stress_qualifier,
    (payload->'bodyBattery'->>'minValue')::int            AS body_battery_min,
    (payload->'bodyBattery'->>'maxValue')::int            AS body_battery_max,
    (payload->'respiration'->>'avgValue')::int            AS resp_avg,
    (payload->'pulseOx'->>'avgValue')::int                AS spo2_avg,
    (payload->'wellnessChronology'->>'totalDurationInMillis')::bigint = 86400000 AS is_complete_day
FROM raw.daily_summary;
