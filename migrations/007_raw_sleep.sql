CREATE TABLE raw.sleep (
    calendar_date DATE        PRIMARY KEY,   -- calendarDate = the day you woke up
    payload       JSONB       NOT NULL,
    fetched_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
