import json
import time
from datetime import datetime, timezone
from pathlib import Path
import requests

URL = "https://api.carbonintensity.org.uk/intensity"


def fetch_intensity_with_retry(
    timeout: int = 15,
    max_retries: int = 3,
    backoff_seconds: float = 1.0,
) -> tuple[dict, int]:
    last_error: Exception | None = None

    for attempt in range(1, max_retries + 1):
        try:
            response = requests.get(URL, timeout=timeout)
            if response.status_code >= 500 or response.status_code == 429:
                raise requests.HTTPError(
                    f"Transient HTTP {response.status_code}",
                    response=response,
                )
            response.raise_for_status()
            return response.json(), response.status_code
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            if attempt == max_retries:
                break
            sleep_for = backoff_seconds * (2 ** (attempt - 1))
            print(
                f"Attempt {attempt}/{max_retries} failed ({exc}). "
                f"Retrying in {sleep_for:.1f}s..."
            )
            time.sleep(sleep_for)

    raise RuntimeError(f"Failed to fetch intensity after {max_retries} attempts") from last_error


def build_bronze_envelope(payload: dict, http_status: int, fetched_at: datetime) -> dict:
    return {
        "metadata": {
            "source": "carbon_intensity_api",
            "source_url": URL,
            "fetched_at_utc": fetched_at.isoformat(),
            "http_status": http_status,
            "schema_version": 1,
        },
        "payload": payload,
    }


def save_bronze_json(envelope: dict, base_dir: Path = Path("data/bronze")) -> Path:
    fetched_at = datetime.fromisoformat(envelope["metadata"]["fetched_at_utc"])
    partition_dir = (
        base_dir
        / "carbon_intensity"
        / f"year={fetched_at:%Y}"
        / f"month={fetched_at:%m}"
        / f"day={fetched_at:%d}"
    )
    partition_dir.mkdir(parents=True, exist_ok=True)

    filename = f"intensity_{fetched_at:%Y%m%dT%H%M%SZ}.json"
    out_path = partition_dir / filename
    out_path.write_text(json.dumps(envelope, indent=2), encoding="utf-8")
    return out_path


def main() -> None:
    fetched_at = datetime.now(timezone.utc)
    payload, status_code = fetch_intensity_with_retry()
    envelope = build_bronze_envelope(payload, status_code, fetched_at)
    saved_path = save_bronze_json(envelope)
    print(f"Saved Bronze envelope (HTTP {status_code}) -> {saved_path}")


if __name__ == "__main__":
    main()