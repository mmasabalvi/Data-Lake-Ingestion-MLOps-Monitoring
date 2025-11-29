import json
import time
import logging
from pathlib import Path
from typing import Dict, List, Tuple, Any

import requests

# Basic logging config
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)


def load_settings():
    settings_path = Path(__file__).parents[1] / "config" / "settings.json"
    with open(settings_path, "r", encoding="utf-8") as f:
        return json.load(f)


class DataLakeUnavailable(Exception):
    """Raised when the datalake returns 503 Service Unavailable or is unreachable."""


def _infer_schema_from_records(records: List[Dict[str, Any]]) -> Dict[str, str]:
    """
    Very simple schema inference:
    - use keys from the first record
    - store value types as strings (e.g. 'int', 'float', 'str')
    """
    if not records:
        return {}

    first = records[0]
    schema = {k: type(v).__name__ for k, v in first.items()}
    return schema


def fetch_records() -> Tuple[List[Dict[str, Any]], Dict[str, str], float]:
    """
    Call the datalake /records endpoint.

    Returns:
        records: list of dicts
        schema: inferred or returned schema dict
        latency_seconds: float

    Raises:
        DataLakeUnavailable: on HTTP 503 or network failure
    """
    settings = load_settings()
    url = settings["datalake_url"]
    timeout = settings.get("request_timeout_seconds", 5)

    logging.info(f"Requesting batch from datalake: {url}")

    start = time.time()
    try:
        resp = requests.get(url, timeout=timeout)
    except requests.RequestException as e:
        logging.error(f"Request to datalake failed: {e}")
        raise DataLakeUnavailable("Network error talking to datalake") from e

    latency = time.time() - start

    if resp.status_code == 503:
        logging.warning("Datalake returned 503 Service Unavailable")
        raise DataLakeUnavailable("Datalake returned 503")

    if resp.status_code != 200:
        logging.error(f"Datalake returned unexpected status {resp.status_code}")
        resp.raise_for_status()

    payload = resp.json()

    # ---- Handle both possible formats: list or dict ----
    if isinstance(payload, list):
        # Case 1: datalake returns plain list of records
        records = payload
        schema = _infer_schema_from_records(records)
    elif isinstance(payload, dict):
        # Case 2: datalake returns {"records": [...], "schema": {...}}
        records = payload.get("records", [])
        schema = payload.get("schema") or _infer_schema_from_records(records)
    else:
        logging.error(f"Unexpected payload type from datalake: {type(payload)}")
        raise ValueError("Unexpected payload format from datalake")

    logging.info(
        f"Fetched {len(records)} records in {latency:.3f}s "
        f"with {len(schema)} schema fields"
    )

    # Debug once if you want to inspect:
    # logging.debug(f"First record: {records[0] if records else None}")

    return records, schema, latency


if __name__ == "__main__":
    try:
        recs, sch, lat = fetch_records()
        print(f"OK: got {len(recs)} records, latency={lat:.3f}s")
        print("Schema:", sch)
    except DataLakeUnavailable as e:
        print(f"Data lake unavailable: {e}")
