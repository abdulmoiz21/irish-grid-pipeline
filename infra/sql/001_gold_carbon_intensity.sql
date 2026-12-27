CREATE TABLE IF NOT EXISTS gold_carbon_intensity (
    window_start_utc   TIMESTAMPTZ PRIMARY KEY,
    window_end_utc     TIMESTAMPTZ NOT NULL,
    forecast_gco2_kwh  INTEGER     NOT NULL,
    actual_gco2_kwh    INTEGER,
    intensity_index    TEXT        NOT NULL,
    fetched_at_utc     TIMESTAMPTZ,
    source_file        TEXT        NOT NULL,
    loaded_at_utc      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_gold_carbon_intensity_window_end
    ON gold_carbon_intensity (window_end_utc);