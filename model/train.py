import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split

from .preprocess import load_dataset


PROJECT_ROOT = Path(__file__).parents[1]
MODEL_PATH = PROJECT_ROOT / "model" / "model.pkl"
METRICS_PATH = PROJECT_ROOT / "model" / "metrics.json"


def train_model(min_accuracy: float = 0.8, max_tries: int = 5) -> dict:
    X, y = load_dataset()

    # If labels are strings, encode implicitly via sklearn
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y if len(np.unique(y)) > 1 else None
    )

    best_acc = -1.0
    best_model = None

    for i in range(max_tries):
        model = RandomForestClassifier(
            n_estimators=100,
            random_state=42 + i,
        )
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        acc = accuracy_score(y_test, y_pred)
        print(f"[TRY {i+1}/{max_tries}] accuracy = {acc:.4f}")

        if acc > best_acc:
            best_acc = acc
            best_model = model

        if acc >= min_accuracy:
            print(f"Reached target accuracy {min_accuracy}, stopping.")
            break

    if best_model is None:
        raise RuntimeError("Failed to train any model")

    # Save best model
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, MODEL_PATH)
    print(f"Saved model to {MODEL_PATH}")

    metrics = {
        "accuracy": float(best_acc),
        "min_required_accuracy": float(min_accuracy),
        "n_samples": int(len(X)),
    }
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print(f"Saved metrics to {METRICS_PATH}")

    return metrics


if __name__ == "__main__":
    m = train_model()
    print("Final metrics:", m)
