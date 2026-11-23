# Testplan Rollenmodell mit zweitem Konto (ADR-0029)

Stand 2026-11-22. Ziel: Pruefen, dass ein zweites Konto die Rollen `viewer` und `operator` wirklich nur mit den erlaubten Rechten bekommt (bisher nur auf Unit-Ebene belegt, `docs/iteration-6/ABNAHMEPROTOKOLL.md` AK-Z). Nur Dummy-Daten, nur in der VM. Konto, Passwort und Einladungslink legt **Hakan** an und gibt sie nie in Chat, Repo oder Logs (`docs/GEBRAUCHSANWEISUNG.md`).

Voraussetzung: VM laeuft, Paperclip antwortet (`curl http://127.0.0.1:3100/api/health` in der VM: `status ok`, Stand 2026-11-22 erfuellt), Tunnel offen (`ssh -i ~/.ssh/adc_vm_key -L 3100:127.0.0.1:3100 -p 2223 deb@127.0.0.1`).

## Schritte (Hakan)
1. In Paperclip (Browser `http://127.0.0.1:3100`, Board-Konto) ein zweites Konto einladen. Der genaue Menuepfad fuer Einladungen ist [OFFEN] (Sign-up ist absichtlich zu, ADR-0026); in der Paperclip-Oberflaeche unter Nutzer/Mitglieder nachsehen. Passwort nur im Passwortmanager ablegen.
2. In einem zweiten Browserprofil (oder privatem Fenster) mit dem neuen Konto anmelden. Der Eintrag in `allowedUserIds` und `operatorUserIds` bleibt zunaechst **leer** fuer dieses Konto: es ist dann `viewer`.
3. Test **viewer** (Matrix unten). Danach die User-ID des zweiten Kontos in der Plugin-Konfiguration unter `operatorUserIds` eintragen (Seite `/ADC/adc-control` oder Plugin-Einstellungen) und die Matrix als **operator** wiederholen.
4. Ergebnis je Zeile mit ok oder Abweichung festhalten und mir geben; ich trage es ins Abnahmeprotokoll ein. Danach die ID wieder aus `operatorUserIds` entfernen oder das Konto sperren.

## Erwartung (aus `humanroles.ts`, ADR-0029)
| Aktion | viewer | operator | admin (Hakan) |
|---|---|---|---|
| Seiten ansehen (Agenten, Audit, Second Brain, Entscheidungen) | ja | ja | ja |
| Agent pausieren / deaktivieren | nein (`role_insufficient`, Knopf fehlt) | ja, ohne Token | ja |
| Anfrage ablehnen | nein | ja, ohne Token | ja |
| Kill-Switch | nein | ja | ja |
| Freigeben (Passkey-Token) | nein | nein | ja |
| Agent aktivieren / fortsetzen | nein | nein | ja |
| Passkey einrichten, Konfiguration aendern | nein | nein | ja |

Zusatzprobe: Aufruf einer verbotenen Aktion direkt ueber die Plugin-API ohne Knopf (z. B. Freigeben als operator) muss serverseitig mit `role_insufficient` oder `user_not_allowed` abgelehnt werden; jede Aktion, auch die abgelehnte, soll im Audit-Log stehen (`adc-core audit verify` bleibt gruen).

## Ergebnis viewer (2026-11-22, Konto `viewer@adc.invalid`, Firefox, getrennt vom Board-Konto)
| Pruefung | Ergebnis |
|---|---|
| Steuerung `/ADC/adc-control`: Rolle, Knoepfe | ok: "Betrachter (nur lesen)", keine Knoepfe Pausieren/Kill-Switch, Daten sichtbar |
| Entscheidungen `/ADC/adc-decisions` | ok: bei beiden Anfragen "Nur lesen", kein Freigeben/Ablehnen |
| Direktaufruf Plugin-API als viewer: `deny`, `approve`, `agent-pause` (Scheinwerte) | ok: alle `user_not_allowed`, keine Wirkung |
| Kill-Switch per API | nicht aufgerufen (haette bei Fehler alle Agenten pausiert) |

**Befund (Konfiguration, nicht Code):** Die Paperclip-Mitgliedsrolle `viewer` sperrt jede Nicht-GET-Anfrage (`authz.ts`: "Viewer access is read-only"). Das ADC-Plugin liest seine Seiten per POST (`/plugins/<id>/data/...`); ein Konto mit Paperclip-Rolle `viewer` bekommt dort 403 und sieht keine ADC-Seiten. Weitere Menschen brauchen in Paperclip deshalb die Mitgliedsrolle `operator`; die ADC-Rolle (viewer/operator/admin) kommt allein aus der Plugin-Konfiguration (`allowedUserIds`, `operatorUserIds`). Ein Konto ohne Eintrag dort ist ADC-viewer.

Aufbau der Messung: Sign-up wurde fuer das Anlegen des Kontos kurz geoeffnet (`PAPERCLIP_AUTH_DISABLE_SIGN_UP=false`) und danach wieder geschlossen (Probe: `EMAIL_PASSWORD_SIGN_UP_DISABLED`). 
## Ergebnis operator (2026-11-22, gleiches Konto, `operatorUserIds` gesetzt)
| Pruefung | Ergebnis |
|---|---|
| Anzeige "Deine Rolle: Operator (pausieren, ablehnen, Kill-Switch)" | ok |
| Pausieren `research` und `qm` ohne Token | ok (beide pausiert, `control_action pause`, Akteur das operator-Konto, Grund "Rollentest operator"; urspruenglich war nur `qm` geplant) |
| Freigeben, Fortsetzen, Passkey einrichten per Plugin-API (Scheinwerte) | ok: `role_insufficient`, keine Wirkung |
| Entscheidungen: kein neues `hitl_approved` durch den operator | ok |
| Wiederinbetriebnahme durch Admin per Passkey (Seite "ADC Agenten", "Aktivieren ...", "Mit Passkey bestaetigen") | ok: `hitl_approved` method passkey + `control_action resume`, Kette `OK: 83 entries verified` |

**Weitere Befunde:**
1. Die Seite "ADC Steuerung" bietet beim Fortsetzen nur den Terminal-Token; der Passkey-Weg steht nur auf "ADC Agenten" ("Aktivieren ..."). Uneinheitlich, kein Sicherheitsproblem. Vorschlag: Passkey-Knopf auch auf der Steuerungsseite (Plugin-Aenderung, nur mit Hakans Wort).
2. Paperclip-Einstellung "AI feedback sharing" hat noch keinen Wert; fuer ADC "Don't allow" setzen (Board-Konto, Hakan).
3. Die Plugin-Konfiguration heisst im Formular nicht beschriftet; Felder stehen ueber ihrer Beschreibung (operatorUserIds = leeres Feld ueber "Operatoren duerfen ..."). Plugin-ID und Plugin-Einstellungen: `/<KUERZEL>/company/settings/instance/plugins` -> "Configure".

**Aufgeraeumt (Hakan, 2026-11-23):** Testkonto `viewer@adc.invalid` entfernt, `operatorUserIds` geleert, Paperclip "AI feedback sharing" auf "Don't allow" gestellt. Urspruenglicher Hinweis: operator-ID wieder aus `operatorUserIds` entfernen oder Konto sperren; Sign-up ist geschlossen (geprueft). Das Testkonto `viewer@adc.invalid` und `~/adc-secrets/paperclip-viewer.pw` bleiben nur, solange sie gebraucht werden.

## Passkey-Test Pausieren/Fortsetzen (Hakan, 2026-11-23, Board-Konto)
| Pruefung | Ergebnis |
|---|---|
| Seite "ADC Agenten": Pausieren (`qm`, `research`) | ok, ohne Token/Passkey (vorsichtige Aktion, Design); `control_action pause` (Nr. 84, 85) |
| Seite "ADC Agenten": Aktivieren mit Passkey (beide Agenten) | ok: `hitl_approved` method `passkey` + `control_action resume` (Nr. 86-89), Kette `OK: 89 entries verified` |
| Seite "ADC Steuerung": neuer Passkey-Knopf im Fortsetzen-Dialog | eingebaut (Commit `cbfc6cd`), in der VM gebaut; Klicktest dort noch offen |

**Befund:** Die eigenen Pause-/Fortsetzen-Knoepfe von Paperclip (Seite Agents/Dashboard) kennen weder Token noch Passkey und schreiben keinen `control_action`-Eintrag. Das Gate gilt nur fuer die ADC-Seiten. Fuer das Board-Konto (Hakan als Eigentuemer) akzeptiert; Schliessen braechte einen Eingriff in Paperclip (Snapshot und Hakans Wort noetig).
