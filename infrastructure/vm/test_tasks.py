"""Tests fuer die Kommentarauswahl in adc_tasks (ohne Paperclip)."""
import unittest

from adc_tasks import visible


class T(unittest.TestCase):
    def test_system_comments_hidden_and_chronological(self):
        raw = [
            {"body": "Antwort", "authorUserId": "u", "createdAt": "2026-11-23T18:08:44Z"},
            {"body": "Paperclip exhausted the bounded origin", "createdAt": "2026-11-23T18:08:04Z"},
            {"body": "Frage", "authorUserId": "u", "createdAt": "2026-11-23T18:06:59Z"},
            {"body": "Agent", "authorAgentId": "a", "createdAt": "2026-11-23T18:06:08Z"},
        ]
        self.assertEqual(visible(raw), ["Agent", "Frage", "Antwort"])


if __name__ == "__main__":
    unittest.main()
