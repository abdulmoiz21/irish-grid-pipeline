import json
from datetime import datetime, timezone
from pathlib import Path
import requests

URL = "https://api.carbonintensity.org.uk/intensity"


def fetch_intensity(timeout: int = 15) -> dict:
    response = requests.get(URL, timeout=timeout)
    response.raise_for_status()
    return response.json()


def save_bronze_json(payload: dict, base_dir: Path = Path("data/bronze")) -> Path:
    now = datetime.now(timezone.utc)
    partition_dir = (
        base_dir
        / "carbon_intensity"
        / f"year={now:%Y}"
        / f"month={now:%m}"
        / f"day={now:%d}"
    )
    partition_dir.mkdir(parents=True, exist_ok=True)

    filename = f"intensity_{now:%Y%m%dT%H%M%SZ}.json"
    out_path = partition_dir / filename
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out_path


def main() -> None:
    payload = fetch_intensity()
    saved_path = save_bronze_json(payload)
    print(f"Saved Bronze JSON -> {saved_path}")


if __name__ == "__main__":
    main()