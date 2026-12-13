CREATE TABLE raw.daily_summary (
    calendar_date DATE        PRIMARY KEY,   -- calendarDate; one row per local day
    payload       JSONB       NOT NULL,      -- one element of the API's "data" array
    fetched_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
