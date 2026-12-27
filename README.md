# Irish Grid Carbon Intensity Pipeline

A local-first, idempotent Bronze-to-Gold data pipeline for Irish grid Carbon Intensity data, backed by PostgreSQL 16 and automated on Windows via Task Scheduler.

## Architecture

- **Bronze:** Raw JSON source files stored locally under `data/` (gitignored).
- **Gold:** PostgreSQL 16 (`alpine`) table `gold_carbon_intensity` using `window_start_utc` as the primary key for idempotent upserts.
- **Validation:** Automated Pytest suite (`tests/test_gold_quality.py`) verifying no null critical fields and non-negative intensity values.
- **Orchestration:** Windows Task Scheduler executes `scripts/run_scheduled.ps1` every 30 minutes, appending output to `logs/pipeline.log` (gitignored).

## Prerequisites

- Python 3.13+ with a local virtual environment (`.venv`)
- Docker Desktop (for PostgreSQL 16 on port `5433`)
- Windows Task Scheduler (for automated local runs)

## Setup & Usage

1. **Activate virtual environment & install dependencies**
   ```powershell
   .\.venv\Scripts\Activate.ps1
   pip install pytest