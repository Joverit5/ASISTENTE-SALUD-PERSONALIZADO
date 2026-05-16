# ML pipeline

This folder contains preprocessing, EDA, and training scripts for the wearable activity model.

## Dataset
- UCI HAR dataset zip in `datasets/human+activity+recognition+using+smartphones.zip`.

## Steps
1. Create and activate a Python environment.
2. Install dependencies:
   - `pip install -r ml/requirements.txt`
3. Preprocess + EDA (inertial window features):
   - `python ml/preprocessing/preprocess_har_inertial.py`
   - Default window: 64 samples, step 32
4. Train and evaluate:
   - `python ml/training/train_har.py`

## Outputs
- Processed data: `ml/outputs/processed/har_inertial_processed.npz`
- EDA report: `ml/outputs/reports/eda_summary_inertial.json`
- ANOVA report: `ml/outputs/reports/anova_results_inertial.csv`
- Metrics: `ml/outputs/metrics/har_inertial_metrics.json`
- Model: `models/har_inertial_model.pkl`
- Scaler: `models/har_inertial_scaler.pkl`
