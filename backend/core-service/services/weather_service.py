"""
Weather Service
Provides accurate weather information for rural areas.
"""

import logging
import json
from typing import Dict, Optional
import httpx
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class WeatherService:
    """Weather information service with caching"""
    
    def __init__(self, api_key: Optional[str] = None, cache_manager=None):
        self.api_key = api_key
        self.cache_manager = cache_manager
        self.base_url = "http://api.openweathermap.org/data/2.5"
        
        # Indian weather stations for major rural areas
        self.weather_stations = {
            "andhra_pradesh": {"lat": 15.9129, "lon": 79.7400},
            "bihar": {"lat": 25.0961, "lon": 85.3131},
            "gujarat": {"lat": 23.0225, "lon": 72.5714},
            "haryana": {"lat": 29.0588, "lon": 76.0856},
            "karnataka": {"lat": 15.3173, "lon": 75.7139},
            "kerala": {"lat": 10.8505, "lon": 76.2711},
            "madhya_pradesh": {"lat": 22.9734, "lon": 78.6569},
            "maharashtra": {"lat": 19.7515, "lon": 75.7139},
            "odisha": {"lat": 20.9517, "lon": 85.0985},
            "punjab": {"lat": 31.1471, "lon": 75.3412},
            "rajasthan": {"lat": 27.0238, "lon": 74.2179},
            "tamil_nadu": {"lat": 11.1271, "lon": 78.6569},
            "uttar_pradesh": {"lat": 26.8467, "lon": 80.9462},
            "west_bengal": {"lat": 22.9868, "lon": 87.8550}
        }
    
    async def get_weather(self, lat: float, lon: float, language: str = "en") -> str:
        """
        Get current weather information
        
        Args:
            lat: Latitude
            lon: Longitude  
            language: User's preferred language
            
        Returns:
            Weather information in natural language
        """
        try:
            # Check cache first (15 minutes)
            cache_key = f"weather:{lat:.2f}:{lon:.2f}:{language}"
            cached_weather = await self.cache_manager.get(cache_key)
            
            if cached_weather:
                logger.info("Returning cached weather data")
                return cached_weather
            
            # Get weather data from API
            weather_data = await self._fetch_weather_data(lat, lon)
            
            if not weather_data:
                return "Sorry, I couldn't get weather information right now. Please try again later."
            
            # Format weather response
            response = self._format_weather_response(weather_data, language)
            
            # Cache the response
            await self.cache_manager.set(cache_key, response, ttl=900)  # 15 minutes
            
            return response
            
        except Exception as e:
            logger.error(f"Weather service error: {e}")
            return "Sorry, I'm having trouble getting weather information. Please try again later."
    
    async def get_weather_forecast(self, lat: float, lon: float, days: int = 3, language: str = "en") -> str:
        """
        Get weather forecast for multiple days
        
        Args:
            lat: Latitude
            lon: Longitude
            days: Number of days to forecast (1-5)
            language: User's preferred language
            
        Returns:
            Weather forecast in natural language
        """
        try:
            cache_key = f"forecast:{lat:.2f}:{lon:.2f}:{days}:{language}"
            cached_forecast = await self.cache_manager.get(cache_key)
            
            if cached_forecast:
                return cached_forecast
            
            # Get forecast data
            forecast_data = await self._fetch_forecast_data(lat, lon, days)
            
            if not forecast_data:
                return "Sorry, I couldn't get weather forecast right now."
            
            # Format forecast response
            response = self._format_forecast_response(forecast_data, language)
            
            # Cache the response
            await self.cache_manager.set(cache_key, response, ttl=1800)  # 30 minutes
            
            return response
            
        except Exception as e:
            logger.error(f"Weather forecast error: {e}")
            return "Sorry, I'm having trouble getting weather forecast. Please try again later."
    
    async def _fetch_weather_data(self, lat: float, lon: float) -> Optional[Dict]:
        """Fetch current weather data from API"""
        try:
            if not self.api_key:
                logger.warning("No weather API key provided, using mock data")
                return self._get_mock_weather_data()
            
            async with httpx.AsyncClient() as client:
                url = f"{self.base_url}/weather"
                params = {
                    "lat": lat,
                    "lon": lon,
                    "appid": self.api_key,
                    "units": "metric"
                }
                
                response = await client.get(url, params=params, timeout=10.0)
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"Weather API error: {response.status_code}")
                    return None
                    
        except Exception as e:
            logger.error(f"Weather API request failed: {e}")
            return None
    
    async def _fetch_forecast_data(self, lat: float, lon: float, days: int) -> Optional[Dict]:
        """Fetch weather forecast data from API"""
        try:
            if not self.api_key:
                return self._get_mock_forecast_data(days)
            
            async with httpx.AsyncClient() as client:
                url = f"{self.base_url}/forecast"
                params = {
                    "lat": lat,
                    "lon": lon,
                    "appid": self.api_key,
                    "units": "metric",
                    "cnt": days * 8  # 8 forecasts per day (3-hour intervals)
                }
                
                response = await client.get(url, params=params, timeout=10.0)
                
                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(f"Forecast API error: {response.status_code}")
                    return None
                    
        except Exception as e:
            logger.error(f"Forecast API request failed: {e}")
            return None
    
    def _format_weather_response(self, weather_data: Dict, language: str) -> str:
        """Format weather data into natural language response"""
        try:
            main = weather_data.get("main", {})
            weather = weather_data.get("weather", [{}])[0]
            wind = weather_data.get("wind", {})
            
            temp = main.get("temp", 0)
            feels_like = main.get("feels_like", 0)
            humidity = main.get("humidity", 0)
            description = weather.get("description", "clear sky")
            wind_speed = wind.get("speed", 0)
            
            # Convert to Indian context
            temp_c = round(temp)
            feels_like_c = round(feels_like)
            
            # Weather advice for farmers
            advice = self._get_weather_advice(temp_c, description, humidity)
            
            response = f"""
            Current weather: {description.title()}, {temp_c}°C (feels like {feels_like_c}°C)
            Humidity: {humidity}%
            Wind: {wind_speed} m/s
            
            {advice}
            """
            
            return response.strip()
            
        except Exception as e:
            logger.error(f"Weather formatting error: {e}")
            return "Weather information is available but couldn't be formatted properly."
    
    def _format_forecast_response(self, forecast_data: Dict, language: str) -> str:
        """Format forecast data into natural language response"""
        try:
            forecasts = forecast_data.get("list", [])
            
            if not forecasts:
                return "No forecast data available."
            
            # Group by day
            daily_forecasts = {}
            for forecast in forecasts:
                date = forecast["dt_txt"].split()[0]
                if date not in daily_forecasts:
                    daily_forecasts[date] = []
                daily_forecasts[date].append(forecast)
            
            response_parts = ["Weather forecast for the next few days:"]
            
            for date, day_forecasts in list(daily_forecasts.items())[:3]:
                # Get min/max temps for the day
                temps = [f["main"]["temp"] for f in day_forecasts]
                min_temp = min(temps)
                max_temp = max(temps)
                
                # Get most common weather condition
                conditions = [f["weather"][0]["description"] for f in day_forecasts]
                most_common = max(set(conditions), key=conditions.count)
                
                # Format date
                date_obj = datetime.strptime(date, "%Y-%m-%d")
                day_name = date_obj.strftime("%A")
                
                response_parts.append(
                    f"{day_name}: {most_common.title()}, {round(min_temp)}°C to {round(max_temp)}°C"
                )
            
            return "\n".join(response_parts)
            
        except Exception as e:
            logger.error(f"Forecast formatting error: {e}")
            return "Forecast information is available but couldn't be formatted properly."
    
    def _get_weather_advice(self, temp: int, condition: str, humidity: int) -> str:
        """Provide weather-based advice for rural users"""
        advice_parts = []
        
        # Temperature advice
        if temp > 35:
            advice_parts.append("Hot weather - stay hydrated and avoid working in direct sun during peak hours.")
        elif temp < 15:
            advice_parts.append("Cold weather - wear warm clothes and protect crops from frost.")
        elif 20 <= temp <= 30:
            advice_parts.append("Pleasant weather - good for outdoor activities and farming.")
        
        # Condition advice
        if "rain" in condition.lower():
            advice_parts.append("Rain expected - good for crops but avoid field work.")
        elif "clear" in condition.lower():
            advice_parts.append("Clear skies - good for drying crops and outdoor work.")
        elif "cloud" in condition.lower():
            advice_parts.append("Cloudy weather - moderate conditions for most activities.")
        
        # Humidity advice
        if humidity > 80:
            advice_parts.append("High humidity - watch for fungal diseases in crops.")
        elif humidity < 30:
            advice_parts.append("Low humidity - ensure adequate irrigation for crops.")
        
        return " ".join(advice_parts) if advice_parts else "Weather conditions are normal for this time of year."
    
    def _get_mock_weather_data(self) -> Dict:
        """Provide mock weather data when API is not available"""
        return {
            "main": {
                "temp": 28,
                "feels_like": 30,
                "humidity": 65
            },
            "weather": [{
                "description": "partly cloudy"
            }],
            "wind": {
                "speed": 3.5
            }
        }
    
    def _get_mock_forecast_data(self, days: int) -> Dict:
        """Provide mock forecast data when API is not available"""
        forecasts = []
        for i in range(days * 8):
            forecasts.append({
                "dt_txt": f"2024-01-{i//8 + 1:02d} {i%8 * 3:02d}:00:00",
                "main": {
                    "temp": 25 + (i % 10)
                },
                "weather": [{
                    "description": ["clear sky", "partly cloudy", "light rain"][i % 3]
                }]
            })
        
        return {"list": forecasts}
