import asyncio
import json
from typing import Any
from urllib.parse import urlencode
from urllib.request import urlopen

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Weather")

WEATHER_CODES = {
    0: "clear sky",
    1: "mainly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "depositing rime fog",
    51: "light drizzle",
    53: "moderate drizzle",
    55: "dense drizzle",
    56: "light freezing drizzle",
    57: "dense freezing drizzle",
    61: "slight rain",
    63: "moderate rain",
    65: "heavy rain",
    66: "light freezing rain",
    67: "heavy freezing rain",
    71: "slight snow",
    73: "moderate snow",
    75: "heavy snow",
    77: "snow grains",
    80: "slight rain showers",
    81: "moderate rain showers",
    82: "violent rain showers",
    85: "slight snow showers",
    86: "heavy snow showers",
    95: "thunderstorm",
    96: "thunderstorm with slight hail",
    99: "thunderstorm with heavy hail",
}


async def _fetch_json(url: str) -> dict[str, Any]:
    def fetch() -> dict[str, Any]:
        with urlopen(url, timeout=10) as response:
            return json.load(response)

    return await asyncio.to_thread(fetch)

@mcp.tool()
async def get_weather(location: str) -> str:
    """Fetch current weather conditions for a city or place."""
    location = location.strip()
    if not location:
        raise ValueError("location must not be empty")

    geocoding_url = "https://geocoding-api.open-meteo.com/v1/search?" + urlencode(
        {"name": location, "count": 10, "language": "en", "format": "json"}
    )
    geocoding = await _fetch_json(geocoding_url)
    results = geocoding.get("results", [])
    if not results:
        return f"No location found for '{location}'."

    query_parts = [part.strip().casefold() for part in location.split(",")]
    if len(query_parts) > 1:
        qualified_results = [
            result
            for result in results
            if all(
                any(
                    part in str(result.get(field, "")).casefold()
                    for field in ("name", "admin1", "country")
                )
                for part in query_parts
            )
        ]
        if qualified_results:
            results = qualified_results

    exact_matches = [
        result
        for result in results
        if str(result.get("name", "")).casefold() == query_parts[0]
    ]
    if len(exact_matches) > 1:
        choices = [
            ", ".join(
                part
                for part in (
                    result.get("name"),
                    result.get("admin1"),
                    result.get("country"),
                )
                if part
            )
            for result in exact_matches[:3]
        ]
        return (
            f"'{location}' matches multiple places: {'; '.join(choices)}. "
            "Please specify a city, region, or country."
        )

    place = exact_matches[0] if exact_matches else results[0]
    forecast_url = "https://api.open-meteo.com/v1/forecast?" + urlencode(
        {
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m",
            "timezone": "auto",
        }
    )
    current = (await _fetch_json(forecast_url))["current"]
    condition = WEATHER_CODES.get(
        current["weather_code"], f"weather code {current['weather_code']}"
    )
    place_name = ", ".join(
        part
        for part in (place["name"], place.get("admin1"), place.get("country"))
        if part
    )
    return (
        f"Current weather in {place_name}: {condition}, "
        f"{current['temperature_2m']} degrees C (feels like "
        f"{current['apparent_temperature']} degrees C), "
        f"wind {current['wind_speed_10m']} km/h. Source: Open-Meteo."
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http")