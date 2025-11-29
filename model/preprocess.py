import csv
import json
from pathlib import Path
from typing import List, Tuple, Any

import numpy as np


def _project_root() -> Path:
    # .../prometheus-grafana-lab-mmasabalvi
    return Path(__file__).parents[1]


def get_raw_data_path() -> Path:
    return _project_root() / "data_ingestion" / "data" / "raw_records.csv"


def parse_features(value: str) -> List[float]:
    """
    Parse the 'features' column from CSV into list[float].

    Handles:
    - JSON-like: "[0.1, 0.2, 0.3]"
    - Comma-separated: "0.1,0.2,0.3"
    """
    value = value.strip()
    # Try JSON list first
    try:
        parsed = json.loads(value)
        if isinstance(parsed, list):
            return [float(x) for x in parsed]
    except Exception:
        pass

    # Fallback: split on comma
    parts = [p for p in value.replace(" ", "").split(",") if p]
    return [float(p) for p in parts]


def load_dataset(csv_path: Path | None = None) -> Tuple[np.ndarray, np.ndarray]:
    """
    Load data from raw_records.csv into X (features), y (labels).
    """
    if csv_path is None:
        csv_path = get_raw_data_path()

    if not csv_path.exists():
        raise FileNotFoundError(f"Raw data CSV not found: {csv_path}")

    X: list[list[float]] = []
    y: list[Any] = []

    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if "features" not in reader.fieldnames or "label" not in reader.fieldnames:
            raise ValueError(
                f"CSV must contain 'features' and 'label' columns. Got: {reader.fieldnames}"
            )

        for row in reader:
            feats = parse_features(row["features"])
            try:
                label = int(row["label"])
            except ValueError:
                label = row["label"]

            X.append(feats)
            y.append(label)

    X_arr = np.array(X, dtype=float)
    y_arr = np.array(y)
    return X_arr, y_arr


if __name__ == "__main__":
    X, y = load_dataset()
    print("X shape:", X.shape)
    print("y shape:", y.shape)
    print("First row X:", X[0])
    print("First label:", y[0])
