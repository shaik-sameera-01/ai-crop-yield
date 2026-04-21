# AI-Based Crop Yield Prediction (FastAPI + ML + Vanilla JS)

This is a complete beginner-friendly academic project that predicts crop yield using machine learning and adds rule-based agricultural insights.

## Features

- User input form (city, crop, soil type, area)
- Weather integration using OpenWeather API
- ML prediction using best model among:
  - Linear Regression
  - Random Forest Regressor
- Rule-based logic:
  - crop recommendation
  - fertilizer suggestion
  - scenario simulation (override rainfall/temperature)
- Chart.js bar chart for predicted yield
- Prediction history stored in JSON (`backend/history.json`)

## Project Structure

```text
ai-crop-yield-prediction/
├── backend/
│   ├── app.py
│   ├── model.pkl              # generated after training
│   ├── encoders.pkl           # generated after training
│   └── utils/
│       └── weather.py
├── data/
│   └── dataset.csv
├── frontend/
│   ├── index.html
│   └── script.js
├── train_model.py
├── requirements.txt
└── README.md
```

## 1) Install Dependencies

```bash
pip install -r requirements.txt
```

## 2) Set OpenWeather API Key

Create an API key from [OpenWeather](https://openweathermap.org/api).

### Windows PowerShell

```powershell
$env:OPENWEATHER_API_KEY="your_api_key_here"
```

### Linux/Mac (bash)

```bash
export OPENWEATHER_API_KEY="your_api_key_here"
```

## 3) Train the Model

```bash
python train_model.py
```

This creates:

- `backend/model.pkl`
- `backend/encoders.pkl`

## 4) Run Backend (FastAPI)

```bash
uvicorn backend.app:app --reload
```

Backend runs at: `http://127.0.0.1:8000`

## 5) Run Frontend

Open `frontend/index.html` in browser directly, or use a simple static server:

```bash
python -m http.server 5500
```

Then open:

`http://127.0.0.1:5500/frontend/index.html`

## API Endpoints

- `GET /` - health check
- `POST /predict` - predict crop yield
- `GET /history` - get stored prediction history

## Sample `/predict` Request Body

```json
{
  "location": "Delhi",
  "crop": "rice",
  "soil_type": "clay",
  "area": 2.5,
  "sim_temperature": 30,
  "sim_rainfall": 150
}
```

`sim_temperature` and `sim_rainfall` are optional and are used for scenario simulation.

## Important Viva Points

- **Model selection**: compares Linear Regression vs Random Forest by R2 score.
- **Feature engineering**: categorical encoding for crop and soil.
- **External data**: live weather fetched from OpenWeather.
- **Hybrid intelligence**: ML prediction + rule-based recommendations.
- **Practicality**: history tracking and chart visualization.
