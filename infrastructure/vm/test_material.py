"""Tests fuer Material (Anhaenge, Projektpfade): Freigabe-/Sperrliste und Zerlegung, ohne Modell und ohne VM."""
import unittest
from pathlib import Path

from adc_material import allowed, chunks, extract_paths

H = Path.home()


class T(unittest.TestCase):
    def test_denied_paths(self):
        for p in (H / "adc-secrets/brave.key", H / "Projekte/X/.env", H / "Projekte/X/.git/config", H / "Projekte/X/data.db",
                  H / ".ssh/id_ed25519", Path("/etc/passwd"), H / "Projekte/X/.venv/lib/x.py", H / "Projekte/X/passwort-secret.txt"):
            self.assertFalse(allowed(p), str(p))
        self.assertTrue(allowed(H / "Projekte/MARKETS-git/README.md"))
        self.assertTrue(allowed(H / "Downloads/Trading/Trading_Prompt.jpeg"))

    def test_extract_paths_only_existing_and_allowed(self):
        self.assertEqual(extract_paths("siehe /home/hb/Projekte/gibt-es-nicht-xyz und /etc/passwd und ~/adc-secrets/brave.key"), [])

    def test_chunks(self):
        c = chunks("a" * 5000 + "\n\n" + "b" * 100 + "\n\n" + "c" * 50)
        self.assertTrue(all(len(x) <= 3600 for x in c))
        self.assertEqual("".join(x.replace("\n", "") for x in c), "a" * 5000 + "b" * 100 + "c" * 50)


if __name__ == "__main__":
    unittest.main()
