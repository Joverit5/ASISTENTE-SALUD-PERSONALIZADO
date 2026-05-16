import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List

import joblib
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    log_loss,
    mean_squared_error,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.preprocessing import LabelEncoder


@dataclass
class Metrics:
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    log_loss: float
    mse: float
    kfold_accuracy_mean: float
    kfold_accuracy_std: float


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="ml/outputs/processed/har_inertial_processed.npz")
    parser.add_argument("--output-dir", default="ml/outputs/metrics")
    parser.add_argument("--model-path", default="models/har_inertial_model.pkl")
    parser.add_argument("--scaler-path", default="models/har_inertial_scaler.pkl")
    args = parser.parse_args()

    data = np.load(args.data, allow_pickle=True)
    x_train = data["x_train"]
    y_train = data["y_train"]
    x_test = data["x_test"]
    y_test = data["y_test"]
    feature_names = data["feature_names"].tolist()
    window_size = int(data["window_size"])
    window_step = int(data["window_step"])

    label_encoder = LabelEncoder()
    y_train_enc = label_encoder.fit_transform(y_train)
    y_test_enc = label_encoder.transform(y_test)

    model = ExtraTreesClassifier(
        n_estimators=400,
        random_state=42,
        n_jobs=-1,
        max_features="sqrt",
    )
    model.fit(x_train, y_train_enc)

    y_pred = model.predict(x_test)
    y_proba = model.predict_proba(x_test)

    metrics = Metrics(
        accuracy=float(accuracy_score(y_test_enc, y_pred)),
        precision=float(precision_score(y_test_enc, y_pred, average="weighted")),
        recall=float(recall_score(y_test_enc, y_pred, average="weighted")),
        f1_score=float(f1_score(y_test_enc, y_pred, average="weighted")),
        log_loss=float(log_loss(y_test_enc, y_proba)),
        mse=float(mean_squared_error(y_test_enc, y_pred)),
        kfold_accuracy_mean=0.0,
        kfold_accuracy_std=0.0,
    )

    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    kfold_scores = cross_val_score(model, x_train, y_train_enc, cv=skf, scoring="accuracy")
    metrics.kfold_accuracy_mean = float(kfold_scores.mean())
    metrics.kfold_accuracy_std = float(kfold_scores.std())

    report = classification_report(y_test_enc, y_pred, output_dict=True)
    confusion = confusion_matrix(y_test_enc, y_pred)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "har_inertial_metrics.json").write_text(json.dumps(asdict(metrics), indent=2))
    (output_dir / "har_inertial_classification_report.json").write_text(json.dumps(report, indent=2))
    np.savetxt(output_dir / "har_inertial_confusion_matrix.csv", confusion, delimiter=",")

    scaler = None
    scaler_path = Path(args.scaler_path)
    if scaler_path.exists():
        scaler = joblib.load(scaler_path)

    joblib.dump(
        {
            "model": model,
            "labels": label_encoder,
            "scaler": scaler,
            "feature_names": feature_names,
            "window_size": window_size,
            "window_step": window_step,
        },
        args.model_path,
    )

    print("Training complete")
    print(json.dumps(asdict(metrics), indent=2))


if __name__ == "__main__":
    main()
