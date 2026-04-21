"""
Reusable weather utility for OpenWeather API.
"""

import os
from typing import Dict

import requests


def fetch_weather_data(city: str) -> Dict[str, float]:
    """
    Fetch temperature, humidity, and rainfall for a city using OpenWeather.

    Notes:
    - Set environment variable OPENWEATHER_API_KEY before running.
    - Rainfall may come under "rain" as 1h or 3h volume in many API responses.
    """
    api_key = os.getenv("your_actual_api_key")
    if not api_key:
        raise ValueError("OPENWEATHER_API_KEY environment variable is not set.")

    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": api_key, "units": "metric"}

    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()

    temperature = float(data.get("main", {}).get("temp", 0.0))
    humidity = float(data.get("main", {}).get("humidity", 0.0))

    # Rainfall is optional in API response.
    rain_data = data.get("rain", {})
    rainfall = float(rain_data.get("1h", rain_data.get("3h", 0.0)))

    return {
        "temperature": temperature,
        "humidity": humidity,
        "rainfall": rainfall,
    }
