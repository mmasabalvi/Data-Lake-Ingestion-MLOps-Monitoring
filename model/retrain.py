from .train import train_model


def retrain():
    """
    Called when accuracy drops < threshold or drift detected.
    For now, just re-runs train_model().
    """
    metrics = train_model()
    # Later: also bump retrain_count_total metric from exporter
    return metrics


if __name__ == "__main__":
    print("Retraining model...")
    m = retrain()
    print("Done. New metrics:", m)
