"""Sperre fuer Messlaeufe: die Produktionskette (<instanz>/run/audit.db) ist tabu."""
import os
import sys
from pathlib import Path


def require_eval_db(db: str) -> None:
    parts = Path(os.path.realpath(os.path.expanduser(db))).parts
    if parts[-2:] == ("run", "audit.db"):
        sys.exit(f"{db}: Produktionskette. Messlaeufe brauchen eine eigene Audit-Datenbank mit eigenem Schluessel, "
                 "z. B. eval/audit.db und eval/audit.key.")
