# Freigabeplan: Ollama auf dem Host (Tier 0)

Stand 2026-11-20. Status: **zur Freigabe durch Hakan**. Quelle: `research/03_MODELL_ROUTING_MATRIX.md`.

## Ist-Stand (gelesen, nichts verändert)
- [FAKT] Ollama 0.40.16 ist auf dem Host **bereits installiert** (`/usr/local/bin/ollama`, systemd-Dienst `ollama` aktiv seit 22:29, vermutlich von Hakan selbst) und hört nur auf `127.0.0.1:11434`.
- [FAKT] CUDA-Runner (`cuda_v12`, `cuda_v13`) liegen unter `/usr/local/lib/ollama`. Treiber 550.163.01, RTX 3080 10 GiB, aktuell 256 MiB belegt.
- [FAKT] Es sind noch keine Modelle geladen (`ollama list` leer).
- [FAKT] Die VM erreicht Ollama über `http://10.0.2.2:11434` (QEMU-User-Netz, Host-Loopback). Getestet, Antwort `{"version":"0.40.16"}`. Es ist keine Bridge-Bindung und kein Öffnen für das LAN nötig.
- [OFFEN] Ob Ollama die GPU tatsächlich nutzt: erst nach dem ersten Modell-Load prüfbar (`ollama ps`, `nvidia-smi`). Das Journal ist für `hb` nicht lesbar (keine Gruppe `adm`). Die Warnung „No NVIDIA/AMD GPU“ stammte aus der VM und ist dort erwartet.
- [OFFEN] Gilt `CUDA 12.4` (nvidia-smi) mit `cuda_v13`-Runnern? Ollama wählt den passenden Runner selbst. Zu prüfen.

## Zweck
Lokale Inferenz für Datenklassen ab `Confidential` (verlässt den Rechner nie), plus Embeddings. Läuft auf dem Host, weil nur dort die GPU nutzbar ist.

## Schritte (alle benötigen deine Freigabe)
1. **Dienst härten (Host, sudo):** Drop-in `/etc/systemd/system/ollama.service.d/adc.conf`:
   ```
   [Service]
   Environment="OLLAMA_HOST=127.0.0.1:11434"
   Environment="OLLAMA_KEEP_ALIVE=5m"
   Environment="OLLAMA_MAX_LOADED_MODELS=1"
   Environment="OLLAMA_NO_CLOUD=1"
   ```
   danach `sudo systemctl daemon-reload && sudo systemctl restart ollama`.
2. **Modelle laden (Download, ca. 6,6 GB + 3 GB + 1,2 GB):** `ollama pull qwen3.5:9b`, `ollama pull qwen3.5:4b`, `ollama pull bge-m3`. [OFFEN] Namen/Größen laut Matrix, vor dem Pull mit `ollama pull` real aufzulösen; Lizenzen prüfen.
3. **GPU-Check:** `ollama run qwen3.5:9b "ok"`, dann `ollama ps` (soll `100% GPU` zeigen) und `nvidia-smi`. Tokens/s und VRAM als Messwerte in `research/03_MODELL_ROUTING_MATRIX.md` nachtragen.
4. **VM-Anbindung testen:** aus der VM `curl http://10.0.2.2:11434/api/tags`. Die VM-eigene Ollama-Installation wird nicht genutzt (CPU-only) und kann mit `sudo systemctl disable --now ollama` abgeschaltet werden.

## Risiko
- Download großer Modelle (Disk: 1,7 TB frei, unkritisch).
- Ollama hat keine eigene Authentifizierung. Schutz: Bindung nur an Loopback. Jeder lokale Prozess auf dem Host (und die VM über 10.0.2.2) kann es nutzen. Die ADC-Policy-Schicht (`adc-core`) entscheidet später, wer welche Datenklasse schicken darf.
- GPU-Last/VRAM: `MAX_LOADED_MODELS=1` und `KEEP_ALIVE=5m` begrenzen das. Das Display läuft auf derselben GPU, bei VRAM-Knappheit kann die Oberfläche ruckeln.
- Treiber werden nicht verändert.

## Kosten
Keine (Strom, Download).

## Rollback
- Drop-in löschen und `daemon-reload && restart`.
- Modelle entfernen: `ollama rm <name>`.
- Dienst ganz abschalten: `sudo systemctl disable --now ollama`.
- Deinstallation (falls gewünscht): Binary `/usr/local/bin/ollama`, `/usr/local/lib/ollama`, `/etc/systemd/system/ollama.service`, Nutzer `ollama` und `/usr/share/ollama` entfernen.

## Entscheidung
Hakan: [x] Schritte 1–4 freigegeben (2026-11-20)  [ ] nur Schritt 1  [ ] abgelehnt

## Ausführungsstand (2026-11-20)
- [FAKT] Schritt 2: `qwen3.5:9b` (6,6 GB) geladen. `qwen3.5:4b` und `bge-m3` lädt Hakan selbst.
- [FAKT] Schritt 3: `ollama ps` zeigt `100% GPU`, 5,6 GB, Kontext 4096; `nvidia-smi` 6814/10240 MiB belegt (inkl. Display). Kurztest (≈2 Ausgabetokens): 165,9 tok/s, Ladezeit 3,3 s. [OFFEN] Wert wegen winziger Stichprobe nicht belastbar, echter Benchmark in Iteration 1.
- [FAKT] Schritt 4: VM erreicht `http://10.0.2.2:11434/api/tags`, Modell sichtbar.
- [FAKT] Schritt 1: Drop-in von Hakan ausgeführt; `systemctl show` bestätigt `OLLAMA_HOST=127.0.0.1:11434`, `KEEP_ALIVE=5m`, `MAX_LOADED_MODELS=1`, `NO_CLOUD=1`. Modelle `qwen3.5:4b`, `bge-m3` von Hakan geladen; `bge-m3` liefert 1024 Dimensionen.
