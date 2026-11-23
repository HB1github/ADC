#!/usr/bin/env bash
# Recherche-Bericht in einem Schritt (Host, Iteration 8): Quellen holen -> Agent `research` fasst zusammen -> Agent `qm` prueft die
# Zusammenfassung gegen die Quellen (fehlende Quellen, Widersprueche) -> bericht.md. Alles lokal (T0), auditiert.
# Aufruf: adc-report.sh "Thema" ["Wikipedia-Titel"]    Ergebnis: ~/Projekte/adc-research/<thema>-<Zeit>/bericht.md
set -euo pipefail
export ADC_NO_BRAIN=1  # oeffentliche Quellen: keine Second-Brain-Treffer einmischen
[ $# -ge 1 ] || { echo "Aufruf: $0 \"Thema\" [\"Wikipedia-Titel\"]"; exit 2; }
HERE=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
TOPIC=$1; WIKI=${2:-$1}
LOG=$(mktemp)
"$HERE/adc-research.sh" "$TOPIC" "$WIKI" > "$LOG" || { cat "$LOG"; rm -f "$LOG"; exit 1; }
OUT=$(sed -n 's/^[0-9]* Quellen in //p' "$LOG" | head -1)
rm -f "$LOG"
[ -s "$OUT/ergebnis.md" ] || { echo "Keine Zusammenfassung erzeugt (blockiert? siehe Audit)."; exit 1; }
echo "Pruefung durch qm ..." >&2
cp "$OUT/ergebnis.md" "$OUT/00-zusammenfassung-zu-pruefen.md"
mapfile -t FILES < <(find "$OUT" -maxdepth 1 -name '*.md' ! -name ergebnis.md ! -name bericht.md ! -name pruefung.md | sort | head -10)
"$HERE/adc-task.sh" qm "${FILES[@]}" > "$OUT/pruefung.md" || echo "Hinweis: Pruefung nicht erzeugt"
{
  echo "# Recherchebericht: $TOPIC"
  echo
  echo "Erstellt $(date +%F) mit ADC (lokal, Modelle laut ADR-0031). **Entwurf: Zahlen, Quellen und Aussagen vor Verwendung pruefen.**"
  echo "Quellen: nur arXiv-Abstracts und Wikipedia-Artikelanfang (siehe \`WEBRECHERCHE.md\`), keine Volltexte."
  echo
  echo "## Zusammenfassung (Agent research)"
  echo
  sed -e '1,/^$/{/^# research/d}' "$OUT/ergebnis.md"
  echo
  echo "## Pruefung gegen die Quellen (Agent qm)"
  echo
  [ -s "$OUT/pruefung.md" ] && sed -e '1,/^$/{/^# qm/d}' "$OUT/pruefung.md" || echo "(keine Pruefung vorhanden)"
  echo
  echo "## Quellenliste"
  for f in "$OUT"/arxiv-*.md "$OUT"/wikipedia-*.md; do
    [ -f "$f" ] && printf -- '- %s (%s)\n' "$(sed -n '1s/^# //p' "$f")" "$(sed -n 's/^URL: //p' "$f")"
  done
} > "$OUT/bericht.md"
echo "Bericht: $OUT/bericht.md"
