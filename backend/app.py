import json
import os
from datetime import datetime
from typing import List, Optional

import joblib
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .utils.weather import fetch_weather_data


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "model.pkl")
ENCODERS_PATH = os.path.join(BASE_DIR, "encoders.pkl")
HISTORY_PATH = os.path.join(BASE_DIR, "history.json")


app = FastAPI(title="AI Crop Yield Prediction API")

# CORS allows frontend JavaScript to call backend API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PredictRequest(BaseModel):
    location: str = Field(..., description="City name")
    crop: str
    soil_type: str
    area: float = Field(..., gt=0)
    # Optional simulation overrides.
    sim_temperature: Optional[float] = None
    sim_rainfall: Optional[float] = None


def load_model_and_encoders():
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(f"Model file missing: {MODEL_PATH}. Run train_model.py first.")
    if not os.path.exists(ENCODERS_PATH):
        raise FileNotFoundError(f"Encoders file missing: {ENCODERS_PATH}. Run train_model.py first.")

    model = joblib.load(MODEL_PATH)
    encoders = joblib.load(ENCODERS_PATH)
    return model, encoders


def safe_encode(encoder, value: str, field_name: str) -> int:
    """Encode with LabelEncoder and provide user-friendly error for unknown labels."""
    labels = set(encoder.classes_)
    if value not in labels:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown {field_name}: '{value}'. Allowed: {sorted(labels)}",
        )
    return int(encoder.transform([value])[0])


def crop_recommendation(
    location: str, soil_type: str, temperature: float, rainfall: float
) -> tuple[List[str], str]:
    """Rule-based crop recommendation using weather, soil, and location hints."""
    soil = soil_type.lower()
    city = location.lower()

    # Location-first rules (easy to explain in viva/demo).
    # These are broad examples and can be expanded with more cities/regions.
    if city in {"mumbai", "kolkata", "chennai", "kochi"}:
        return ["rice", "sugarcane"], "Coastal/humid city profile"

    if city in {"delhi", "lucknow", "jaipur", "chandigarh"}:
        return ["wheat", "mustard", "maize"], "North plain city profile"

    if city in {"pune", "nagpur", "hyderabad", "ahmedabad"}:
        return ["cotton", "sorghum", "maize"], "Warm inland city profile"

    if rainfall > 180 and 24 <= temperature <= 32:
        if soil in {"clay", "loamy"}:
            return ["rice", "sugarcane"], "High rainfall + suitable temperature"
        return ["rice"], "High rainfall + warm climate"

    if 80 <= rainfall <= 150 and 18 <= temperature <= 28:
        if soil in {"loamy", "black"}:
            return ["wheat", "maize"], "Moderate rainfall + moderate temperature"
        return ["maize"], "Moderate rainfall condition"

    if rainfall < 90 and temperature >= 28:
        if soil in {"sandy", "black"}:
            return ["cotton", "barley"], "Low rainfall + hot climate"
        return ["barley"], "Low rainfall condition"

    return ["wheat", "maize"], "General mixed-weather fallback rule"


def fertilizer_suggestion(soil_type: str) -> str:
    """Rule-based fertilizer suggestion by soil type."""
    mapping = {
        "sandy": "Nitrogen-rich fertilizer (e.g., urea) to improve nutrient content.",
        "clay": "Compost or organic matter to improve drainage and structure.",
        "loamy": "Balanced NPK fertilizer for steady crop growth.",
        "black": "Phosphorus-rich fertilizer to support root development.",
    }
    return mapping.get(soil_type.lower(), "Use a balanced organic + NPK fertilizer mix.")


def save_prediction_to_history(record: dict) -> None:
    """Store each prediction in a simple JSON file."""
    history = []
    if os.path.exists(HISTORY_PATH):
        try:
            with open(HISTORY_PATH, "r", encoding="utf-8") as f:
                history = json.load(f)
        except json.JSONDecodeError:
            history = []

    history.append(record)
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)


@app.get("/")
def health():
    return {"message": "AI Crop Yield Prediction API is running."}


@app.get("/options")
def get_input_options():
    """
    Provide input suggestions for frontend autocomplete fields.
    """
    default_locations = [
        "Delhi",
        "Mumbai",
        "Chennai",
        "Kolkata",
        "Hyderabad",
        "Bengaluru",
        "Pune",
        "Ahmedabad",
        "Lucknow",
        "Jaipur",
    ]

    crops = []
    soils = []
    try:
        _, encoders = load_model_and_encoders()
        crops = sorted([str(item) for item in encoders["crop_encoder"].classes_])
        soils = sorted([str(item) for item in encoders["soil_encoder"].classes_])
    except Exception:
        # Keep endpoint working even if model/encoders are not trained yet.
        crops = []
        soils = []

    history_locations = []
    if os.path.exists(HISTORY_PATH):
        try:
            with open(HISTORY_PATH, "r", encoding="utf-8") as f:
                history = json.load(f)
            history_locations = [
                str(entry.get("input", {}).get("location", "")).strip()
                for entry in history
                if entry.get("input", {}).get("location")
            ]
        except json.JSONDecodeError:
            history_locations = []

    unique_locations = sorted(set(default_locations + history_locations))
    area_suggestions = [0.5, 1.0, 1.5, 2.0, 3.0, 5.0]

    return {
        "locations": unique_locations,
        "crops": crops,
        "soils": soils,
        "areas": area_suggestions,
    }


@app.post("/predict")
def predict(payload: PredictRequest):
    try:
        model, encoders = load_model_and_encoders()

        weather = fetch_weather_data(payload.location)
        temperature = (
            payload.sim_temperature if payload.sim_temperature is not None else weather["temperature"]
        )
        rainfall = payload.sim_rainfall if payload.sim_rainfall is not None else weather["rainfall"]
        humidity = weather["humidity"]

        crop_encoded = safe_encode(encoders["crop_encoder"], payload.crop, "crop")
        soil_encoded = safe_encode(encoders["soil_encoder"], payload.soil_type, "soil type")

        features = np.array(
            [[crop_encoded, soil_encoded, rainfall, temperature, humidity, payload.area]],
            dtype=float,
        )
        predicted_yield = float(model.predict(features)[0])

        recommended_crops, recommendation_basis = crop_recommendation(
            payload.location, payload.soil_type, temperature, rainfall
        )
        fertilizer = fertilizer_suggestion(payload.soil_type)

        result = {
            "predicted_yield": round(predicted_yield, 3),
            "temperature": round(float(temperature), 2),
            "rainfall": round(float(rainfall), 2),
            "humidity": round(float(humidity), 2),
            "recommended_crops": recommended_crops,
            "recommendation_basis": recommendation_basis,
            "fertilizer_suggestion": fertilizer,
        }

        history_record = {
            "timestamp": datetime.utcnow().isoformat(),
            "input": payload.model_dump(),
            "output": result,
        }
        save_prediction_to_history(history_record)

        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(exc)}") from exc


@app.get("/history")
def get_history():
    if not os.path.exists(HISTORY_PATH):
        return []

    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="History file is corrupted.")
