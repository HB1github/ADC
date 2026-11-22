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
