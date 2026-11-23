"""Tests fuer Absichtserkennung (Schema-Pruefung, ohne Modell), Wetterdarstellung und Zuordnung im Worker."""
import unittest
from unittest import mock

from adc_intent import normalize
from adc_weather import render
from adc_websearch import extract_text, safe_url, usage_ok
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

    def test_web_intent_normalizes_query(self):
        n = normalize({"intent": "web", "query": "Finale gestern Sieger <script>"})
        self.assertEqual(n["intent"], "web")
        self.assertNotIn("<", n["query"])

    def test_websearch_text_extraction_and_ssrf_guard(self):
        t = extract_text("<html><head><style>x{}</style></head><body><nav>Menue lang genug fuer Filter ok</nav>"
                         "<p>Ein ausreichend langer Absatz mit Inhalt.</p><script>var a=1;</script><p>kurz</p></body></html>")
        self.assertEqual(t, "Ein ausreichend langer Absatz mit Inhalt.")
        for u in ("http://127.0.0.1:3100/", "http://localhost/x", "http://10.0.0.5/", "http://192.168.1.1/", "file:///etc/passwd", "ftp://example.org/"):
            self.assertFalse(safe_url(u), u)

    def test_usage_limits(self):
        import tempfile
        from pathlib import Path
        f = Path(tempfile.mkdtemp()) / "u.json"
        for _ in range(25):
            self.assertTrue(usage_ok(f, "2026-11-23")[0])
        self.assertFalse(usage_ok(f, "2026-11-23")[0])   # Tageslimit
        self.assertTrue(usage_ok(f, "2026-11-24")[0])    # naechster Tag
        f.write_text('{"2026-11-01": 450, "2026-11-02": 450}')
        self.assertFalse(usage_ok(f, "2026-11-25")[0])   # Monatslimit
        self.assertTrue(usage_ok(f, "2026-12-01")[0])    # neuer Monat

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
        with mock.patch("adc_worker.web_answer", return_value=(False, "keine Websuche", "cancelled")) as web:  # kein Netzzugriff im Test
            self.assertFalse(dispatch_intent(task, {"intent": "chart", "asset": "unbekanntercoin"})[0])
            web.assert_called_once()
        self.assertTrue(normalize({"intent": "chart", "asset": "gold", "year_to": 2026, "forecast": True})["forecast"])
        self.assertFalse(normalize({"intent": "chart", "asset": "gold", "forecast": "ja"})["forecast"])


if __name__ == "__main__":
    unittest.main()


class AssetTests(unittest.TestCase):
    def test_asset_mapping_and_formatting(self):
        from adc_marketdata import COINS, SILVER_NAMES, analyze, report
        self.assertIn("eth", COINS)
        self.assertIn("silber", SILVER_NAMES)
        self.assertIsNone(report("unbekanntercoin", 2020, 2026))
        import datetime
        pts = [(datetime.date(2025, 1, 15), 43.5), (datetime.date(2025, 6, 15), 50.25), (datetime.date(2025, 12, 15), 44.32)]
        text, _ = analyze(pts, 2025, 2025, "Silber")
        self.assertIn("44.32", text)
        self.assertIn("43.50", text)
        text, _ = analyze([(datetime.date(2025, 1, 15), 60000.0), (datetime.date(2025, 12, 15), 90000.0)], 2025, 2025, "BTC")
        self.assertIn("90,000", text)
