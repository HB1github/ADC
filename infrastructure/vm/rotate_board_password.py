"""Rotiert das Board-Passwort (Test-/Demoinstanz): meldet sich mit dem alten Passwort an, aendert es ueber die
Better-Auth-Schnittstelle auf ein zufaelliges neues. Es wird nie eine Datei mit dem Passwort angelegt und nichts angezeigt.

Eingabe: altes Passwort als erste Zeile auf stdin. Ausgabe: NUR das neue Passwort auf stdout (Meldungen auf stderr).
Das neue Passwort wird vor der Aenderung ausgegeben; schlaegt die Aenderung fehl, gilt das alte Passwort weiter.
Aufruf auf dem Host (Passwort nur in der Zwischenablage, danach `xsel -c`):
  read -rs OLD; printf '%s\n' "$OLD" | ssh -i ~/.ssh/adc_vm_key -p 2223 deb@127.0.0.1 \
    'python3 ~/adc-wp4b/infrastructure/vm/rotate_board_password.py' | tr -d '\n' | xsel -ib; unset OLD
Umgebung: ADC_PAPERCLIP_URL (Standard http://localhost:3100), ADC_BOARD_EMAIL (Standard board@adc.invalid).
"""
import http.cookiejar
import json
import os
import secrets
import string
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("ADC_PAPERCLIP_URL", "http://localhost:3100")
EMAIL = os.environ.get("ADC_BOARD_EMAIL", "board@adc.invalid")


def client():
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))

    def call(path, data):
        r = urllib.request.Request(BASE + path, method="POST", data=json.dumps(data).encode(),
                                   headers={"Content-Type": "application/json", "Origin": BASE})
        try:
            with op.open(r, timeout=30) as x:
                return x.status
        except urllib.error.HTTPError as e:
            return e.code
    return call


def main() -> int:
    old = sys.stdin.readline().strip()
    if not old:
        print("Fehler: altes Passwort fehlt (erste Zeile auf stdin)", file=sys.stderr)
        return 1
    new = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(32)) + secrets.choice("!#%+-=") + str(secrets.randbelow(10))
    call = client()
    st = call("/api/auth/sign-in/email", {"email": EMAIL, "password": old})
    print(f"1 Anmeldung mit altem Passwort: {st}", file=sys.stderr)
    if st != 200:
        return 1
    sys.stdout.write(new)  # zuerst ausgeben: bricht die Verbindung spaeter ab, geht das neue Passwort nicht verloren
    sys.stdout.flush()
    st = call("/api/auth/change-password", {"currentPassword": old, "newPassword": new, "revokeOtherSessions": False})
    print(f"\n2 Passwort aendern: {st}" + ("" if st == 200 else " - FEHLER, das alte Passwort gilt weiter, Zwischenablage ignorieren"), file=sys.stderr)
    if st != 200:
        return 1
    ok = client()("/api/auth/sign-in/email", {"email": EMAIL, "password": new})
    print(f"3 Anmeldung mit neuem Passwort: {ok}", file=sys.stderr)
    return 0 if ok == 200 else 2


if __name__ == "__main__":
    sys.exit(main())
