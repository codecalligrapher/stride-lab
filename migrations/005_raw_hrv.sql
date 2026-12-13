CREATE TABLE raw.hrv (
    calendar_date DATE        PRIMARY KEY,   -- calendarDate (the morning the reading is attributed to)
    payload       JSONB       NOT NULL,      -- one element of "hrvSummaries"
    fetched_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
