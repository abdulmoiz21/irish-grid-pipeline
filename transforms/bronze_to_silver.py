import json
from datetime import datetime, timezone
from pathlib import Path
import pyarrow as pa
import pyarrow.parquet as pq


def parse_iso_utc(value: str | None) -> datetime | None:
    if not value:
        return None
    normalized = value.replace("Z", "+00:00")
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def extract_records(envelope: dict, source_file: str) -> tuple[list[dict], list[dict]]:
    valid_rows: list[dict] = []
    quarantine_rows: list[dict] = []

    meta = envelope.get("metadata", {})
    fetched_at = parse_iso_utc(meta.get("fetched_at_utc"))
    payload = envelope["payload"] if "payload" in envelope else envelope
    items = payload.get("data", []) if isinstance(payload, dict) else []

    if not isinstance(items, list) or not items:
        quarantine_rows.append(
            {
                "source_file": source_file,
                "reason": "missing_or_empty_payload_data",
                "raw_envelope": json.dumps(envelope),
            }
        )
        return valid_rows, quarantine_rows

    for idx, item in enumerate(items):
        from_dt = parse_iso_utc(item.get("from"))
        to_dt = parse_iso_utc(item.get("to"))
        intensity = item.get("intensity", {}) if isinstance(item, dict) else {}

        forecast = intensity.get("forecast")
        actual = intensity.get("actual")
        index_label = intensity.get("index")

        if from_dt is None or to_dt is None or forecast is None or not index_label:
            quarantine_rows.append(
                {
                    "source_file": source_file,
                    "record_index": idx,
                    "reason": "missing_required_fields",
                    "raw_record": json.dumps(item),
                }
            )
            continue

        valid_rows.append(
            {
                "window_start_utc": from_dt.isoformat(),
                "window_end_utc": to_dt.isoformat(),
                "forecast_gco2_kwh": int(forecast),
                "actual_gco2_kwh": int(actual) if actual is not None else None,
                "intensity_index": str(index_label),
                "fetched_at_utc": fetched_at.isoformat() if fetched_at else None,
                "source_file": source_file,
            }
        )

    return valid_rows, quarantine_rows


def deduplicate_rows(rows: list[dict]) -> list[dict]:
    latest_by_window: dict[str, dict] = {}

    for row in rows:
        key = row["window_start_utc"]
        current = latest_by_window.get(key)

        if current is None:
            latest_by_window[key] = row
            continue

        new_key = (row.get("fetched_at_utc") or "", row.get("source_file") or "")
        old_key = (current.get("fetched_at_utc") or "", current.get("source_file") or "")

        if new_key >= old_key:
            latest_by_window[key] = row

    return sorted(latest_by_window.values(), key=lambda r: r["window_start_utc"])


def write_silver_parquet(rows: list[dict], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(rows)
    pq.write_table(table, out_path)


def write_quarantine_jsonl(rows: list[dict], out_path: Path) -> None:
    if not rows:
        return
    out_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(r) for r in rows]
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    bronze_root = Path("data/bronze/carbon_intensity")
    bronze_files = sorted(bronze_root.rglob("*.json"))

    if not bronze_files:
        print("No Bronze JSON files found.")
        return

    all_valid: list[dict] = []
    all_quarantine: list[dict] = []

    for path in bronze_files:
        envelope = json.loads(path.read_text(encoding="utf-8"))
        valid, bad = extract_records(envelope, str(path))
        all_valid.extend(valid)
        all_quarantine.extend(bad)

    run_tag = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    if all_valid:
        deduped_valid = deduplicate_rows(all_valid)
        silver_path = Path(f"data/silver/carbon_intensity/intensity_{run_tag}.parquet")
        write_silver_parquet(deduped_valid, silver_path)
        print(
            f"Silver rows: {len(deduped_valid)} "
            f"(dropped {len(all_valid) - len(deduped_valid)} duplicates) -> {silver_path}"
        )

    if all_quarantine:
        q_path = Path(f"data/quarantine/carbon_intensity/bad_{run_tag}.jsonl")
        write_quarantine_jsonl(all_quarantine, q_path)
        print(f"Quarantined rows: {len(all_quarantine)} -> {q_path}")


if __name__ == "__main__":
    main()