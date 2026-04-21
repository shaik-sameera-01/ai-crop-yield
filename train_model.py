"""
Training script for Crop Yield Prediction.

This script:
1. Loads the dataset from data/dataset.csv
2. Handles missing values
3. Encodes categorical columns
4. Trains Linear Regression and Random Forest
5. Compares both models using R2 score
6. Saves the best model and encoders
"""

import os

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "dataset.csv")
BACKEND_DIR = os.path.join(BASE_DIR, "backend")
MODEL_PATH = os.path.join(BACKEND_DIR, "model.pkl")
ENCODERS_PATH = os.path.join(BACKEND_DIR, "encoders.pkl")


def load_and_prepare_data(path: str):
    """Load CSV data and prepare features/target."""
    df = pd.read_csv(path)

    required_cols = ["crop", "soil", "rainfall", "temperature", "humidity", "area", "yield"]
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset is missing required columns: {missing_cols}")

    # Basic missing value handling for beginner-friendly workflow.
    # Numeric columns: fill with median.
    # Categorical columns: fill with mode.
    numeric_cols = ["rainfall", "temperature", "humidity", "area", "yield"]
    categorical_cols = ["crop", "soil"]

    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        df[col] = df[col].fillna(df[col].median())

    for col in categorical_cols:
        df[col] = df[col].astype(str).replace("nan", pd.NA)
        df[col] = df[col].fillna(df[col].mode()[0])

    # Encode categorical columns with LabelEncoder.
    crop_encoder = LabelEncoder()
    soil_encoder = LabelEncoder()
    df["crop_encoded"] = crop_encoder.fit_transform(df["crop"])
    df["soil_encoded"] = soil_encoder.fit_transform(df["soil"])

    X = df[["crop_encoded", "soil_encoded", "rainfall", "temperature", "humidity", "area"]]
    y = df["yield"]

    encoders = {
        "crop_encoder": crop_encoder,
        "soil_encoder": soil_encoder,
    }

    return X, y, encoders


def train_and_select_best_model(X, y):
    """Train both models and return the best one based on R2."""
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    linear_model = LinearRegression()
    rf_model = RandomForestRegressor(n_estimators=200, random_state=42)

    linear_model.fit(X_train, y_train)
    rf_model.fit(X_train, y_train)

    linear_preds = linear_model.predict(X_test)
    rf_preds = rf_model.predict(X_test)

    linear_r2 = r2_score(y_test, linear_preds)
    rf_r2 = r2_score(y_test, rf_preds)

    print(f"Linear Regression R2: {linear_r2:.4f}")
    print(f"Random Forest R2: {rf_r2:.4f}")

    if rf_r2 >= linear_r2:
        print("Selected model: RandomForestRegressor")
        return rf_model, {"linear_r2": linear_r2, "rf_r2": rf_r2, "best": "random_forest"}

    print("Selected model: LinearRegression")
    return linear_model, {"linear_r2": linear_r2, "rf_r2": rf_r2, "best": "linear_regression"}


def main():
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Dataset not found at: {DATA_PATH}")

    os.makedirs(BACKEND_DIR, exist_ok=True)

    X, y, encoders = load_and_prepare_data(DATA_PATH)
    best_model, scores = train_and_select_best_model(X, y)

    joblib.dump(best_model, MODEL_PATH)
    joblib.dump(encoders, ENCODERS_PATH)

    print(f"Saved model to: {MODEL_PATH}")
    print(f"Saved encoders to: {ENCODERS_PATH}")
    print(f"Training summary: {scores}")


if __name__ == "__main__":
    main()
