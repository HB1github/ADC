"""Tests fuer Absichtserkennung (Schema-Pruefung, ohne Modell), Wetterdarstellung und Zuordnung im Worker."""
import unittest

from adc_intent import normalize
from adc_weather import render
from adc_worker import ASK_PLACE, HELP, dispatch_intent

DAILY = {"time": ["2026-11-23", "2026-11-24", "2026-11-25"], "weather_code": [80, 61, 3], "temperature_2m_max": [3.6, 2.6, 2.0],
         "temperature_2m_min": [1.0, -0.4, -1.2], "precipitation_sum": [0.8, 2.1, 0.0], "precipitation_probability_max": [50, 80, None],
         "wind_speed_10m_max": [12.0, 20.4, 9.0]}


class T(unittest.TestCase):
    def test_normalize_whitelist_and_cleanup(self):
        self.assertEqual(normalize({"intent": "rm -rf /"})["intent"], "unsupported")
        self.assertEqual(normalize("kein objekt")["intent"], "unsupported")
        n = normalize({"intent": "weather", "location": "Koeln; DROP TABLE", "day": "morgen", "year_from": 1950})
        self.assertEqual((n["intent"], n["day"], n["year_from"]), ("weather", "morgen", None))
        self.assertNotIn(";", n["location"])
        self.assertEqual(normalize({"intent": "chart", "asset": "BTC", "year_from": 2021})["year_from"], 2021)
        self.assertIsNone(normalize({"intent": "weather", "day": "irgendwann"})["day"])

    def test_render_single_day_and_week(self):
        t = render("Berlin", DAILY, "morgen")
        self.assertIn("2026-11-24", t)
        self.assertNotIn("2026-11-23", t)
        self.assertIn("Regen", t)
        self.assertEqual(render("Berlin", DAILY, "woche").count("| 2026-"), 3)

    def test_dispatch_help_ask_and_role(self):
        task = {"role": "research", "title": "x", "id": "1", "identifier": "ADC-1"}
        self.assertEqual(dispatch_intent(task, {"intent": "help"}), (True, HELP, "done"))
        ok, text, status = dispatch_intent(task, {"intent": "weather", "location": None, "day": "morgen"})
        self.assertEqual((ok, text, status), (True, ASK_PLACE, "in_progress"))
        ok, text, status = dispatch_intent({**task, "role": "qm"}, {"intent": "news"})
        self.assertFalse(ok)
        self.assertIn("research", text)
        self.assertFalse(dispatch_intent(task, {"intent": "chart", "asset": "eth"})[0])
        self.assertTrue(normalize({"intent": "chart", "asset": "gold", "year_to": 2026, "forecast": True})["forecast"])
        self.assertFalse(normalize({"intent": "chart", "asset": "gold", "forecast": "ja"})["forecast"])


if __name__ == "__main__":
    unittest.main()
