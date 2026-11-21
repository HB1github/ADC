"""Rotiert das Board-Passwort (VM, nur Dummy-/Testinstanz): meldet sich mit dem alten Passwort aus ~/adc-wp6/board.pw an,
aendert es ueber die Better-Auth-Schnittstelle auf ein zufaelliges neues und schreibt es (0600) in dieselbe Datei.
Zeigt nie ein Passwort an. Das neue Passwort wird erst in `board.pw.new` abgelegt (kein Aussperren bei Fehlern).
Danach auf dem Host in die Zwischenablage:  ssh ... 'cat ~/adc-wp6/board.pw' | tr -d '\n' | xsel -ib   (dann `xsel -c`).
"""
import http.cookiejar
import json
import os
import secrets
import string
import sys
import urllib.error
import urllib.request
from pathlib import Path

PWF = str(Path.home() / "adc-wp6" / "board.pw")
EMAIL = "board@adc.invalid"
BASE, ORIGIN = "http://localhost:3100", "http://localhost:3100"

def client():
    jar = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    def call(path, data):
        r = urllib.request.Request(BASE + path, method="POST", data=json.dumps(data).encode(),
                                   headers={"Content-Type": "application/json", "Origin": ORIGIN})
        try:
            with op.open(r, timeout=30) as x:
                return x.status, x.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
    return call

old = Path(PWF).read_text().strip()
alphabet = string.ascii_letters + string.digits
new = "".join(secrets.choice(alphabet) for _ in range(32)) + secrets.choice("!#%+-=") + str(secrets.randbelow(10))
tmp = PWF + ".new"
fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f:
    f.write(new)
call = client()
st, _ = call("/api/auth/sign-in/email", {"email": EMAIL, "password": old})
print("1 Anmeldung mit altem Passwort:", st)
if st != 200:
    os.remove(tmp); sys.exit(1)
st, body = call("/api/auth/change-password", {"currentPassword": old, "newPassword": new, "revokeOtherSessions": False})
print("2 Passwort aendern:", st)
if st != 200:
    os.remove(tmp)
    print("   Antwort (gekuerzt):", body[:120].decode("utf8", "replace").replace(old, "***").replace(new, "***"))
    sys.exit(1)
os.replace(tmp, PWF)
os.chmod(PWF, 0o600)
st_new, _ = client()("/api/auth/sign-in/email", {"email": EMAIL, "password": new})
st_old, _ = client()("/api/auth/sign-in/email", {"email": EMAIL, "password": old})
print("3 Anmeldung mit neuem Passwort:", st_new, "| mit altem Passwort (muss fehlschlagen):", st_old)
sys.exit(0 if st_new == 200 and st_old != 200 else 2)
