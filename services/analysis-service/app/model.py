import os
from dataclasses import dataclass
from typing import Any, List

import joblib
import numpy as np

MODEL_PATH = os.getenv("MODEL_PATH", "")


def axis_features(values: np.ndarray) -> List[float]:
    return [
        float(values.mean()),
        float(values.std()),
        float(values.min()),
        float(values.max()),
        float(np.mean(values ** 2)),
    ]


def build_feature_vector(window: np.ndarray) -> List[float]:
    win = np.asarray(window, dtype=float)
    if win.ndim != 2 or win.shape[1] != 6:
        raise ValueError("Window must have shape (n_samples, 6)")
    acc_x = win[:, 0]
    acc_y = win[:, 1]
    acc_z = win[:, 2]
    gyro_x = win[:, 3]
    gyro_y = win[:, 4]
    gyro_z = win[:, 5]
    acc_mag = np.sqrt(acc_x ** 2 + acc_y ** 2 + acc_z ** 2)
    gyro_mag = np.sqrt(gyro_x ** 2 + gyro_y ** 2 + gyro_z ** 2)
    return (
        axis_features(acc_x)
        + axis_features(acc_y)
        + axis_features(acc_z)
        + axis_features(gyro_x)
        + axis_features(gyro_y)
        + axis_features(gyro_z)
        + axis_features(acc_mag)
        + axis_features(gyro_mag)
    )


@dataclass
class ModelBundle:
    model: Any
    labels: Any
    scaler: Any
    feature_names: List[str]
    window_size: int
    window_step: int


class ActivityModel:
    def __init__(self) -> None:
        self.bundle: ModelBundle | None = None

    def load(self) -> None:
        if MODEL_PATH and os.path.exists(MODEL_PATH):
            payload = joblib.load(MODEL_PATH)
            self.bundle = ModelBundle(
                model=payload.get("model"),
                labels=payload.get("labels"),
                scaler=payload.get("scaler"),
                feature_names=list(payload.get("feature_names", [])),
                window_size=int(payload.get("window_size", 32)),
                window_step=int(payload.get("window_step", 32)),
            )
            return
        self.bundle = None

    @property
    def window_size(self) -> int:
        if self.bundle:
            return self.bundle.window_size
        return 32

    def predict_from_window(self, window: np.ndarray) -> str:
        if not self.bundle:
            self.load()
        if not self.bundle:
            return "collecting"

        features = np.array(build_feature_vector(window)).reshape(1, -1)
        if self.bundle.scaler:
            features = self.bundle.scaler.transform(features)
        pred = self.bundle.model.predict(features)[0]
        return str(self.bundle.labels.inverse_transform([pred])[0])


def compute_risk(hr: float, hrv: float) -> float:
    hr_score = max(0.0, min((hr - 60.0) / 80.0, 1.0))
    hrv_score = max(0.0, min((40.0 - hrv) / 40.0, 1.0))
    risk = 0.5 * hr_score + 0.5 * hrv_score
    return round(min(max(risk, 0.0), 1.0), 3)
