import csv
import json
import logging
from pathlib import Path
from typing import List, Dict

from .fetch_records import fetch_records, DataLakeUnavailable, load_settings
from .detect_schema_changes import load_previous_schema, save_schema, compare_schemas

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)


def _raw_data_path() -> Path:
    settings = load_settings()
    return Path(settings["raw_data_path"])


def append_records_to_csv(records: List[Dict]) -> None:
    if not records:
        logging.info("No records to append")
        return

    path = _raw_data_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = list(records[0].keys())
    file_exists = path.exists()

    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerows(records)

    logging.info(f"Appended {len(records)} records to {path}")


def run_once():
    try:
        records, schema, latency = fetch_records()
    except DataLakeUnavailable:
        # 🔥 IMPORTANT: later we will increment `datalake_unavailable`
        # Prometheus metric from the ML/exporter side.
        logging.warning("Datalake unavailable – this should trigger an alert later")
        return

    # Schema change detection
    prev_schema = load_previous_schema()
    added, removed = compare_schemas(prev_schema, schema)

    if added:
        logging.warning(f"Features ADDED: {added}")
        # later: increment `feature_added` metric
    if removed:
        logging.warning(f"Features REMOVED: {removed}")
        # later: increment `feature_removed` metric

    # Save latest schema for next run
    save_schema(schema)

    # Save data for model training
    append_records_to_csv(records)

    # Later we will also:
    # - update `records_processed_total`
    # - update `response_delay_seconds` histogram


if __name__ == "__main__":
    run_once()
