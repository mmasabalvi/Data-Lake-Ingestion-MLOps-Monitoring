from pathlib import Path
import json
import time
from typing import List, Optional

import joblib
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel
from prometheus_client import (
    Counter,
    Gauge,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST,
)

# --------------------------------------------------
# Paths
# --------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = PROJECT_ROOT / "model" / "model.pkl"
METRICS_JSON_PATH = PROJECT_ROOT / "model" / "metrics.json"

# --------------------------------------------------
# Prometheus metrics
# --------------------------------------------------
MODEL_ACCURACY = Gauge("model_accuracy", "Accuracy of the current deployed model")

RECORDS_PROCESSED_TOTAL = Counter(
    "records_processed_total", "Total number of records processed by /predict"
)

RETRAIN_COUNT_TOTAL = Counter(
    "retrain_count_total", "Total number of times the model was retrained"
)

DISTRIBUTION_DRIFT_DETECTED = Counter(
    "distribution_drift_detected", "Number of times distribution drift was detected"
)

FEATURE_ADDED = Counter(
    "feature_added", "Number of times a new feature was added in datalake schema"
)

FEATURE_REMOVED = Counter(
    "feature_removed", "Number of times a feature was removed from datalake schema"
)

DATALAKE_UNAVAILABLE = Counter(
    "datalake_unavailable", "Number of times datalake returned 503 or was unreachable"
)

RESPONSE_DELAY_SECONDS = Histogram(
    "response_delay_seconds",
    "Latency of /predict responses in seconds",
    buckets=(0.01, 0.05, 0.1, 0.2, 0.5, 1, 2, 5),
)

# --------------------------------------------------
# FastAPI app
# --------------------------------------------------
app = FastAPI(title="ML Model API with Prometheus Exporter")

model = None  # will be loaded at startup
n_features_expected: Optional[int] = None


class PredictRequest(BaseModel):
    # Either a single sample:
    #   {"features": [x1, x2, ...]}
    # or multiple samples:
    #   {"instances": [[...], [...]]}
    features: Optional[List[float]] = None
    instances: Optional[List[List[float]]] = None


class PredictResponse(BaseModel):
    predictions: List
    n_samples: int


# --------------------------------------------------
# Helper functions
# --------------------------------------------------
def _load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model file not found: {MODEL_PATH}")
    return joblib.load(MODEL_PATH)


def _load_metrics_accuracy() -> Optional[float]:
    if not METRICS_JSON_PATH.exists():
        return None
    try:
        with open(METRICS_JSON_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return float(data.get("accuracy"))
    except Exception:
        return None


def _prepare_input(body: PredictRequest) -> np.ndarray:
    if body.instances is not None:
        arr = np.array(body.instances, dtype=float)
    elif body.features is not None:
        arr = np.array([body.features], dtype=float)
    else:
        raise ValueError("Either 'features' or 'instances' must be provided")

    if n_features_expected is not None and arr.shape[1] != n_features_expected:
        raise ValueError(
            f"Expected {n_features_expected} features, got {arr.shape[1]}"
        )

    return arr


# --------------------------------------------------
# FastAPI lifecycle
# --------------------------------------------------
@app.on_event("startup")
def on_startup():
    global model, n_features_expected

    # Load model
    model_ = _load_model()
    model = model_

    # Infer expected feature count from model or from training data shape if needed
    try:
        if hasattr(model, "n_features_in_"):
            n_features = int(model.n_features_in_)
        else:
            n_features = None
    except Exception:
        n_features = None
    n_features_expected = n_features

    # Set model_accuracy gauge from training metrics if available
    acc = _load_metrics_accuracy()
    if acc is not None:
        MODEL_ACCURACY.set(acc)

    # NOTE: RETRAIN_COUNT_TOTAL etc. will be updated later when we wire retraining
    print("✅ Model API started")
    print(f"   Model path: {MODEL_PATH}")
    print(f"   Metrics path: {METRICS_JSON_PATH}")
    print(f"   n_features_expected: {n_features_expected}")


# --------------------------------------------------
# Routes
# --------------------------------------------------
@app.get("/")
def root():
    return {"status": "ok", "message": "ML model API is running"}


@app.post("/predict", response_model=PredictResponse)
def predict(body: PredictRequest):
    if model is None:
        raise HTTPException(status_code=500, detail="Model not loaded")

    start = time.time()
    try:
        X = _prepare_input(body)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    preds = model.predict(X)
    elapsed = time.time() - start

    # Update metrics
    RECORDS_PROCESSED_TOTAL.inc(len(X))
    RESPONSE_DELAY_SECONDS.observe(elapsed)

    # Convert numpy types to plain Python
    preds_list = [p.item() if hasattr(p, "item") else p for p in preds]

    return PredictResponse(predictions=preds_list, n_samples=len(preds_list))


@app.get("/metrics")
def metrics():
    # Expose Prometheus metrics
    data = generate_latest()
    return Response(content=data, media_type=CONTENT_TYPE_LATEST)
