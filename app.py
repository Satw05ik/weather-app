
from flask import Flask, request, render_template_string, jsonify
import requests
from datetime import datetime

app = Flask(__name__)

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

WEATHER_CODES = {
    0: ("Clear sky", "☀️"),
    1: ("Mainly clear", "🌤️"),
    2: ("Partly cloudy", "⛅"),
    3: ("Overcast", "☁️"),
    45: ("Fog", "🌫️"),
    48: ("Rime fog", "🌫️"),
    51: ("Light drizzle", "🌦️"),
    53: ("Moderate drizzle", "🌦️"),
    55: ("Dense drizzle", "🌧️"),
    56: ("Freezing drizzle", "🌧️"),
    57: ("Heavy freezing drizzle", "🌧️"),
    61: ("Slight rain", "🌧️"),
    63: ("Moderate rain", "🌧️"),
    65: ("Heavy rain", "🌧️"),
    66: ("Freezing rain", "🌧️"),
    67: ("Heavy freezing rain", "🌧️"),
    71: ("Slight snowfall", "🌨️"),
    73: ("Moderate snowfall", "🌨️"),
    75: ("Heavy snowfall", "❄️"),
    77: ("Snow grains", "❄️"),
    80: ("Rain showers", "🌦️"),
    81: ("Moderate showers", "🌧️"),
    82: ("Violent showers", "⛈️"),
    85: ("Snow showers", "🌨️"),
    86: ("Heavy snow showers", "❄️"),
    95: ("Thunderstorm", "⛈️"),
    96: ("Thunderstorm with hail", "⛈️"),
    99: ("Heavy thunderstorm with hail", "⛈️"),
}


def get_weather_description(code):
    return WEATHER_CODES.get(code, ("Unknown conditions", "🌡️"))


def get_location(city):
    response = requests.get(
        GEOCODING_URL,
        params={
            "name": city,
            "count": 1,
            "language": "en",
            "format": "json"
        },
        timeout=15
    )
    response.raise_for_status()

    results = response.json().get("results", [])

    if not results:
        return None

    return results[0]


def get_weather(location, unit):
    temperature_unit = "fahrenheit" if unit == "F" else "celsius"
    wind_unit = "mph" if unit == "F" else "kmh"

    response = requests.get(
        WEATHER_URL,
        params={
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "current": (
                "temperature_2m,"
                "relative_humidity_2m,"
                "apparent_temperature,"
                "is_day,"
                "precipitation,"
                "weather_code,"
                "wind_speed_10m,"
                "wind_direction_10m,"
                "wind_gusts_10m,"
                "pressure_msl,"
                "cloud_cover"
            ),
            "daily": (
                "weather_code,"
                "temperature_2m_max,"
                "temperature_2m_min,"
                "precipitation_probability_max,"
                "uv_index_max,"
                "sunrise,"
                "sunset,"
                "wind_speed_10m_max"
            ),
            "temperature_unit": temperature_unit,
            "wind_speed_unit": wind_unit,
            "timezone": "auto",
            "forecast_days": 5
        },
        timeout=20
    )

    response.raise_for_status()
    return response.json()


def format_time(value):
    if not value:
        return "--:--"
    try:
        return datetime.fromisoformat(value).strftime("%I:%M %p")
    except ValueError:
        return value


def format_day(value):
    try:
        return datetime.fromisoformat(value).strftime("%A")
    except ValueError:
        return value


PAGE = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>WeatherWise</title>

<style>
:root {
    --text: #f4f7ff;
    --muted: #aab5ca;
    --glass: rgba(19, 28, 48, 0.72);
    --border: rgba(255,255,255,0.12);
    --accent: #8bd5ff;
}

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    min-height: 100vh;
    color: var(--text);
    font-family: Inter, "Segoe UI", Arial, sans-serif;
    background:
        radial-gradient(circle at 20% 10%, #304b72 0, transparent 35%),
        radial-gradient(circle at 80% 80%, #26395c 0, transparent 35%),
        linear-gradient(135deg, #080e1c, #111d32 55%, #080e1c);
    padding: 28px;
}

button, input {
    font: inherit;
}

button {
    cursor: pointer;
}

.app {
    max-width: 1450px;
    margin: auto;
    display: grid;
    grid-template-columns: 250px minmax(0, 1fr);
    gap: 22px;
}

.glass {
    background: var(--glass);
    border: 1px solid var(--border);
    border-radius: 24px;
    box-shadow: 0 20px 60px rgba(0,0,0,0.25);
    backdrop-filter: blur(22px);
}

.sidebar {
    padding: 24px;
    min-height: 680px;
}

.brand {
    font-size: 22px;
    font-weight: 750;
    letter-spacing: -0.5px;
    margin-bottom: 30px;
}

.brand span {
    color: var(--accent);
}

.side-label {
    color: var(--muted);
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    margin: 25px 0 12px;
}

.side-current {
    padding: 18px;
    border-radius: 18px;
    background: rgba(255,255,255,0.06);
}

.side-current .emoji {
    font-size: 38px;
}

.side-current .temp {
    font-size: 28px;
    font-weight: 700;
    margin: 8px 0;
}

.location-button {
    margin-top: 14px;
    width: 100%;
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 11px 12px;
    color: #07111f;
    background: linear-gradient(135deg, #a4e2ff, #79bfff);
    font-weight: 700;
}

.location-button:disabled {
    opacity: 0.65;
    cursor: wait;
}

.recent-list {
    display: flex;
    flex-direction: column;
    gap: 9px;
}

.recent-city {
    text-align: left;
    color: var(--text);
    background: rgba(255,255,255,0.05);
    border: 1px solid transparent;
    border-radius: 12px;
    padding: 12px;
}

.recent-city:hover {
    border-color: var(--border);
    background: rgba(255,255,255,0.1);
}

.main {
    min-width: 0;
}

.topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    margin-bottom: 22px;
}

.search-wrap {
    position: relative;
    flex: 1;
    max-width: 680px;
}

.search-form {
    display: flex;
    gap: 10px;
    padding: 8px;
    border-radius: 16px;
    background: rgba(255,255,255,0.08);
    border: 1px solid var(--border);
}

.search-form input {
    min-width: 0;
    flex: 1;
    color: white;
    background: transparent;
    border: 0;
    outline: none;
    padding: 12px 14px;
}

.search-form input::placeholder {
    color: #aab5ca;
}

.search-button {
    border: 0;
    border-radius: 12px;
    padding: 12px 20px;
    color: #07111f;
    font-weight: 700;
    background: linear-gradient(135deg, #a4e2ff, #79bfff);
}

.unit-switch {
    display: flex;
    padding: 5px;
    gap: 4px;
    border-radius: 14px;
    background: rgba(255,255,255,0.08);
    border: 1px solid var(--border);
}

.unit-switch a {
    color: var(--muted);
    text-decoration: none;
    padding: 10px 14px;
    border-radius: 10px;
}

.unit-switch a.active {
    color: #07111f;
    background: #d9f2ff;
    font-weight: 700;
}

.suggestions {
    display: none;
    position: absolute;
    top: calc(100% + 8px);
    left: 0;
    right: 0;
    z-index: 20;
    background: #17243a;
    border: 1px solid var(--border);
    border-radius: 15px;
    overflow: hidden;
    box-shadow: 0 15px 35px #0005;
}

.suggestion {
    display: block;
    width: 100%;
    text-align: left;
    padding: 14px 16px;
    color: white;
    background: transparent;
    border: 0;
}

.suggestion:hover {
    background: rgba(255,255,255,0.1);
}

.hero {
    padding: 30px;
    min-height: 310px;
    overflow: hidden;
    position: relative;
    background:
        radial-gradient(circle at 75% 65%, rgba(255,190,120,0.23), transparent 25%),
        linear-gradient(120deg, rgba(25,42,68,0.85), rgba(24,37,57,0.65));
}

.hero::after {
    content: "";
    position: absolute;
    width: 280px;
    height: 280px;
    right: 5%;
    top: 0;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(255,205,140,0.22), transparent 70%);
    pointer-events: none;
}

.location-line {
    color: var(--muted);
    font-size: 14px;
}

.hero-content {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 25px;
    position: relative;
    z-index: 1;
}

.hero h1 {
    margin: 24px 0 8px;
    font-size: clamp(42px, 5vw, 72px);
    letter-spacing: -3px;
    font-weight: 650;
}

.description {
    font-size: 22px;
    color: #d1d9e8;
}

.hero-weather {
    text-align: center;
    min-width: 180px;
}

.hero-weather .emoji {
    font-size: 90px;
    filter: drop-shadow(0 8px 25px rgba(255,200,130,0.2));
}

.hero-weather .temp {
    font-size: 48px;
    font-weight: 750;
    letter-spacing: -2px;
}

.feels {
    color: var(--muted);
    margin-top: 10px;
}

.section {
    margin-top: 22px;
}

.section-heading {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 14px;
}

.section-heading h2 {
    font-size: 18px;
    margin: 0;
}

.section-heading span {
    color: var(--muted);
    font-size: 13px;
}

.forecast {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 12px;
}

.day-card {
    padding: 18px 12px;
    text-align: center;
    border-radius: 18px;
    background: rgba(255,255,255,0.055);
    border: 1px solid var(--border);
}

.day-name {
    font-size: 13px;
    color: var(--muted);
}

.day-emoji {
    font-size: 30px;
    margin: 16px 0;
}

.day-temp {
    font-weight: 700;
}

.day-low {
    color: var(--muted);
    font-size: 13px;
    margin-top: 7px;
}

.range {
    height: 5px;
    border-radius: 10px;
    background: linear-gradient(90deg, #6bbaff, #ffd18a);
    margin: 14px 0 10px;
}

.rain-chance {
    color: #a7dfff;
    font-size: 12px;
}

.details-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
}

.detail-card {
    padding: 20px;
    border-radius: 18px;
    background: rgba(255,255,255,0.055);
    border: 1px solid var(--border);
}

.detail-title {
    color: var(--muted);
    font-size: 13px;
}

.detail-value {
    font-size: 25px;
    font-weight: 700;
    margin-top: 12px;
}

.detail-icon {
    float: right;
    font-size: 22px;
}

.sun-card {
    display: flex;
    justify-content: space-between;
    gap: 20px;
    padding: 22px;
    border-radius: 18px;
    background: rgba(255,255,255,0.055);
    border: 1px solid var(--border);
}

.sun-item {
    flex: 1;
}

.sun-item small {
    color: var(--muted);
}

.sun-item strong {
    display: block;
    margin-top: 8px;
    font-size: 22px;
}

.error {
    margin-bottom: 16px;
    padding: 14px 18px;
    border-radius: 14px;
    color: #ffd8df;
    background: rgba(180,40,70,0.18);
    border: 1px solid rgba(255,120,140,0.3);
}

.footer {
    text-align: center;
    color: #8190a9;
    font-size: 12px;
    margin: 25px 0 5px;
}

@media (max-width: 950px) {
    .app {
        grid-template-columns: 1fr;
    }

    .sidebar {
        min-height: auto;
    }

    .recent-list {
        flex-direction: row;
        flex-wrap: wrap;
    }

    .recent-city {
        flex: 1;
        min-width: 120px;
    }
}

@media (max-width: 620px) {
    body {
        padding: 14px;
    }

    .topbar {
        align-items: stretch;
        flex-direction: column;
    }

    .search-form {
        flex-wrap: wrap;
    }

    .search-form input {
        flex-basis: 100%;
    }

    .search-button {
        width: 100%;
    }

    .hero {
        padding: 22px;
    }

    .hero-content {
        align-items: flex-start;
        flex-direction: column-reverse;
    }

    .hero-weather {
        text-align: left;
    }

    .hero-weather .emoji {
        font-size: 60px;
    }

    .hero-weather .temp {
        font-size: 40px;
    }

    .forecast {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }

    .details-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}
</style>
</head>

<body>
<div class="app">

<aside class="sidebar glass">
    <div class="brand">Weather<span>Wise</span></div>

    <div class="side-label">Your current location</div>
    <div class="side-current" id="currentLocationWeather">
        <div class="emoji" id="currentLocationEmoji">📍</div>
        <div class="temp" id="currentLocationTemp">--°{{ unit }}</div>
        <div id="currentLocationDescription">Getting your location...</div>
        <div class="location-line" id="currentLocationName" style="margin-top:8px">
            Tap below to request your device location
        </div>
        <button type="button" class="location-button" id="requestLocationButton">
            Use my location
        </button>
    </div>

    <div class="side-label">Recent searches</div>
    <div class="recent-list" id="recentList">
        <span class="location-line">Your recent cities appear here</span>
    </div>

    <div class="side-label">WeatherWise</div>
    <div class="location-line">
        Live weather and forecasts powered by Open-Meteo.
    </div>
</aside>

<main class="main">

<div class="topbar">
    <div class="search-wrap">
        <form class="search-form" method="GET" action="/">
            <input
                id="cityInput"
                name="city"
                value="{{ location.name if location else '' }}"
                placeholder="Search city, state or country..."
                autocomplete="off"
                required>
            <input type="hidden" name="unit" value="{{ unit }}">
            <button class="search-button" type="submit">Search weather</button>
        </form>
        <div class="suggestions" id="suggestions"></div>
    </div>

    <div class="unit-switch">
        <a href="{{ url_for('index', city=location.name if location else '', unit='C') }}"
           class="{{ 'active' if unit == 'C' else '' }}">°C</a>
        <a href="{{ url_for('index', city=location.name if location else '', unit='F') }}"
           class="{{ 'active' if unit == 'F' else '' }}">°F</a>
    </div>
</div>

{% if error %}
<div class="error">{{ error }}</div>
{% endif %}

{% if weather %}
<section class="hero glass">
    <div class="location-line">
        📍 {{ location.name }}
        {% if location.admin1 %}, {{ location.admin1 }}{% endif %}
        {% if location.country %}, {{ location.country }}{% endif %}
    </div>

    <div class="hero-content">
        <div>
            <h1>{{ weather.current.temperature_2m }}°{{ unit }}</h1>
            <div class="description">{{ weather.description }}</div>
            <div class="feels">
                Feels like {{ weather.current.apparent_temperature }}°{{ unit }}
            </div>
        </div>

        <div class="hero-weather">
            <div class="emoji">{{ weather.emoji }}</div>
            <div class="temp">{{ weather.current.wind_speed_10m }} {{ wind_unit }}</div>
            <div class="feels">Wind speed</div>
        </div>
    </div>
</section>

<section class="section">
    <div class="section-heading">
        <h2>5-day forecast</h2>
        <span>Daily weather outlook</span>
    </div>

    <div class="forecast">
    {% for day in weather.days %}
        <div class="day-card">
            <div class="day-name">{{ day.name }}</div>
            <div class="day-emoji">{{ day.emoji }}</div>
            <div class="day-temp">{{ day.high }}°</div>
            <div class="day-low">{{ day.low }}°</div>
            <div class="range"></div>
            <div class="rain-chance">💧 {{ day.rain }}%</div>
        </div>
    {% endfor %}
    </div>
</section>

<section class="section">
    <div class="section-heading">
        <h2>Today's details</h2>
        <span>Current conditions</span>
    </div>

    <div class="details-grid">
        <div class="detail-card">
            <span class="detail-icon">💧</span>
            <div class="detail-title">Humidity</div>
            <div class="detail-value">{{ weather.current.relative_humidity_2m }}%</div>
        </div>

        <div class="detail-card">
            <span class="detail-icon">🌬️</span>
            <div class="detail-title">Wind</div>
            <div class="detail-value">{{ weather.current.wind_speed_10m }} {{ wind_unit }}</div>
        </div>

        <div class="detail-card">
            <span class="detail-icon">🌡️</span>
            <div class="detail-title">Pressure</div>
            <div class="detail-value">{{ weather.current.pressure_msl }} hPa</div>
        </div>

        <div class="detail-card">
            <span class="detail-icon">☁️</span>
            <div class="detail-title">Cloud cover</div>
            <div class="detail-value">{{ weather.current.cloud_cover }}%</div>
        </div>

        <div class="detail-card">
            <span class="detail-icon">☔</span>
            <div class="detail-title">Precipitation</div>
            <div class="detail-value">{{ weather.current.precipitation }} mm</div>
        </div>

        <div class="detail-card">
            <span class="detail-icon">🌤️</span>
            <div class="detail-title">UV index max</div>
            <div class="detail-value">{{ weather.uv }}</div>
        </div>
    </div>
</section>

<section class="section">
    <div class="section-heading">
        <h2>Sunrise & sunset</h2>
        <span>Local time</span>
    </div>

    <div class="sun-card">
        <div class="sun-item">
            <small>🌅 Sunrise</small>
            <strong>{{ weather.sunrise }}</strong>
        </div>
        <div class="sun-item">
            <small>🌇 Sunset</small>
            <strong>{{ weather.sunset }}</strong>
        </div>
    </div>
</section>

{% endif %}

<div class="footer">
    WeatherWise · Weather data from Open-Meteo
</div>

</main>
</div>

<script>
const cityInput = document.getElementById("cityInput");
const suggestions = document.getElementById("suggestions");
const recentList = document.getElementById("recentList");
const currentLocationEmoji = document.getElementById("currentLocationEmoji");
const currentLocationTemp = document.getElementById("currentLocationTemp");
const currentLocationDescription = document.getElementById("currentLocationDescription");
const currentLocationName = document.getElementById("currentLocationName");
const requestLocationButton = document.getElementById("requestLocationButton");
const selectedUnit = {{ unit|tojson }};

// Request device GPS only after the visitor clicks the button.
// Modern browsers require HTTPS (or localhost) for geolocation.
function loadCurrentLocationWeather() {
    if (!window.isSecureContext && location.hostname !== "localhost") {
        currentLocationDescription.textContent = "Location permission needs a secure website";
        currentLocationName.textContent = "Open this app using HTTPS to request GPS location";
        return;
    }

    if (!navigator.geolocation) {
        currentLocationDescription.textContent = "Location is not supported by this browser";
        currentLocationName.textContent = "Try a modern browser with location enabled";
        return;
    }

    requestLocationButton.disabled = true;
    requestLocationButton.textContent = "Requesting location...";
    currentLocationDescription.textContent = "Waiting for location permission";
    currentLocationName.textContent = "Please allow location access in your browser";

    navigator.geolocation.getCurrentPosition(async position => {
        const { latitude, longitude } = position.coords;
        const params = new URLSearchParams({
            lat: latitude,
            lon: longitude,
            unit: selectedUnit
        });

        try {
            const response = await fetch("/api/current-weather?" + params.toString());
            if (!response.ok) throw new Error("Weather request failed");
            const data = await response.json();

            currentLocationEmoji.textContent = data.emoji;
            currentLocationTemp.textContent = data.temperature + "°" + selectedUnit;
            currentLocationDescription.textContent = data.description;
            currentLocationName.textContent = "Weather at your device's GPS location";
            requestLocationButton.textContent = "Refresh my location";
        } catch (error) {
            currentLocationDescription.textContent = "Could not load local weather";
            currentLocationName.textContent = "Please try again";
            requestLocationButton.textContent = "Try again";
        } finally {
            requestLocationButton.disabled = false;
        }
    }, error => {
        if (error.code === 1) {
            currentLocationDescription.textContent = "Location permission was denied";
            currentLocationName.textContent = "Allow location in browser site settings, then try again";
        } else if (error.code === 2) {
            currentLocationDescription.textContent = "Your location is unavailable";
            currentLocationName.textContent = "Check your device's location/GPS setting";
        } else {
            currentLocationDescription.textContent = "Location request timed out";
            currentLocationName.textContent = "Try again with location services enabled";
        }
        requestLocationButton.textContent = "Try again";
        requestLocationButton.disabled = false;
    }, {
        enableHighAccuracy: false,
        timeout: 15000,
        maximumAge: 300000
    });
}

requestLocationButton.addEventListener("click", loadCurrentLocationWeather);

let searchTimer;

cityInput.addEventListener("input", () => {
    clearTimeout(searchTimer);

    const query = cityInput.value.trim();

    if (query.length < 2) {
        suggestions.style.display = "none";
        return;
    }

    searchTimer = setTimeout(async () => {
        try {
            const response = await fetch(
                "/api/search?q=" + encodeURIComponent(query)
            );
            const data = await response.json();

            suggestions.innerHTML = "";

            if (!data.results || data.results.length === 0) {
                suggestions.style.display = "none";
                return;
            }

            data.results.forEach(place => {
                const button = document.createElement("button");
                button.className = "suggestion";

                const parts = [
                    place.name,
                    place.admin1,
                    place.country
                ].filter(Boolean);

                button.textContent = parts.join(", ");

                button.addEventListener("click", () => {
                    cityInput.value = parts.join(", ");
                    suggestions.style.display = "none";
                    cityInput.form.submit();
                });

                suggestions.appendChild(button);
            });

            suggestions.style.display = "block";
        } catch (error) {
            suggestions.style.display = "none";
        }
    }, 300);
});

document.addEventListener("click", event => {
    if (!event.target.closest(".search-wrap")) {
        suggestions.style.display = "none";
    }
});

let recent = [];

try {
    recent = JSON.parse(localStorage.getItem("weatherRecent") || "[]");
} catch (error) {
    recent = [];
}

const currentCity = {{ location.name|tojson if location else '""' }};

if (currentCity) {
    recent = [
        currentCity,
        ...recent.filter(city => city !== currentCity)
    ].slice(0, 5);

    localStorage.setItem("weatherRecent", JSON.stringify(recent));
}

recentList.innerHTML = "";

if (recent.length === 0) {
    recentList.innerHTML =
        '<span class="location-line">Search a city to save it here</span>';
} else {
    recent.forEach(city => {
        const button = document.createElement("button");
        button.className = "recent-city";
        button.textContent = city;

        button.addEventListener("click", () => {
            cityInput.value = city;
            cityInput.form.submit();
        });

        recentList.appendChild(button);
    });
}
</script>
</body>
</html>
"""


@app.route("/")
def index():
    city = request.args.get("city", "").strip()
    unit = request.args.get("unit", "C").upper()

    if unit not in ("C", "F"):
        unit = "C"

    location = None
    weather = None
    error = None

    if city:
        try:
            location = get_location(city)

            if not location:
                error = "We couldn't find that place. Try a city name."

            else:
                data = get_weather(location, unit)
                current = data["current"]
                daily = data["daily"]

                description, emoji = get_weather_description(
                    current["weather_code"]
                )

                days = []

                for i, date in enumerate(daily["time"]):
                    day_description, day_emoji = get_weather_description(
                        daily["weather_code"][i]
                    )

                    days.append({
                        "name": format_day(date),
                        "emoji": day_emoji,
                        "high": round(daily["temperature_2m_max"][i]),
                        "low": round(daily["temperature_2m_min"][i]),
                        "rain": daily["precipitation_probability_max"][i]
                    })

                weather = {
                    "current": current,
                    "description": description,
                    "emoji": emoji,
                    "days": days,
                    "uv": daily["uv_index_max"][0],
                    "sunrise": format_time(daily["sunrise"][0]),
                    "sunset": format_time(daily["sunset"][0])
                }

        except requests.RequestException:
            error = "Weather service is temporarily unavailable. Please try again."
        except (KeyError, IndexError, TypeError, ValueError):
            error = "Weather data could not be processed. Please try again."

    wind_unit = "mph" if unit == "F" else "km/h"

    return render_template_string(
        PAGE,
        location=location,
        weather=weather,
        unit=unit,
        wind_unit=wind_unit,
        error=error
    )


@app.route("/api/current-weather")
def current_location_weather():
    try:
        latitude = float(request.args.get("lat", ""))
        longitude = float(request.args.get("lon", ""))
        unit = request.args.get("unit", "C").upper()

        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            return jsonify({"error": "Invalid coordinates"}), 400

        if unit not in ("C", "F"):
            unit = "C"

        data = get_weather({"latitude": latitude, "longitude": longitude}, unit)
        current = data["current"]
        description, emoji = get_weather_description(current["weather_code"])

        return jsonify({
            "temperature": round(current["temperature_2m"], 1),
            "description": description,
            "emoji": emoji
        })

    except (TypeError, ValueError):
        return jsonify({"error": "Latitude and longitude are required"}), 400
    except requests.RequestException:
        return jsonify({"error": "Weather service is unavailable"}), 503
    except (KeyError, IndexError):
        return jsonify({"error": "Weather data could not be processed"}), 503


@app.route("/api/search")
def search():
    query = request.args.get("q", "").strip()

    if len(query) < 2:
        return jsonify({"results": []})

    try:
        response = requests.get(
            GEOCODING_URL,
            params={
                "name": query,
                "count": 5,
                "language": "en",
                "format": "json"
            },
            timeout=10
        )
        response.raise_for_status()

        return jsonify({
            "results": response.json().get("results", [])
        })

    except requests.RequestException:
        return jsonify({"results": []}), 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
