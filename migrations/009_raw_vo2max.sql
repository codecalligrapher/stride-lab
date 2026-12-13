CREATE TABLE raw.vo2max (
    calendar_date DATE        PRIMARY KEY,   -- from generic (or cycling) .calendarDate
    payload       JSONB       NOT NULL,      -- {"generic": {...}, "cycling": {...}|null}
    fetched_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
