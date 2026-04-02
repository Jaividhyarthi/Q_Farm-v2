"""
Weather Service using Open-Meteo API (free, no API key).
"""
import requests

class WeatherService:
    def get_weather(self, latitude, longitude):
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,rain,wind_speed_10m,cloud_cover,soil_temperature_0cm,soil_moisture_0_to_1cm",
            "daily": "precipitation_sum,temperature_2m_max,temperature_2m_min",
            "timezone": "auto",
            "forecast_days": 7,
        }
        try:
            resp = requests.get("https://api.open-meteo.com/v1/forecast", params=params, timeout=10)
            data = resp.json()
            if "error" in data:
                return {"success": False, "error": data.get("reason", "API error")}

            current = data.get("current", {})
            daily = data.get("daily", {})
            precip_sums = daily.get("precipitation_sum", [0])
            weekly_rainfall = round(sum(p for p in precip_sums if p), 1)

            soil_m = current.get("soil_moisture_0_to_1cm", 0.3)
            return {
                "success": True,
                "temperature": current.get("temperature_2m", 25),
                "humidity": current.get("relative_humidity_2m", 60),
                "feels_like": current.get("apparent_temperature", 25),
                "rainfall_today": round(precip_sums[0] if precip_sums else 0, 1),
                "rainfall_weekly": weekly_rainfall,
                "rainfall_estimate": round(weekly_rainfall * 4.3, 1),
                "wind_speed": current.get("wind_speed_10m", 0),
                "cloud_cover": current.get("cloud_cover", 0),
                "soil_temperature": current.get("soil_temperature_0cm", 25),
                "soil_moisture": round(soil_m * 100, 1) if soil_m else 30.0,
                "daily_forecast": {
                    "dates": daily.get("time", []),
                    "temp_max": daily.get("temperature_2m_max", []),
                    "temp_min": daily.get("temperature_2m_min", []),
                    "precipitation": precip_sums,
                },
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def reverse_geocode(self, latitude, longitude):
        try:
            resp = requests.get(
                "https://nominatim.openstreetmap.org/reverse",
                params={"lat": latitude, "lon": longitude, "format": "json", "zoom": 10},
                headers={"User-Agent": "Q-Farm/1.0"},
                timeout=10,
            )
            data = resp.json()
            addr = data.get("address", {})
            parts = []
            for key in ["village", "town", "city", "state_district", "state"]:
                if key in addr:
                    parts.append(addr[key])
                    if len(parts) >= 2:
                        break
            return ", ".join(parts) if parts else f"{latitude:.2f}, {longitude:.2f}"
        except:
            return f"{latitude:.2f}, {longitude:.2f}"

weather_service = WeatherService()
