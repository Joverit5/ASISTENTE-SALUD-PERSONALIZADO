import argparse
import json
import tarfile
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from scipy.stats import f_oneway
from sklearn.preprocessing import StandardScaler


@dataclass
class EdaSummary:
    total_train: int
    total_test: int
    total_features: int
    removed_zero_variance: int
    missing_values: int
    class_distribution: Dict[str, int]
    window_size: int
    window_step: int


def ensure_extracted(zip_path: Path, extract_dir: Path) -> Path:
    expected_file = extract_dir / "UCI HAR Dataset" / "features.txt"
    if expected_file.exists():
        return extract_dir

    extract_dir.mkdir(parents=True, exist_ok=True)
    if zip_path.suffix == ".zip":
        with zipfile.ZipFile(zip_path, "r") as archive:
            archive.extractall(extract_dir)
    elif zip_path.suffix in {".gz", ".tar"}:
        with tarfile.open(zip_path, "r:*") as archive:
            archive.extractall(extract_dir)
    else:
        raise ValueError("Unsupported dataset archive")

    nested_zip = extract_dir / "UCI HAR Dataset.zip"
    if nested_zip.exists() and not expected_file.exists():
        with zipfile.ZipFile(nested_zip, "r") as archive:
            archive.extractall(extract_dir)

    return extract_dir


def load_labels(dataset_dir: Path, split: str) -> pd.Series:
    labels = pd.read_csv(dataset_dir / split / f"y_{split}.txt", sep=r"\s+", header=None)
    label_map = pd.read_csv(
        dataset_dir / "activity_labels.txt",
        sep=r"\s+",
        header=None,
        names=["id", "label"],
    )
    label_dict = dict(zip(label_map["id"], label_map["label"]))
    return labels[0].map(label_dict)


def load_inertial_signals(dataset_dir: Path, split: str) -> Dict[str, np.ndarray]:
    signal_dir = dataset_dir / split / "Inertial Signals"

    def read_signal(name: str) -> np.ndarray:
        return pd.read_csv(signal_dir / f"{name}_{split}.txt", sep=r"\s+", header=None).to_numpy()

    return {
        "acc_x": read_signal("body_acc_x"),
        "acc_y": read_signal("body_acc_y"),
        "acc_z": read_signal("body_acc_z"),
        "gyro_x": read_signal("body_gyro_x"),
        "gyro_y": read_signal("body_gyro_y"),
        "gyro_z": read_signal("body_gyro_z"),
    }


def axis_features(values: np.ndarray) -> List[float]:
    return [
        float(values.mean()),
        float(values.std()),
        float(values.min()),
        float(values.max()),
        float(np.mean(values ** 2)),
    ]


def build_feature_matrix(
    signals: Dict[str, np.ndarray],
    labels: pd.Series,
    window_size: int,
    window_step: int,
) -> Tuple[np.ndarray, np.ndarray]:
    acc_x = signals["acc_x"]
    acc_y = signals["acc_y"]
    acc_z = signals["acc_z"]
    gyro_x = signals["gyro_x"]
    gyro_y = signals["gyro_y"]
    gyro_z = signals["gyro_z"]

    rows: List[List[float]] = []
    y_out: List[str] = []

    for idx in range(acc_x.shape[0]):
        seq_len = acc_x.shape[1]
        for start in range(0, seq_len - window_size + 1, window_step):
            end = start + window_size
            win_acc_x = acc_x[idx, start:end]
            win_acc_y = acc_y[idx, start:end]
            win_acc_z = acc_z[idx, start:end]
            win_gyro_x = gyro_x[idx, start:end]
            win_gyro_y = gyro_y[idx, start:end]
            win_gyro_z = gyro_z[idx, start:end]
            acc_mag = np.sqrt(win_acc_x ** 2 + win_acc_y ** 2 + win_acc_z ** 2)
            gyro_mag = np.sqrt(win_gyro_x ** 2 + win_gyro_y ** 2 + win_gyro_z ** 2)

            features = (
                axis_features(win_acc_x)
                + axis_features(win_acc_y)
                + axis_features(win_acc_z)
                + axis_features(win_gyro_x)
                + axis_features(win_gyro_y)
                + axis_features(win_gyro_z)
                + axis_features(acc_mag)
                + axis_features(gyro_mag)
            )
            rows.append(features)
            y_out.append(str(labels.iloc[idx]))

    return np.array(rows, dtype=float), np.array(y_out)


def feature_names() -> List[str]:
    names = []
    axes = ["acc_x", "acc_y", "acc_z", "gyro_x", "gyro_y", "gyro_z", "acc_mag", "gyro_mag"]
    stats = ["mean", "std", "min", "max", "energy"]
    for axis in axes:
        for stat in stats:
            names.append(f"{axis}_{stat}")
    return names


def run_anova(x: pd.DataFrame, y: pd.Series, top_n: int) -> pd.DataFrame:
    variances = x.var(axis=0).sort_values(ascending=False)
    top_features = variances.head(top_n).index.tolist()

    rows: List[Dict[str, float]] = []
    for feature in top_features:
        groups = [x.loc[y == label, feature].values for label in y.unique()]
        f_stat, p_value = f_oneway(*groups)
        rows.append({"feature": feature, "f_stat": float(f_stat), "p_value": float(p_value)})

    return pd.DataFrame(rows).sort_values("p_value")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dataset-zip",
        default="datasets/human+activity+recognition+using+smartphones.zip",
    )
    parser.add_argument("--extract-dir", default="datasets/har_raw")
    parser.add_argument("--output-dir", default="ml/outputs")
    parser.add_argument("--anova-top", type=int, default=20)
    parser.add_argument("--window-size", type=int, default=64)
    parser.add_argument("--window-step", type=int, default=32)
    args = parser.parse_args()

    zip_path = Path(args.dataset_zip)
    extract_dir = Path(args.extract_dir)
    output_dir = Path(args.output_dir)

    ensure_extracted(zip_path, extract_dir)
    dataset_dir = extract_dir / "UCI HAR Dataset"

    train_labels = load_labels(dataset_dir, "train")
    test_labels = load_labels(dataset_dir, "test")

    train_signals = load_inertial_signals(dataset_dir, "train")
    test_signals = load_inertial_signals(dataset_dir, "test")

    x_train_raw, y_train = build_feature_matrix(
        train_signals, train_labels, args.window_size, args.window_step
    )
    x_test_raw, y_test = build_feature_matrix(
        test_signals, test_labels, args.window_size, args.window_step
    )

    missing_values = int(np.isnan(x_train_raw).sum() + np.isnan(x_test_raw).sum())

    scaler = StandardScaler()
    x_train = scaler.fit_transform(x_train_raw)
    x_test = scaler.transform(x_test_raw)

    processed_dir = output_dir / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        processed_dir / "har_inertial_processed.npz",
        x_train=x_train,
        y_train=y_train,
        x_test=x_test,
        y_test=y_test,
        feature_names=np.array(feature_names()),
        window_size=np.array(args.window_size),
        window_step=np.array(args.window_step),
    )

    models_dir = Path("models")
    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(scaler, models_dir / "har_inertial_scaler.pkl")

    class_counts = pd.Series(y_train).value_counts().sort_index()
    summary = EdaSummary(
        total_train=int(len(x_train)),
        total_test=int(len(x_test)),
        total_features=int(x_train.shape[1]),
        removed_zero_variance=0,
        missing_values=missing_values,
        class_distribution=class_counts.to_dict(),
        window_size=int(args.window_size),
        window_step=int(args.window_step),
    )

    df_train = pd.DataFrame(x_train, columns=feature_names())
    anova_df = run_anova(df_train, pd.Series(y_train), top_n=args.anova_top)
    variances = df_train.var(axis=0).sort_values(ascending=False)

    reports_dir = output_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "eda_summary_inertial.json").write_text(json.dumps(asdict(summary), indent=2))
    class_counts.to_csv(reports_dir / "class_distribution_inertial.csv", header=["count"])
    anova_df.to_csv(reports_dir / "anova_results_inertial.csv", index=False)
    variances.to_csv(reports_dir / "feature_variance_inertial.csv", header=["variance"])

    print("Preprocessing (inertial) complete")
    print(json.dumps(asdict(summary), indent=2))


if __name__ == "__main__":
    main()
