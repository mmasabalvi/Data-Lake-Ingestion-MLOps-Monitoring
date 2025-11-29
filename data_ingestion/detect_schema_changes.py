import json
from pathlib import Path
from typing import Dict, Tuple, List

from .fetch_records import load_settings


def _schema_state_path() -> Path:
    settings = load_settings()
    return Path(settings["schema_state_path"])


def load_previous_schema() -> Dict:
    path = _schema_state_path()
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_schema(schema: Dict) -> None:
    path = _schema_state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2)


def compare_schemas(old: Dict, new: Dict) -> Tuple[List[str], List[str]]:
    """
    Returns (added_features, removed_features)
    Based on top-level keys of the schema dict.
    """
    old_keys = set(old.keys())
    new_keys = set(new.keys())
    added = sorted(new_keys - old_keys)
    removed = sorted(old_keys - new_keys)
    return added, removed


if __name__ == "__main__":
    # Small manual test
    prev = load_previous_schema()
    print("Previous schema keys:", list(prev.keys()))
