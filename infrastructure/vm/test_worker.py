"""Tests fuer die Aufgaben-Zuordnung des ADC-Workers (ohne VM, ohne Netz)."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import ClassVar
from unittest import mock

import adc_worker
from adc_worker import extract_urls, followup_kind, is_worker_comment, route


class T(unittest.TestCase):
    def test_news_for_research(self):
        self.assertEqual(route("research", "Kannst Du mir die heutigen wichtigsten Nachrichten recherchieren?", "", [])[0], "news")
        self.assertEqual(route("research", "Schlagzeilen von heute", "", [])[0], "news")

    def test_report_with_topic(self):
        self.assertEqual(route("research", "Recherche: quantum machine learning", "", []), ("report", "quantum machine learning"))
        self.assertEqual(route("research", "Bericht - post-quantum cryptography", "", [])[0], "report")

    def test_chart_task_and_title_cleanup(self):
        self.assertEqual(route("research", "Bitcoin Preis Diagramm 2020-2026", "", []), ("chart", "2020 2026"))
        self.assertEqual(route("research", "Recherche: Historical BTC Preis Diagramm 2021 bis 2024, Assignee research", "", []),
                         ("chart", "2021 2024"))
        self.assertEqual(route("research", "Recherche: quantum machine learning, Assignee research", "", []),
                         ("report", "quantum machine learning"))

    def test_followup_verify_btc(self):
        cs = ["**research (ADC-Worker, lokal, Entwurf: bitte pruefen)**\n\n**BTC/USD 2020-2026** ...", "Vergleiche und verifiziere mit anderen Quellen wie coinmarkcap.com"]
        self.assertEqual(followup_kind("Bitcoin Preis Diagramm 2020-2026", cs), ("verify", "2020 2026"))
        self.assertEqual(followup_kind("Recherche: quantum", ["**research (ADC-Worker)**\n\nBericht", "Mach das nochmal schoener"]),
                         ("unsupported", ""))

    def test_worker_comment_detection(self):
        self.assertTrue(is_worker_comment("research", "**research (ADC-Worker, lokal)**\n\nText"))
        self.assertFalse(is_worker_comment("research", "Vergleiche bitte"))

    def test_links_task(self):
        kind, arg = route("research", "Wie ist die Lage?", "Quellen: https://example.org/a, https://example.org/b.\nBitte vergleichen.", [])
        self.assertEqual(kind, "links")
        self.assertIn("https://example.org/b", arg)
        self.assertEqual(extract_urls("Siehe (https://x.de/p?q=1). Und https://x.de/p?q=1!"), ["https://x.de/p?q=1"])
        self.assertEqual(route("qm", "Pruefe", "https://example.org/a", [])[0], "unsupported")

    def test_news_only_for_research(self):
        self.assertEqual(route("qm", "Nachrichten pruefen", "", [])[0], "unsupported")

    def test_text_task_with_description(self):
        kind, arg = route("ceo", "Lieferantenwechsel", "Der Pilot startet am 3. Dezember und senkt die Stueckkosten um vier Prozent. " * 2, [])
        self.assertEqual(kind, "text")
        self.assertIn("Lieferantenwechsel", arg)

    def test_short_task_unsupported(self):
        self.assertEqual(route("project_management", "Mach mal", "", [])[0], "unsupported")
        self.assertEqual(route("research", "Hallo", "kurz", [])[0], "unsupported")


class Delivery(unittest.TestCase):
    """Erledigt ist eine Aufgabe erst, wenn das Ergebnis angekommen ist (SSH/Audit/Agent sind ersetzt)."""

    task: ClassVar[dict] = {"id": "t1", "identifier": "ADC-1", "role": "qm", "title": "T", "description": "d", "comments": []}

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.failing: set[str] = set()
        self.calls: list[str] = []
        self.runs = 0

        def vm(*args):
            cmd = args[2] if len(args) > 2 else args[0]
            self.calls.append(cmd)
            out = json.dumps([self.task]) if cmd == "list" else ""
            return subprocess.CompletedProcess(args, 1 if cmd in self.failing else 0, out, "kaputt")

        def handle(_task):
            self.runs += 1
            return True, "Ergebnis", "done"

        for name, value in (("vm", vm), ("handle", handle), ("audit", lambda *a: True),
                            ("STATE", Path(d.name) / "state.json")):
            p = mock.patch.object(adc_worker, name, value)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(adc_worker.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, "", ""))
        p.start()
        self.addCleanup(p.stop)

    def test_failed_comment_is_retried_and_status_untouched(self):
        self.failing = {"comment"}
        adc_worker.once()
        self.assertNotIn("status", self.calls)
        self.failing = set()
        adc_worker.once()
        adc_worker.once()
        self.assertEqual(self.runs, 2)

    def test_permanent_failure_stops_after_three_attempts(self):
        self.failing = {"comment"}
        for _ in range(6):
            adc_worker.once()
        self.assertEqual(self.runs, 3)

    def test_failed_status_does_not_post_twice(self):
        self.failing = {"status"}
        with mock.patch("sys.stderr") as err:
            adc_worker.once()
            adc_worker.once()
        self.assertEqual(self.calls.count("comment"), 1)
        self.assertIn("Status", "".join(str(c.args[0]) for c in err.write.call_args_list))


if __name__ == "__main__":
    unittest.main()
