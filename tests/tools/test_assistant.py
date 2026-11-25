import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import assistant as asst
import task_runner as tr
import task_state as ts
import task_store as st


class FakeClient:
    def __init__(self, answer="Treffer A\n\nTreffer B", fail=None):
        self.answer = answer
        self.fail = fail
        self.calls = []

    def call(self, name, arguments):
        self.calls.append((name, arguments))
        if self.fail:
            raise tr.McpError(self.fail)
        return self.answer


def classify_ok(text):
    return "Confidential", "rule_conf"


def classify_high(text):
    return "Restricted", "rule_restricted"


def test_neue_nachricht_legt_aufgabe_an_und_sucht(tmp_path):
    store = st.Store(tmp_path)
    client = FakeClient()
    r = asst.say(store, client, "Zahlungsziel Nord GmbH pruefen", classify=classify_ok,
                 role="finance", max_class="Confidential")
    assert r.ok and r.needs == "model" and r.hits == 2
    task = store.load(r.task_id)
    assert task.cls == "Confidential"
    assert task.role == "finance"
    assert task.steps[0].status == "done"
    assert task.steps[0].tool == "adc_brain_search"
    assert client.calls[0][0] == "adc_brain_search"


def test_quellen_stehen_in_der_antwort(tmp_path):
    store = st.Store(tmp_path)
    answer = (
        "[Internal] 10-Operations/README.md#10-Operations (score 0.412)\nProzesse.\n\n"
        "[Internal] 04-Product/README.md#04-Product (score 0.409)\nProdukte.\n\n"
        "[Internal] 07-People/README.md#07-People (score 0.401)\nPersonen.\n\n"
        "[Internal] 01-Start/README.md#Start (score 0.390)\nStart."
    )
    r = asst.say(store, FakeClient(answer), "Was steht im Rollenmodell", classify=classify_ok,
                 max_class="Confidential")
    assert r.hits == 4 and r.needs == "model"
    assert r.sources == [
        "Internal · 10-Operations/README.md#10-Operations",
        "Internal · 04-Product/README.md#04-Product",
        "Internal · 07-People/README.md#07-People",
    ]
    assert "Quellen: Internal · 10-Operations/README.md#10-Operations" in r.text
    assert "Prozesse" not in r.text
    # Nur Kopfzeilen, kein Notiztext auf der Platte.
    events = (Path(tmp_path) / r.task_id / "events.jsonl").read_text()
    assert "Prozesse" not in events


def test_quellen_format_wird_nicht_erfunden(tmp_path):
    store = st.Store(tmp_path)
    r = asst.say(store, FakeClient("Treffer A\n\nTreffer B"), "Frage", classify=classify_ok,
                 max_class="Confidential")
    assert r.hits == 2 and r.sources is None
    assert "Quellen:" not in r.text


def test_klassengrenze_wird_vor_dem_lauf_geprueft(tmp_path):
    store = st.Store(tmp_path)
    client = FakeClient()
    r = asst.say(store, client, "Gehaltsliste", classify=classify_high, max_class="Internal")
    assert not r.ok and r.reason == "class_exceeds_role" and r.cls == "Restricted"
    assert client.calls == []
    assert store.list() == []


def test_secret_im_text_wird_nicht_verarbeitet(tmp_path):
    store = st.Store(tmp_path)
    client = FakeClient()
    r = asst.say(store, client, "Das Passwort ist geheim123", classify=classify_ok,
                 max_class="Confidential")
    assert not r.ok and r.reason == "secret_in_input"
    assert client.calls == []
    assert store.list() == []


def test_klassifizierung_fehlt_also_keine_arbeit(tmp_path):
    def boom(text):
        raise asst.AssistantError("classify_unavailable")

    store = st.Store(tmp_path)
    r = asst.say(store, FakeClient(), "irgendwas", classify=boom)
    assert not r.ok and r.reason.startswith("classify_failed")
    assert store.list() == []


def test_ohne_broker_kein_scheinerfolg(tmp_path):
    store = st.Store(tmp_path)
    r = asst.say(store, None, "Frage", classify=classify_ok, max_class="Confidential")
    assert not r.ok and r.reason == "broker_unconfigured"
    assert store.list() == []


def test_folgenachricht_haengt_an_bestehender_aufgabe(tmp_path):
    store = st.Store(tmp_path)
    first = asst.say(store, FakeClient(), "Frage eins", classify=classify_ok, max_class="Confidential")
    second = asst.say(store, FakeClient(), "Frage zwei", classify=classify_ok,
                      max_class="Confidential", task_id=first.task_id)
    assert second.task_id == first.task_id
    kinds = [e["kind"] for e in store.events(first.task_id)]
    assert kinds.count("user_said") == 2


def test_unbekannte_aufgabe_ist_ein_fehler(tmp_path):
    store = st.Store(tmp_path)
    r = asst.say(store, FakeClient(), "Frage", classify=classify_ok,
                 max_class="Confidential", task_id="t-gibt-es-nicht")
    assert not r.ok and r.reason == "task_unknown"


def test_gesprochener_text_wird_vorverarbeitet(tmp_path):
    store = st.Store(tmp_path)
    client = FakeClient()
    r = asst.say(store, client, "äh prüfe zwei drei tausend Euro", classify=classify_ok,
                 max_class="Confidential", spoken=True)
    assert r.ok
    assert client.calls[0][1]["query"] == "prüfe 23000 Euro"
    assert "23000" in store.load(r.task_id).goal


def test_leere_nachricht_wird_abgelehnt(tmp_path):
    store = st.Store(tmp_path)
    r = asst.say(store, FakeClient(), "   ", classify=classify_ok)
    assert not r.ok and r.reason == "empty"
    assert store.list() == []


def test_werkzeugfehler_bricht_aufgabe_mit_grund_ab(tmp_path):
    store = st.Store(tmp_path)
    r = asst.say(store, FakeClient(fail="class_exceeds_role"), "Frage", classify=classify_ok,
                 max_class="Confidential")
    assert not r.ok
    task = store.load(r.task_id)
    assert task.state == "aborted"
    assert "class_exceeds_role" in task.abort_reason


def test_abgeschlossene_aufgabe_nimmt_keine_nachricht_mehr(tmp_path):
    store = st.Store(tmp_path)
    r = asst.say(store, FakeClient(), "Frage", classify=classify_ok, max_class="Confidential")
    task = store.load(r.task_id)
    task.abort("Testfall vorbei")
    store.save(task)
    again = asst.say(store, FakeClient(), "noch was", classify=classify_ok,
                     max_class="Confidential", task_id=r.task_id)
    assert not again.ok and again.reason == "task_aborted"


def test_task_id_enthaelt_keine_nutzerdaten(tmp_path):
    tid = asst.clean_task_id("Nord GmbH 12345 Rechnung", st.Store(tmp_path))
    assert "Nord" not in tid and "12345" not in tid
    assert ts.rank("Public") == 0


def test_server_pfad_wird_gefunden_oder_sauber_verneint(tmp_path, monkeypatch):
    monkeypatch.delenv("ADC_MCP_SERVER", raising=False)
    assert asst.server_path() is not None  # Repo-Layout
    monkeypatch.setenv("ADC_MCP_SERVER", str(tmp_path / "fehlt.py"))
    assert asst.server_path() is not None  # faellt auf das Repo-Layout zurueck


def test_ohne_socket_kein_client(monkeypatch):
    monkeypatch.delenv("ADC_BRAIN_SOCKET", raising=False)
    assert asst.env_client() is None


def test_gleiche_frage_setzt_offene_aufgabe_fort(tmp_path):
    """Zweimal dieselbe Frage ist Nachfassen, kein zweiter Auftrag."""
    store = st.Store(tmp_path)
    first = asst.say(store, FakeClient(), "Rollenmodell Broker", classify=classify_ok, max_class="Confidential")
    second = asst.say(store, FakeClient(), "Rollenmodell Broker", classify=classify_ok, max_class="Confidential")
    assert second.task_id == first.task_id
    assert len(store.list()) == 1
    events = list(store.events(first.task_id))
    assert sum(1 for e in events if e["kind"] == "user_said") == 2
    assert any(e.get("payload", {}).get("resumed") for e in events if e["kind"] == "user_said")


def test_neue_aufgabe_erzwingen_trotz_gleichem_wortlaut(tmp_path):
    store = st.Store(tmp_path)
    first = asst.say(store, FakeClient(), "Rollenmodell Broker", classify=classify_ok, max_class="Confidential")
    second = asst.say(store, FakeClient(), "Rollenmodell Broker", classify=classify_ok,
                      max_class="Confidential", new_task=True)
    assert second.task_id != first.task_id
    assert len(store.list()) == 2


def test_anderer_wortlaut_bleibt_neuer_auftrag(tmp_path):
    store = st.Store(tmp_path)
    asst.say(store, FakeClient(), "Rollenmodell Broker", classify=classify_ok, max_class="Confidential")
    asst.say(store, FakeClient(), "Rollenmodell Broker und Freigaben", classify=classify_ok, max_class="Confidential")
    assert len(store.list()) == 2


def test_fertige_aufgabe_wird_nicht_fortgesetzt(tmp_path):
    store = st.Store(tmp_path)
    first = asst.say(store, FakeClient(), "Rollenmodell Broker", classify=classify_ok, max_class="Confidential")
    t = store.load(first.task_id)
    t.abort("vorbei")
    store.save(t)
    second = asst.say(store, FakeClient(), "Rollenmodell Broker", classify=classify_ok, max_class="Confidential")
    assert second.task_id != first.task_id


# -- Metafragen und Entwurf -------------------------------------------------

def test_metafrage_wird_ohne_klassifizierung_beantwortet():
    """Die haeufigste erste Frage darf nicht an der Klassengrenze scheitern."""
    import tempfile

    store = st.Store(tempfile.mkdtemp())

    def classify_darf_nicht_laufen(_text):
        raise AssertionError("Metafrage haette nicht klassifiziert werden duerfen")

    r = asst.say(store, None, "Was kannst Du für mich tun?", classify=classify_darf_nicht_laufen,
                 max_class="Internal")
    assert r.ok and r.cls == "Public" and r.class_reason == "capability"
    assert "Second Brain" in r.text and "Passkey" in r.text


def test_metafrage_erkennt_kurzformen_aber_keine_sachfrage():
    assert asst.capability_question("Hilfe")
    assert asst.capability_question("Wie funktionierst du?")
    assert not asst.capability_question("Kannst du mir bei der Rechnung helfen?")
    assert not asst.capability_question("Was steht im Rollenmodell zum Broker?")
    assert not asst.capability_question("Was kannst du " + "x " * 40)


def test_entwurf_bleibt_aus_ohne_konfiguration(monkeypatch):
    monkeypatch.delenv("ADC_OLLAMA_URL", raising=False)
    assert asst.draft("Frage", "Auszug", "Internal") is None


def test_entwurf_lehnt_fremden_endpunkt_ab(monkeypatch):
    monkeypatch.setenv("ADC_OLLAMA_URL", "http://example.com:11434")
    assert asst.draft("Frage", "Auszug", "Internal") is None


def test_entwurf_ohne_auszuege_ist_leer(monkeypatch):
    monkeypatch.setenv("ADC_OLLAMA_URL", "http://10.0.2.100:11434")
    assert asst.draft("Frage", "   ", "Internal") is None


def test_entwurf_schweigt_bei_secret_im_ergebnis(monkeypatch):
    """Ein schwaches Modell darf keine Zugangsdaten aus den Notizen zurueckholen."""
    monkeypatch.setenv("ADC_OLLAMA_URL", "http://10.0.2.100:11434")

    class FakeResp:
        def read(self):
            return b'{"response": "Das Passwort ist Nebelkraehe-42."}'

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(asst.urllib.request, "urlopen", lambda *a, **k: FakeResp())
    assert asst.draft("Frage", "Auszug", "Internal") is None
