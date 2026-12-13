CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE raw.activities (
    activity_id  BIGINT      PRIMARY KEY,                      -- activityId
    start_time   TIMESTAMPTZ NOT NULL,                         -- startTimeGMT
    payload      JSONB       NOT NULL,                         -- full Garmin object, untouched
    fetched_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- high-water mark for incremental pulls: SELECT max(start_time) FROM raw.activities
CREATE INDEX activities_start_time_idx ON raw.activities (start_time);
