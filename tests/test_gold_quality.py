import os
import psycopg

DSN = os.getenv(
    "DATABASE_URL",
    "postgresql://grid_user:grid_password@127.0.0.1:5433/irish_grid",
)


def test_gold_has_rows_and_no_critical_nulls():
    sql = """
    SELECT
        COUNT(*) AS total_rows,
        COUNT(*) FILTER (
            WHERE window_start_utc IS NULL
               OR window_end_utc IS NULL
               OR intensity_index IS NULL
        ) AS null_critical,
        COUNT(*) FILTER (WHERE window_end_utc <= window_start_utc) AS invalid_windows
    FROM gold_carbon_intensity;
    """
    with psycopg.connect(DSN) as conn:
        total_rows, null_critical, invalid_windows = conn.execute(sql).fetchone()

    assert total_rows >= 1
    assert null_critical == 0
    assert invalid_windows == 0
    