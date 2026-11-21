# ADR-0024: Agenten-Isolation und Credential-Broker (Entwurf, Spike 1-2)

- Status: `proposed` (Entwurf, kein Produktivbetrieb)
- Verantwortlicher (Entscheider): Hakan (alleiniger HITL-Entscheider)
- Datum: 2026-11-21
- Messung: QEMU-VM `adc-vm` (Debian 13, Kernel 6.12, 6 vCPU, 16 GiB), je 1-5 Laeufe, keine Statistik, nur Groessenordnung. Rootless Podman ist in der VM nicht installiert und nicht gemessen.

## 1. Kontext

Agenten fuehren Tools aus (Shell, Python, Browser) und duerfen weder Netz noch Credentials direkt erreichen (ARCHITECTURE.md: Sandbox -> Tool-Broker -> PDP/Audit). Zu entscheiden: Isolationsebene je Agentenlauf und Ort der Credential-Haltung.

## 2. Optionen (Isolation)

| Option | Start (Messung) | Overhead | Netz | Bewertung |
|---|---|---|---|---|
| A: bubblewrap (`--unshare-all`, ro-Bind /usr, tmpfs) | 2-3 ms, 1,9 MB RSS | minimal | keines (eigener netns, nur lo) | schnell, aber Rechte/Seccomp/cgroup-Limits muessen selbst gebaut werden; gleicher Kernel |
| B: Docker/OCI haertet (`--network none --read-only --cap-drop ALL --no-new-privileges --pids-limit --memory --user 65534`) | 124-184 ms (alpine:3.20, Image lokal) | dockerd ca. 99 MB RSS (Daemon als root) | keines (Test: "Network unreachable"), Rootfs read-only, uid 65534 bestaetigt | zuverlaessige Limits/seccomp/AppArmor-Profil (cgroup v2); Daemon = privilegierter Angriffspunkt |
| C: rootless Podman | nicht gemessen | - | - | wie B ohne Root-Daemon; Paket in VM nachzuinstallieren, offen |
| D: VM je Agent (microVM/QEMU) | nicht gemessen | Boot Sekunden, RAM je VM mehrere hundert MB | per Konfig | staerkste Isolation (eigener Kernel), teuer; fuer Hochrisiko-Tools (Browser, Code von Dritten) |

## 3. Entscheidungsvorschlag [ANNAHME]

Gestufte Isolation nach Tool-Risiko: Standard-Tools in C (rootless Podman, Fallback B), Tools mit Fremdcode/Browser in D; A nur fuer interne, vertrauenswuerdige Hilfsprozesse. Vor Festlegung: C in der VM installieren und messen, Escape-Eigenschaften nur per Konfig-Review (keine Angriffstests).

## 4. Credential-Broker (Entwurf)

- Sandbox hat nie Klartext-Credentials und kein Netz; Zugriff nur ueber den Broker-Socket (adc-core) mit Aufruf `tool, args, run_id`.
- Broker: PDP-Pruefung (Datenklasse, Tier, HITL-Regel), Credential aus Secret-Store (`/home/hb/adc-secrets`-Muster, ausserhalb Repo) nur im Broker-Prozess, Request im Namen des Agenten, Antwort gefiltert (Secret-Scan) zurueck, Audit-Eintrag mit Hash statt Klartext (vorhandene Audit-Kette).
- Kurzlebige, auf Tool/Scope begrenzte Tokens statt Langzeit-Keys; Rotation ohne Agent-Aenderung.
- Egress nur Broker -> erlaubte Ziele (Allowlist); entspricht offener Entscheidung "Egress erzwingen" (BLOCKER.md).

## 5. Offen / Risiken

- Podman-Messung, microVM-Messung, Seccomp-Profil-Review fehlen.
- Docker-Daemon-Root-Risiko (B), gemeinsamer Kernel (A-C).
- Broker ist noch nicht implementiert; `classify` noch nicht in `Router::route` verdrahtet.
- Entscheidung fuer ADR-0001 (Spike-Gate G7) bleibt bei Hakan.
