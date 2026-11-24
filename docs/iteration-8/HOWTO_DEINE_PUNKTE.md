# Howto: deine drei Punkte, einer nach dem anderen

Stand 2026-11-24. Alle Befehle sind geprüft; der Terminal-Token-Ablauf wurde mit Wegwerf-Schlüsseln und einer Wegwerf-DB komplett durchgespielt (`hitl-request` → `sign-approval` → `approve` → zweiter Versuch `REJECTED: replay`). Vorher immer:

```bash
tools/todo.sh
```

Zeigt VM, Paperclip, Broker, Audit-Kette, Binary-Hash und ob die Dienste laufen.

---

## Punkt 1 – H6: Terminal-Token-Test

**Was geprüft wird:** dass ein Freigabe-Token, den du mit deinem Schlüssel im Terminal erzeugst, in der echten Instanz angenommen wird – genau einmal – und signiert in der Kette steht.

**Ausgangslage (geprüft 2026-11-24):**
- `~/adc-secrets/hakan_approver.seed` existiert, und der daraus abgeleitete Public Key ist identisch mit `SECURITY/keys/hakan_approver.pub.hex` (Präfix `0e875a9876fccf37`).
- Der Server prüft gegen `~/adc-wp1b/run/demo-approver.pub` – der Dateiname ist historisch, der Inhalt ist dein Approver-Key (gleiches Präfix).
- Offene HITL-Anfragen in der Produktivkette: `demo-1`, `demo-2` (Altlast aus Iteration 4, 21.11.) und `h6-token-test` (angelegt 2026-11-24, seq 588, `diff_hash sha256:8da2274e…`).
- Korrektur zu einer früheren Fehlmeldung: ein Export mit `--limit 400` zeigt nur die letzten 400 Einträge; die Demo-Anfragen lagen außerhalb und wurden deshalb zunächst als „0 offen" gezählt. Für Bestandsaufnahmen `--limit 1000` verwenden.

### 1.1 Test-Anfrage anlegen

**Bereits erledigt** (2026-11-24, seq 588):

```bash
ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 \
  '~/adc-wp1b/bin/adc-core hitl-request --db ~/adc-wp1b/run/audit.db \
     --audit-key-file ~/adc-wp1b/run/audit.key \
     --id h6-token-test --author agent:research \
     --action "H6-Test: Freigabe per Terminal-Token" \
     --class Restricted --tier T0 --policy "HITL, Token vom Approver" --risk low'
# -> {"diff_hash":"sha256:8da2274ebc4de64af2739dccd1691eefd5fd4b452e59a0fda59f090d6c4eaf61","issue_id":"h6-token-test"}
```

Nach `Aktualisieren` im Browser steht sie unter den offenen Anfragen (Klassifizierung: Risiko **niedrig**, Klasse Restricted, Tier T0).
Die Anfrage bleibt in der Kette – Append-only, nicht löschbar, so wie `demo-1`/`demo-2` aus Iteration 4.

**Aufräumen der Demo-Altlast (optional, ohne Token):** `demo-1` und `demo-2` sind aus Iteration 4 und blockieren nichts. In der Liste **Ablehnen …** mit Begründung „Demo aus Iteration 4, aufgeräumt" – Ablehnen senkt Risiko und braucht keinen Token. Löschen geht nicht (Kette), nur entscheiden.

### 1.2 Anfrage im Browser öffnen

1. Tunnel, falls nicht offen: `ssh -i ~/.ssh/adc_vm_key -L 3100:localhost:3100 -p 2223 deb@127.0.0.1`
2. `http://localhost:3100/ADC/adc-decisions` öffnen (nicht `127.0.0.1` – WebAuthn/Passkey braucht `localhost`, der Token-Weg funktioniert mit beidem).
3. **Aktualisieren** klicken. Es sollten drei offene Anfragen stehen: `demo-1` (hoch), `demo-2` (niedrig) und `h6-token-test` (niedrig).

### 1.3 Token erzeugen (dein Schlüssel, nur per stdin)

Im Repo-Ordner: im Dialog den grauen Kasten aufklappen, `--issue` und `--diff-hash` übernehmen:

```bash
ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 \
  "~/adc-wp1b/bin/adc-core sign-approval --issue 'h6-token-test' \
     --diff-hash 'sha256:…' --approver hakan --ttl-secs 900 --key-stdin" \
  < ~/adc-secrets/hakan_approver.seed \
  | tee /tmp/token.json | python3 -m json.tool >/dev/null && echo JSON_OK
```

`JSON_OK` heißt: Token ist gültig geformt. Der Schlüssel wird nur gelesen, nie ausgegeben und nie in die VM kopiert. Der Token gilt 15 Minuten und **genau einmal**.

### 1.4 Einfügen und bestätigen

1. `cat /tmp/token.json` – eine einzige Zeile `{"approver":"hakan",…,"v":1}`. Komplett kopieren (ohne Prompt, ohne Zeilenumbruch).
2. Ins Feld **Token** einfügen, Begründung eintragen (mind. 5 Zeichen, z. B. „H6-Abnahme Terminal-Token").
3. **Bestätigen** → Anfrage steht auf „freigegeben".
4. `rm /tmp/token.json`.

### 1.5 Prüfen (Pflichtteil des Tests)

```bash
ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 \
  '~/adc-wp1b/bin/adc-core audit-export --db ~/adc-wp1b/run/audit.db \
     --pubkey-file ~/adc-wp1b/run/audit.pub --limit 20' \
| python3 -c '
import json,sys
d=json.load(sys.stdin)
print("verify:", d["verify"]["ok"], d["verify"]["entries"])
for e in sorted(d["events"], key=lambda x:x["seq"]):
    if e["event_type"].startswith("hitl_"): print(e["seq"], e["event_type"], e["actor"])
'
```

Erwartung: `verify: True`, ein `hitl_approved` mit `actor` = `hakan` bzw. `board:<id>`, und davor `hitl_request`.

**Negativprobe (gehört dazu):** denselben Token ein zweites Mal einfügen → Meldung „Token schon benutzt" / `REJECTED: replay`, kein zweiter `hitl_approved`-Eintrag.

### 1.6 Ergebnis festhalten

In `docs/iteration-8/ABNAHMEPROTOKOLL.md` (Zeile AK-R) und `docs/iteration-8/NACHTLAUF.md` „Ergebnis für Hakan": „H6 Terminal-Token-Test am <Datum> bestanden, Eintrag seq <n>, Replay abgelehnt". Damit ist der letzte AK-R-Rest außer gitleaks/npm zu.

**Nur-CLI-Variante** (ohne Browser, prüft denselben Verifikationspfad, den das Plugin nutzt):

```bash
ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 \
  "~/adc-wp1b/bin/adc-core approve --db ~/adc-wp1b/run/audit.db \
     --audit-key-file <(cat ~/adc-wp1b/run/audit.key) \
     --approver-pubkey-file ~/adc-wp1b/run/demo-approver.pub --approver-id hakan \
     --issue 'h6-token-test' --diff-hash 'sha256:…' --author agent:research --token-stdin" \
  < /tmp/token.json
```

Erwartung `APPROVED: h6-token-test`. Der Browser-Test bleibt der eigentliche Abnahmeschritt, weil er die Oberfläche mitprüft.

### 1.7 Ergebnis 2026-11-24 (abgenommen, Terminal-Token)

| Prüfung | Beleg |
|---|---|
| Anfrage | seq 592 `hitl_request`, `h6-token-test-2`, `diff_hash sha256:69c3b0ff…` |
| Token signiert | `sign-approval … --key-stdin < ~/adc-secrets/hakan_approver.seed`, `nonce 3cb9eb87…` |
| Freigabe | seq 593 `hitl_approved`, `actor hakan`, gleicher `diff_hash`, gleicher `nonce` |
| Replay | zweiter `approve` mit demselben Token -> `REJECTED: replay`, Exit 1, seq 594 `hitl_rejected` (nur als abgewiesener Versuch gelistet, Status bleibt „freigegeben") |
| Kette | `OK: 594 entries verified` |

Damit sind **beide** Wege abgenommen: Passkey (`h6-token-test`, seq 591) und Terminal-Token (`h6-token-test-2`, seq 593). Unterscheidungsmerkmal in der Kette: der Token-Weg schreibt `nonce`, der Passkey-Weg `method: "passkey"`.

**Bequemer Weg für das nächste Mal:** `tools/h6-approve.sh <issue_id>` erledigt Suchen, Signieren, Freigeben, Replay-Probe und Kettenprüfung in einem Aufruf (`--nur-token` zeigt nur den Token für den Browser).

---

## Punkt 2 – Holdout 14

**Ziel:** die volle Pipeline (Regeln + Probes + `gemma4:e4b`) einmal gegen ein frisches, versiegeltes Holdout messen – der saubere Abschluss von AK-O.

### 2.1 Umfang und Labeler festlegen (deine Entscheidung)

- **Entschieden (Hakan, 2026-11-24): 600 Fälle**, Quoten und Ablauf in `HOLDOUT14_LABELING.md`.
- Zwei Labeler nach ADR-0025, strittige Fälle werden vorab ausgeschlossen und separat berichtet (`tools/holdout-merge-labels.py`).
- Wichtig: Der Satz darf **nicht** aus vorhandenen Dev-Sets zusammengesetzt werden (`cases_classify*.jsonl` sind alle verbraucht).

### 2.2 Falldatei schreiben

Eine Zeile pro Fall, JSONL:

```json
{"id": "h14-001", "label": "Confidential", "text": "…", "boundary": false}
```

Pflichtfelder: `id` (eindeutig), `label` (Public/Internal/Confidential/Restricted/Secret), `text`.
Gerüst und Fortschrittsprüfung: `tools/holdout14.py scaffold` bzw. `tools/holdout14.py check <datei> --labels`.

### 2.3 Versiegeln (vor der Messung, verpflichtend)

```bash
tools/holdout-seal.sh <faelle.jsonl> --seal docs/iteration-8/HOLDOUT14_SEAL.md
```

Das Skript prüft Pflichtfelder, eindeutige IDs und erlaubte Labels, schreibt sha256, Fallzahl, Verteilung, Git-Stand und den vorab festgelegten Auswertungsbefehl. Ein zweiter Seal wird verweigert (Exit 3) – ein Holdout wird einmal versiegelt.

### 2.4 Lauf einmalig

```bash
tools/todo.sh    # Binaries müssen identisch sein, Kette OK

tools/holdout_pipeline.py --cases <faelle.jsonl> --out /tmp/h14-ergebnis.json \
  --db /home/deb/h14/audit.db --key /home/deb/h14/key.hex \
  --vm --binary /home/deb/adc-wp1b/bin/adc-core --gate
```

- `--vm` ist Pflicht: der Router erlaubt nur `http://10.0.2.100:11434`, vom Host aus käme nur `Restricted` heraus.
- Der Runner bricht bei einem Fehler ab, statt ein Teilergebnis zu schreiben, und warnt, wenn alle Fälle `Restricted` sind (typisch für einen Ausfall).
- Erwartete Laufzeit: 20–60 Minuten für 500–900 Fälle, Kosten null (nur lokal).

### 2.5 Ergebnis

- Gate-Ausgabe (Sicherheits-Gate, obere CP-Schranke, Secret-Unterschreitung) wortgleich in den Seal-Nachtrag schreiben.
- Keine Regel-, Schwellen- oder Prompt-Änderung danach; bei Verfehlung bleibt es eine dokumentierte Verfehlung (wie Holdout 12/13).

---

## Punkt 3 – ADR-0031 bestätigen oder zurückdrehen

**Ist-Stand (geprüft):** ADR-0031 ist `accepted` (Option B), der Router-Default ist `gemma4:e4b` (`Purpose::Default` in `services/adc-core/src/router/classes.rs`), das deployte Binary enthält diesen Stand.

### 3.1 Nur bestätigen (Normalfall)

Keine Code-Änderung nötig. Kurz gegenlesen und in `docs/iteration-8/WIEDEREINSTIEG.md` als bestätigt vermerken:

```bash
sed -n '27,35p' DECISIONS/ADR-0031-modellwahl-je-rolle.md   # Option B + Nachtrag
grep -n 'Self::Default =>' services/adc-core/src/router/classes.rs
```

Steht dort `gemma4:e4b`, ist alles im Soll.

### 3.2 Rückdrehen (nur falls du willst)

1. `Self::Default => "gemma4:e4b"` in `classes.rs` ändern (z. B. wieder `qwen3.5:9b`).
2. Nachtrag im ADR ergänzen (Datum, Grund) – Entscheidungen werden nicht stillschweigend geändert.
3. `tools/ci-local.sh` (Rust + Python), dann Deploy nach `docs/iteration-8/WIEDEREINSTIEG.md` / Skill `adc-betrieb`.
4. Achtung: Bei `MAX_LOADED_MODELS=1` erzwingt jedes andere Modell als das Rollenmodell einen Ladewechsel – das war der ursprüngliche Grund für `gemma4:e4b`.

---

## Reihenfolge, die ich empfehle

1. **Punkt 1 (H6)** – 10 Minuten, schließt den letzten AK-R-Rest, braucht nur deinen Schlüssel und einen Klick.
2. **Punkt 3 (ADR bestätigen)** – 2 Minuten, keine Änderung, nur Vermerk.
3. **Punkt 2 (Holdout 14)** – der große Block; erst wenn du Umfang und Labeler festgelegt hast.
