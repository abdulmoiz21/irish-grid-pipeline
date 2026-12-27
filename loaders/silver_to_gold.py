import os
from datetime import datetime
from pathlib import Path
import psycopg
import pyarrow.parquet as pq


UPSERT_SQL = """
INSERT INTO gold_carbon_intensity (
    window_start_utc,
    window_end_utc,
    forecast_gco2_kwh,
    actual_gco2_kwh,
    intensity_index,
    fetched_at_utc,
    source_file
)
VALUES (
    %(window_start_utc)s,
    %(window_end_utc)s,
    %(forecast_gco2_kwh)s,
    %(actual_gco2_kwh)s,
    %(intensity_index)s,
    %(fetched_at_utc)s,
    %(source_file)s
)
ON CONFLICT (window_start_utc) DO UPDATE SET
    window_end_utc    = EXCLUDED.window_end_utc,
    forecast_gco2_kwh = EXCLUDED.forecast_gco2_kwh,
    actual_gco2_kwh   = COALESCE(EXCLUDED.actual_gco2_kwh, gold_carbon_intensity.actual_gco2_kwh),
    intensity_index   = EXCLUDED.intensity_index,
    fetched_at_utc    = EXCLUDED.fetched_at_utc,
    source_file       = EXCLUDED.source_file,
    loaded_at_utc     = NOW()
WHERE
    EXCLUDED.fetched_at_utc IS NULL
    OR gold_carbon_intensity.fetched_at_utc IS NULL
    OR EXCLUDED.fetched_at_utc >= gold_carbon_intensity.fetched_at_utc;
"""


def parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def load_parquet_rows(silver_dir: Path) -> list[dict]:
    files = sorted(silver_dir.rglob("*.parquet"))
    latest_by_window: dict[str, dict] = {}

    for path in files:
        table = pq.read_table(path)
        for row in table.to_pylist():
            key = row["window_start_utc"]
            fetched = parse_dt(row.get("fetched_at_utc"))
            record = {
                "window_start_utc": parse_dt(row["window_start_utc"]),
                "window_end_utc": parse_dt(row["window_end_utc"]),
                "forecast_gco2_kwh": int(row["forecast_gco2_kwh"]),
                "actual_gco2_kwh": (
                    int(row["actual_gco2_kwh"])
                    if row.get("actual_gco2_kwh") is not None
                    else None
                ),
                "intensity_index": str(row["intensity_index"]),
                "fetched_at_utc": fetched,
                "source_file": str(row["source_file"]),
            }
            existing = latest_by_window.get(key)
            if existing is None:
                latest_by_window[key] = record
                continue
            old_key = (
                existing["fetched_at_utc"] or datetime.min,
                existing["source_file"],
            )
            new_key = (
                record["fetched_at_utc"] or datetime.min,
                record["source_file"],
            )
            if new_key >= old_key:
                latest_by_window[key] = record

    return list(latest_by_window.values())


def main() -> None:
    dsn = os.getenv(
        "DATABASE_URL",
        "postgresql://grid_user:grid_password@localhost:5432/irish_grid",
    )
    silver_dir = Path("data/silver/carbon_intensity")
    rows = load_parquet_rows(silver_dir)

    if not rows:
        print("No Silver Parquet rows found.")
        return

    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.executemany(UPSERT_SQL, rows)
        conn.commit()

    print(f"Upserted {len(rows)} unique rows into gold_carbon_intensity.")


if __name__ == "__main__":
    main()