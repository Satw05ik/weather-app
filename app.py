
import os
import json
import urllib.parse
import urllib.request

from flask import Flask, request, render_template_string

app = Flask(__name__)

DEFAULT_CITY = os.environ.get("CITY", "London")


def fetch_json(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "WeatherWise/1.0"}
    )

    with urllib.request.urlopen(req, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def get_weather_description(code):
    weather_codes = {
        0: ("Clear sky", "☀️"),
        1: ("Mainly clear", "🌤️"),
        2: ("Partly cloudy", "⛅"),
        3: ("Overcast", "☁️"),
        45: ("Foggy", "🌫️"),
        48: ("Rime fog", "🌫️"),
        51: ("Light drizzle", "🌦️"),
        53: ("Drizzle", "🌦️"),
        55: ("Heavy drizzle", "🌧️"),
        56: ("Freezing drizzle", "🌧️"),
        57: ("Freezing drizzle", "🌧️"),
        61: ("Light rain", "🌧️"),
        63: ("Rain", "🌧️"),
        65: ("Heavy rain", "🌧️"),
        66: ("Freezing rain", "🌧️"),
        67: ("Freezing rain", "🌧️"),
        71: ("Light snow", "🌨️"),
        73: ("Snow", "🌨️"),
        75: ("Heavy snow", "❄️"),
        77: ("Snow grains", "❄️"),
        80: ("Rain showers", "🌦️"),
        81: ("Rain showers", "🌧️"),
        82: ("Heavy showers", "⛈️"),
        85: ("Snow showers", "🌨️"),
        86: ("Heavy snow showers", "❄️"),
        95: ("Thunderstorm", "⛈️"),
        96: ("Thunderstorm with hail", "⛈️"),
        99: ("Thunderstorm with hail", "⛈️"),
    }

    return weather_codes.get(code, ("Weather", "🌤️"))


def get_weather(city):
    # Find the city's latitude and longitude
    encoded_city = urllib.parse.quote(city)

    geo_url = (
        "https://geocoding-api.open-meteo.com/v1/search"
        f"?name={encoded_city}&count=1&language=en&format=json"
    )

    geo_data = fetch_json(geo_url)
    results = geo_data.get("results", [])

    if not results:
        raise ValueError("City not found. Please try another city.")

    location = results[0]
    latitude = location["latitude"]
    longitude = location["longitude"]

    city_name = location["name"]
    country = location.get("country", "")

    # Get current weather and forecast
    weather_url = (
        "https://api.open-meteo.com/v1/forecast"
        f"?latitude={latitude}"
        f"&longitude={longitude}"
        "&current=temperature_2m,relative_humidity_2m,"
        "apparent_temperature,is_day,precipitation,"
        "weather_code,wind_speed_10m"
        "&daily=weather_code,temperature_2m_max,"
        "temperature_2m_min,precipitation_probability_max,"
        "sunrise,sunset,uv_index_max"
        "&timezone=auto&forecast_days=6"
    )

    data = fetch_json(weather_url)

    current = data["current"]
    daily = data["daily"]

    description, icon = get_weather_description(
        current["weather_code"]
    )

    forecast = []

    for index in range(len(daily["time"])):
        code = daily["weather_code"][index]
        forecast_description, forecast_icon = (
            get_weather_description(code)
        )

        forecast.append({
            "date": daily["time"][index],
            "icon": forecast_icon,
            "description": forecast_description,
            "max": round(daily["temperature_2m_max"][index]),
            "min": round(daily["temperature_2m_min"][index]),
            "rain": daily["precipitation_probability_max"][index],
        })

    return {
        "city": city_name,
        "country": country,
        "temperature": round(current["temperature_2m"]),
        "feels_like": round(current["apparent_temperature"]),
        "humidity": current["relative_humidity_2m"],
        "wind": round(current["wind_speed_10m"]),
        "precipitation": current["precipitation"],
        "description": description,
        "icon": icon,
        "forecast": forecast,
        "sunrise": daily["sunrise"][0][-5:],
        "sunset": daily["sunset"][0][-5:],
        "uv": daily["uv_index_max"][0],
    }


HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport"
          content="width=device-width, initial-scale=1.0">

    <title>WeatherWise | Weather, beautifully</title>

    <meta name="theme-color" content="#10182b">

    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect"
          href="https://fonts.gstatic.com" crossorigin>

    <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap"
          rel="stylesheet">

    <style>
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }

        body {
            min-height: 100vh;
            color: #f5f7ff;
            font-family: 'DM Sans', sans-serif;
            background:
                radial-gradient(ellipse at 15% 10%,
                    rgba(65, 101, 190, .22), transparent 40%),
                radial-gradient(ellipse at 85% 80%,
                    rgba(94, 66, 171, .18), transparent 40%),
                #10182b;
            padding: 32px 20px 24px;
        }

        .container {
            max-width: 1080px;
            margin: auto;
        }

        header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 20px;
            margin-bottom: 42px;
        }

        .brand {
            display: flex;
            align-items: center;
            gap: 12px;
        }

        .brand-icon {
            width: 44px;
            height: 44px;
            display: grid;
            place-items: center;
            border-radius: 15px;
            background: linear-gradient(135deg, #739bff, #8c78e8);
            font-size: 23px;
            box-shadow: 0 8px 28px rgba(104, 130, 255, .25);
        }

        .brand-name {
            font-family: 'Manrope', sans-serif;
            font-size: 22px;
            font-weight: 800;
            letter-spacing: -1px;
        }

        .brand-name span {
            color: #8daaff;
        }

        .tagline {
            color: #8995b3;
            font-size: 13px;
            margin-top: 3px;
        }

        .live {
            display: flex;
            align-items: center;
            gap: 8px;
            color: #a8b4d0;
            font-size: 13px;
        }

        .live-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: #65d9a1;
            box-shadow: 0 0 12px #65d9a1;
        }

        .search-wrap {
            margin-bottom: 28px;
        }

        .search-form {
            display: flex;
            max-width: 560px;
            margin: auto;
            padding: 7px;
            gap: 8px;
            border: 1px solid rgba(255,255,255,.09);
            background: rgba(255,255,255,.045);
            border-radius: 18px;
            backdrop-filter: blur(20px);
        }

        .search-form input {
            flex: 1;
            min-width: 0;
            padding: 14px 16px;
            border: 0;
            outline: none;
            background: transparent;
            color: white;
            font: inherit;
            font-size: 15px;
        }

        .search-form input::placeholder {
            color: #7e8aa8;
        }

        .search-form button {
            border: 0;
            border-radius: 13px;
            padding: 0 22px;
            color: white;
            background: linear-gradient(135deg, #668df6, #806de0);
            font: inherit;
            font-weight: 600;
            cursor: pointer;
            transition: transform .2s, opacity .2s;
        }

        .search-form button:hover {
            transform: translateY(-1px);
            opacity: .92;
        }

        .error {
            text-align: center;
            color: #ffb4b4;
            margin: 14px 0;
            font-size: 14px;
        }

        .weather-card {
            position: relative;
            overflow: hidden;
            display: grid;
            grid-template-columns: 1.2fr .8fr;
            gap: 24px;
            padding: 42px;
            border: 1px solid rgba(255,255,255,.1);
            border-radius: 30px;
            background:
                linear-gradient(135deg,
                    rgba(100, 131, 207, .17),
                    rgba(255,255,255,.035));
            box-shadow: 0 30px 80px rgba(0,0,0,.16);
            backdrop-filter: blur(25px);
        }

        .weather-card::before {
            content: "";
            position: absolute;
            width: 360px;
            height: 360px;
            right: -100px;
            top: -160px;
            border-radius: 50%;
            background: rgba(117, 143, 255, .12);
            filter: blur(60px);
            pointer-events: none;
        }

        .location-label {
            color: #aab6d2;
            font-size: 14px;
            letter-spacing: .4px;
        }

        .location {
            font-family: 'Manrope', sans-serif;
            font-size: clamp(28px, 4vw, 42px);
            font-weight: 800;
            letter-spacing: -1.8px;
            margin-top: 8px;
        }

        .condition {
            color: #b4c0dc;
            font-size: 16px;
            margin-top: 8px;
        }

        .temperature {
            font-family: 'Manrope', sans-serif;
            font-size: clamp(82px, 12vw, 142px);
            font-weight: 500;
            letter-spacing: -9px;
            line-height: 1.1;
            margin-top: 20px;
        }

        .temperature span {
            color: #9bb6ff;
            font-weight: 400;
        }

        .feels {
            color: #aab6d2;
            font-size: 14px;
            margin-top: 10px;
        }

        .weather-visual {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            position: relative;
            z-index: 1;
        }

        .weather-icon {
            font-size: clamp(100px, 15vw, 170px);
            filter: drop-shadow(0 20px 30px rgba(0,0,0,.2));
            animation: float 5s ease-in-out infinite;
        }

        .weather-visual-label {
            color: #d2dcf5;
            font-size: 15px;
            margin-top: 12px;
        }

        @keyframes float {
            0%, 100% { transform: translateY(0); }
            50% { transform: translateY(-10px); }
        }

        .section-heading {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin: 34px 0 18px;
        }

        .section-heading h2 {
            font-family: 'Manrope', sans-serif;
            font-size: 20px;
            font-weight: 700;
            letter-spacing: -.5px;
        }

        .section-heading span {
            color: #8491b0;
            font-size: 13px;
        }

        .details-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 14px;
        }

        .detail-card {
            padding: 22px;
            border-radius: 22px;
            border: 1px solid rgba(255,255,255,.075);
            background: rgba(255,255,255,.045);
            transition: transform .2s, background .2s;
        }

        .detail-card:hover {
            transform: translateY(-3px);
            background: rgba(255,255,255,.075);
        }

        .detail-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
            color: #9ba8c7;
            font-size: 13px;
        }

        .detail-icon {
            font-size: 19px;
        }

        .detail-value {
            font-family: 'Manrope', sans-serif;
            font-size: 27px;
            font-weight: 700;
            margin-top: 18px;
            letter-spacing: -.7px;
        }

        .detail-unit {
            color: #8794b2;
            font-size: 13px;
            margin-left: 3px;
            font-weight: 500;
        }

        .forecast-grid {
            display: grid;
            grid-template-columns: repeat(6, 1fr);
            gap: 12px;
        }

        .forecast-card {
            text-align: center;
            padding: 22px 12px;
            border-radius: 20px;
            border: 1px solid rgba(255,255,255,.07);
            background: rgba(255,255,255,.035);
            transition: transform .2s, background .2s;
        }

        .forecast-card:hover {
            transform: translateY(-3px);
            background: rgba(255,255,255,.07);
        }

        .forecast-day {
            color: #aeb9d4;
            font-size: 13px;
            font-weight: 600;
        }

        .forecast-icon {
            font-size: 31px;
            margin: 18px 0;
        }

        .forecast-temps {
            font-size: 15px;
            font-weight: 700;
        }

        .forecast-temps span {
            color: #8290ae;
            font-weight: 500;
            margin-left: 5px;
        }

        .forecast-rain {
            color: #819eea;
            font-size: 12px;
            margin-top: 12px;
        }

        .sun-card {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 18px;
            padding: 24px;
            margin-top: 24px;
            border-radius: 22px;
            border: 1px solid rgba(255,255,255,.07);
            background: rgba(255,255,255,.035);
        }

        .sun-item {
            display: flex;
            align-items: center;
            gap: 14px;
        }

        .sun-icon {
            width: 44px;
            height: 44px;
            display: grid;
            place-items: center;
            border-radius: 15px;
            background: rgba(255,255,255,.07);
            font-size: 21px;
        }

        .sun-label {
            color: #8d9ab8;
            font-size: 12px;
        }

        .sun-time {
            font-family: 'Manrope', sans-serif;
            font-size: 19px;
            font-weight: 700;
            margin-top: 4px;
        }

        footer {
            text-align: center;
            color: #697694;
            font-size: 12px;
            margin-top: 38px;
        }

        footer strong {
            color: #9aa8c8;
            font-weight: 600;
        }

        @media (max-width: 760px) {
            body {
                padding: 22px 14px;
            }

            header {
                margin-bottom: 28px;
            }

            .tagline {
                display: none;
            }

            .weather-card {
                grid-template-columns: 1fr;
                padding: 28px;
                gap: 10px;
                border-radius: 25px;
            }

            .weather-visual {
                flex-direction: row;
                justify-content: flex-start;
                gap: 15px;
            }

            .weather-icon {
                font-size: 70px;
            }

            .weather-visual-label {
                margin: 0;
            }

            .temperature {
                font-size: 90px;
                margin-top: 12px;
            }

            .details-grid {
                grid-template-columns: repeat(2, 1fr);
                gap: 10px;
            }

            .detail-card {
                padding: 18px;
            }

            .detail-value {
                font-size: 24px;
            }

            .forecast-grid {
                grid-template-columns: repeat(3, 1fr);
                gap: 10px;
            }

            .forecast-card {
                padding: 18px 8px;
            }

            .forecast-icon {
                margin: 12px 0;
            }
        }

        @media (max-width: 380px) {
            .brand-name {
                font-size: 19px;
            }

            .live {
                font-size: 11px;
            }

            .weather-card {
                padding: 22px;
            }

            .temperature {
                font-size: 78px;
            }
        }
    </style>
</head>

<body>
<div class="container">

    <header>
        <div class="brand">
            <div class="brand-icon">☀</div>
            <div>
                <div class="brand-name">Weather<span>Wise</span></div>
                <div class="tagline">A clearer view of your day</div>
            </div>
        </div>

        <div class="live">
            <span class="live-dot"></span>
            Live weather
        </div>
    </header>

    <div class="search-wrap">
        <form class="search-form" method="GET">
            <input
                type="text"
                name="city"
                placeholder="Search any city..."
                value="{{ city }}"
                aria-label="Search city"
                required
            >
            <button type="submit">Search</button>
        </form>

        {% if error %}
            <div class="error">{{ error }}</div>
        {% endif %}
    </div>

    {% if weather %}
    <section class="weather-card">
        <div>
            <div class="location-label">CURRENT WEATHER</div>

            <h1 class="location">
                {{ weather.city }}
                {% if weather.country %}
                    <span style="color:#9aa8c8;font-size:20px">
                        {{ weather.country }}
                    </span>
                {% endif %}
            </h1>

            <div class="condition">{{ weather.description }}</div>

            <div class="temperature">
                {{ weather.temperature }}<span>°</span>
            </div>

            <div class="feels">
                Feels like {{ weather.feels_like }}°C
            </div>
        </div>

        <div class="weather-visual">
            <div class="weather-icon">{{ weather.icon }}</div>
            <div class="weather-visual-label">
                {{ weather.description }}
            </div>
        </div>
    </section>

    <div class="section-heading">
        <h2>Today's highlights</h2>
        <span>Weather details</span>
    </div>

    <section class="details-grid">
        <div class="detail-card">
            <div class="detail-top">
                Humidity
                <span class="detail-icon">💧</span>
            </div>
            <div class="detail-value">
                {{ weather.humidity }}<span class="detail-unit">%</span>
            </div>
        </div>

        <div class="detail-card">
            <div class="detail-top">
                Wind speed
                <span class="detail-icon">🌬️</span>
            </div>
            <div class="detail-value">
                {{ weather.wind }}<span class="detail-unit">km/h</span>
            </div>
        </div>

        <div class="detail-card">
            <div class="detail-top">
                UV index
                <span class="detail-icon">☀️</span>
            </div>
            <div class="detail-value">
                {{ weather.uv }}<span class="detail-unit">UV</span>
            </div>
        </div>

        <div class="detail-card">
            <div class="detail-top">
                Precipitation
                <span class="detail-icon">🌧️</span>
            </div>
            <div class="detail-value">
                {{ weather.precipitation }}<span class="detail-unit">mm</span>
            </div>
        </div>
    </section>

    <div class="section-heading">
        <h2>Next 6 days</h2>
        <span>Daily forecast</span>
    </div>

    <section class="forecast-grid">
        {% for day in weather.forecast %}
        <div class="forecast-card">
            <div class="forecast-day">
                {% if loop.first %}
                    Today
                {% else %}
                    {{ day.date[5:] }}
                {% endif %}
            </div>

            <div class="forecast-icon">{{ day.icon }}</div>

            <div class="forecast-temps">
                {{ day.max }}°
                <span>{{ day.min }}°</span>
            </div>

            <div class="forecast-rain">
                💧 {{ day.rain }}%
            </div>
        </div>
        {% endfor %}
    </section>

    <section class="sun-card">
        <div class="sun-item">
            <div class="sun-icon">🌅</div>
            <div>
                <div class="sun-label">Sunrise</div>
                <div class="sun-time">{{ weather.sunrise }}</div>
            </div>
        </div>

        <div class="sun-item">
            <div class="sun-icon">🌇</div>
            <div>
                <div class="sun-label">Sunset</div>
                <div class="sun-time">{{ weather.sunset }}</div>
            </div>
        </div>
    </section>
    {% endif %}

    <footer>
        Made with care by <strong>WeatherWise</strong>
        · Weather data by Open-Meteo
    </footer>

</div>
</body>
</html>
"""


@app.route("/")
def home():
    city = request.args.get("city", DEFAULT_CITY).strip()
    weather = None
    error = None

    if not city:
        city = DEFAULT_CITY

    try:
        weather = get_weather(city)
    except Exception:
        error = (
            "We couldn't find weather for that city. "
            "Please check the city name and try again."
        )

    return render_template_string(
        HTML,
        city=city,
        weather=weather,
        error=error
    )


@app.route("/health")
def health():
    return {"status": "healthy"}, 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
