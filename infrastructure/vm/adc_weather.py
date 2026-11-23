"""Wettervorhersage aus Open-Meteo (Host, Iteration 8). Nur Standardbibliothek, ohne Modell, keine Schluessel.
Orte per Open-Meteo-Geocoding, Vorhersage per Open-Meteo-Forecast (offen, nicht kommerzielle Nutzung). Es gehen nur Ortsname und
Koordinaten nach aussen. Aufruf: adc_weather.py "Ort" [heute|morgen|uebermorgen|woche]"""
import json
import sys
import urllib.parse
import urllib.request

UA = "adc-research/1.0 (local research helper)"
WMO = {0: "klar", 1: "ueberwiegend klar", 2: "teils bewoelkt", 3: "bedeckt", 45: "Nebel", 48: "Reifnebel", 51: "leichter Nieselregen",
       53: "Nieselregen", 55: "starker Nieselregen", 56: "gefrierender Niesel", 57: "starker gefrierender Niesel", 61: "leichter Regen",
       63: "Regen", 65: "starker Regen", 66: "gefrierender Regen", 67: "starker gefrierender Regen", 71: "leichter Schneefall",
       73: "Schneefall", 75: "starker Schneefall", 77: "Schneegriesel", 80: "leichte Regenschauer", 81: "Regenschauer",
       82: "heftige Regenschauer", 85: "Schneeschauer", 86: "starke Schneeschauer", 95: "Gewitter", 96: "Gewitter mit Hagel",
       99: "starkes Gewitter mit Hagel"}
DAYS = {"heute": (0, 1), "morgen": (1, 2), "uebermorgen": (2, 3), "woche": (0, 7)}


def get(url: str) -> dict:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30) as r:
        return json.load(r)


def geocode(name: str) -> dict | None:
    q = urllib.parse.urlencode({"name": name, "count": 1, "language": "de", "format": "json"})
    res = get(f"https://geocoding-api.open-meteo.com/v1/search?{q}").get("results") or []
    return res[0] if res else None


def render(place: str, daily: dict, day: str) -> str:
    a, b = DAYS.get(day, (0, 3))
    rows = ["| Tag | Wetter | Tief | Hoch | Regen | Regenwahrsch. | Wind max. |", "|---|---|---:|---:|---:|---:|---:|"]
    for i in range(a, min(b, len(daily["time"]))):
        rows.append(f"| {daily['time'][i]} | {WMO.get(daily['weather_code'][i], 'Code ' + str(daily['weather_code'][i]))} | "
                    f"{daily['temperature_2m_min'][i]:.0f} C | {daily['temperature_2m_max'][i]:.0f} C | {daily['precipitation_sum'][i]:.1f} mm | "
                    f"{daily['precipitation_probability_max'][i] or 0:.0f} % | {daily['wind_speed_10m_max'][i]:.0f} km/h |")
    return f"**Wettervorhersage {place}** (Open-Meteo, rechnerisch ohne Sprachmodell, Modellvorhersage ohne Gewaehr)\n\n" + "\n".join(rows) + "\n"


def weather(location: str, day: str = "") -> str:
    g = geocode(location)
    if not g:
        return f"Den Ort '{location}' habe ich nicht gefunden. Bitte Ortsnamen pruefen (z. B. 'Muenchen')."
    q = urllib.parse.urlencode({"latitude": g["latitude"], "longitude": g["longitude"], "timezone": "auto", "forecast_days": 7,
                                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,"
                                         "precipitation_probability_max,wind_speed_10m_max"})
    place = f"{g['name']} ({g.get('admin1', '')}, {g.get('country', '')})".replace(" (, )", "")
    return render(place, get(f"https://api.open-meteo.com/v1/forecast?{q}")["daily"], day)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print(weather(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""))
