import argparse
import json
import os
import tarfile
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
from scipy.stats import f_oneway
from sklearn.preprocessing import StandardScaler
import joblib


@dataclass
class EdaSummary:
    total_train: int
    total_test: int
    total_features: int
    removed_zero_variance: int
    missing_values: int
    class_distribution: Dict[str, int]


def ensure_extracted(zip_path: Path, extract_dir: Path) -> Path:
    expected_file = extract_dir / "UCI HAR Dataset" / "features.txt"
    if expected_file.exists():
        return extract_dir

    extract_dir.mkdir(parents=True, exist_ok=True)
    if zip_path.suffix == ".zip":
        with zipfile.ZipFile(zip_path, "r") as archive:
            archive.extractall(extract_dir)
    elif zip_path.suffix in {".gz", ".tar"}:
        with tarfile.open(zip_path, "r:*" ) as archive:
            archive.extractall(extract_dir)
    else:
        raise ValueError("Unsupported dataset archive")

    nested_zip = extract_dir / "UCI HAR Dataset.zip"
    if nested_zip.exists() and not expected_file.exists():
        with zipfile.ZipFile(nested_zip, "r") as archive:
            archive.extractall(extract_dir)

    return extract_dir


def load_har(base_dir: Path) -> Dict[str, pd.DataFrame]:
    dataset_dir = base_dir / "UCI HAR Dataset"
    features = pd.read_csv(dataset_dir / "features.txt", sep=r"\s+", header=None)
    feature_names = features[1].tolist()

    x_train = pd.read_csv(dataset_dir / "train" / "X_train.txt", sep=r"\s+", header=None)
    y_train = pd.read_csv(dataset_dir / "train" / "y_train.txt", sep=r"\s+", header=None)
    x_test = pd.read_csv(dataset_dir / "test" / "X_test.txt", sep=r"\s+", header=None)
    y_test = pd.read_csv(dataset_dir / "test" / "y_test.txt", sep=r"\s+", header=None)

    x_train.columns = feature_names
    x_test.columns = feature_names

    label_map = pd.read_csv(
        dataset_dir / "activity_labels.txt",
        sep=r"\s+",
        header=None,
        names=["id", "label"],
    )
    label_dict = dict(zip(label_map["id"], label_map["label"]))

    y_train[0] = y_train[0].map(label_dict)
    y_test[0] = y_test[0].map(label_dict)

    return {
        "x_train": x_train,
        "y_train": y_train[0],
        "x_test": x_test,
        "y_test": y_test[0],
    }


def remove_zero_variance(x_train: pd.DataFrame, x_test: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    variances = x_train.var(axis=0)
    keep_cols = variances[variances > 0.0].index
    return {
        "x_train": x_train[keep_cols].copy(),
        "x_test": x_test[keep_cols].copy(),
        "removed": int((variances == 0.0).sum()),
        "kept_cols": list(keep_cols),
    }


def run_anova(x: pd.DataFrame, y: pd.Series, top_n: int) -> pd.DataFrame:
    variances = x.var(axis=0).sort_values(ascending=False)
    top_features = variances.head(top_n).index.tolist()

    rows: List[Dict[str, float]] = []
    for feature in top_features:
        groups = [x.loc[y == label, feature].values for label in y.unique()]
        f_stat, p_value = f_oneway(*groups)
        rows.append({"feature": feature, "f_stat": float(f_stat), "p_value": float(p_value)})

    return pd.DataFrame(rows).sort_values("p_value")


def save_reports(
    output_dir: Path,
    summary: EdaSummary,
    class_counts: pd.Series,
    anova_df: pd.DataFrame,
    variances: pd.Series,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "eda_summary.json").write_text(json.dumps(asdict(summary), indent=2))
    class_counts.to_csv(output_dir / "class_distribution.csv", header=["count"])
    anova_df.to_csv(output_dir / "anova_results.csv", index=False)
    variances.to_csv(output_dir / "feature_variance.csv", header=["variance"])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dataset-zip",
        default="datasets/human+activity+recognition+using+smartphones.zip",
    )
    parser.add_argument("--extract-dir", default="datasets/har_raw")
    parser.add_argument("--output-dir", default="ml/outputs")
    parser.add_argument("--anova-top", type=int, default=20)
    args = parser.parse_args()

    zip_path = Path(args.dataset_zip)
    extract_dir = Path(args.extract_dir)
    output_dir = Path(args.output_dir)

    ensure_extracted(zip_path, extract_dir)
    data = load_har(extract_dir)

    x_train = data["x_train"]
    y_train = data["y_train"]
    x_test = data["x_test"]
    y_test = data["y_test"]

    missing_values = int(x_train.isna().sum().sum() + x_test.isna().sum().sum())

    filtered = remove_zero_variance(x_train, x_test)
    x_train = filtered["x_train"]
    x_test = filtered["x_test"]
    removed = filtered["removed"]

    scaler = StandardScaler()
    x_train_scaled = scaler.fit_transform(x_train)
    x_test_scaled = scaler.transform(x_test)

    processed_dir = output_dir / "processed"
    processed_dir.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        processed_dir / "har_processed.npz",
        x_train=x_train_scaled,
        y_train=y_train.to_numpy(),
        x_test=x_test_scaled,
        y_test=y_test.to_numpy(),
        feature_names=np.array(x_train.columns),
    )

    models_dir = Path("models")
    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(scaler, models_dir / "har_scaler.pkl")

    class_counts = y_train.value_counts().sort_index()
    summary = EdaSummary(
        total_train=int(len(x_train)),
        total_test=int(len(x_test)),
        total_features=int(x_train.shape[1]),
        removed_zero_variance=removed,
        missing_values=missing_values,
        class_distribution=class_counts.to_dict(),
    )

    variances = x_train.var(axis=0).sort_values(ascending=False)
    anova_df = run_anova(x_train, y_train, top_n=args.anova_top)

    reports_dir = output_dir / "reports"
    save_reports(reports_dir, summary, class_counts, anova_df, variances)

    print("Preprocessing complete")
    print(json.dumps(asdict(summary), indent=2))


if __name__ == "__main__":
    main()
