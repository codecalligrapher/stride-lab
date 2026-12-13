CREATE VIEW mart.sleep AS
SELECT
    calendar_date,
    -- Garmin sends epoch milliseconds here, not ISO strings
    to_timestamp((payload->>'sleepStartTimestampGMT')::bigint / 1000.0) AS sleep_start,
    to_timestamp((payload->>'sleepEndTimestampGMT')::bigint   / 1000.0) AS sleep_end,
    (payload->>'sleepTimeSeconds')::int  / 3600.0      AS sleep_h,
    (payload->>'deepSleepSeconds')::int  / 60          AS deep_min,
    (payload->>'lightSleepSeconds')::int / 60          AS light_min,
    (payload->>'remSleepSeconds')::int   / 60          AS rem_min,
    (payload->>'awakeSleepSeconds')::int / 60          AS awake_min,
    (payload->>'napTimeSeconds')::int    / 60          AS nap_min,
    (payload->'sleepScores'->'overall'->>'value')::int AS score,
    payload->'sleepScores'->'overall'->>'qualifierKey' AS score_qualifier,
    (payload->>'avgHeartRate')::float8                 AS avg_hr,
    (payload->>'avgSleepStress')::float8               AS avg_stress,
    (payload->>'averageRespirationValue')::float8      AS avg_resp,
    (payload->>'averageSpO2Value')::float8             AS avg_spo2,
    (payload->'sleepNeed'->>'actual')::int             AS sleep_need_min
FROM raw.sleep;
