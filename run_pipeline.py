import os
import subprocess
import sys
import psycopg


DEFAULT_DSN = "postgresql://grid_user:grid_password@127.0.0.1:5433/irish_grid"


def run_step(args: list[str]) -> None:
    subprocess.run([sys.executable, *args], check=True)


def validate_gold(dsn: str) -> None:
    sql = """
    SELECT
        COUNT(*) AS total_rows,
        COUNT(*) FILTER (
            WHERE window_start_utc IS NULL
               OR window_end_utc IS NULL
               OR intensity_index IS NULL
        ) AS null_critical
    FROM gold_carbon_intensity;
    """
    with psycopg.connect(dsn) as conn:
        row = conn.execute(sql).fetchone()
    print(f"Gold check -> total_rows={row[0]}, null_critical={row[1]}")


def main() -> None:
    dsn = os.getenv("DATABASE_URL", DEFAULT_DSN)
    run_step(["loaders/silver_to_gold.py"])
    validate_gold(dsn)


if __name__ == "__main__":
    main()