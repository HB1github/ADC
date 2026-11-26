"""Sprachschicht P1 (ADR-0034): lokal erkennen und lokal sprechen.

Zwei Aufgaben, beide offline und ohne Cloud:

* **STT** – faster-whisper, Modell lokal aus einem Verzeichnis.
* **TTS** – Piper, Stimme lokal aus einer Datei; Text geht vorher durch die
  Ausgabe-Redaktion (`speech_redact`), denn Vorgelesenes ist nicht loeschbar.

Die Modelle werden nur geladen, wenn wirklich Audio verarbeitet wird. Import und
Hilfsfunktionen bleiben damit auf dem Host ohne GPU, ohne `faster_whisper` und
ohne Netz pruefbar; Tests laufen ohne Modelle.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import wave
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from speech_preprocess import prepare
from speech_redact import speakable

MAX_SECONDS = 120.0
CHUNK_CHARS = 400
DEFAULT_MODEL = os.environ.get("ADC_WHISPER_MODEL", "whisper-small")
DEFAULT_VOICE = os.environ.get(
    "ADC_PIPER_VOICE", "piper-voice/de_DE-thorsten-medium.onnx"
)


class VoiceError(RuntimeError):
    """Sprachverarbeitung nicht moeglich; der Aufrufer bricht ab statt zu raten."""


@dataclass
class Transcript:
    text: str
    lang: str
    seconds: float
    segments: int


@dataclass
class Speech:
    chunks: list[str] = field(default_factory=list)
    blocked: bool = False
    replaced: int = 0


def chunks(text: str, limit: int = CHUNK_CHARS) -> list[str]:
    """Satzgrenzen bevorzugen, damit die Stimme nicht mitten im Wort abbricht."""
    text = " ".join(text.split())
    if not text:
        return []
    out, rest = [], text
    while len(rest) > limit:
        cut = max(rest.rfind(". ", 0, limit), rest.rfind("! ", 0, limit), rest.rfind("? ", 0, limit))
        if cut < limit // 3:
            cut = rest.rfind(" ", 0, limit)
        if cut <= 0:
            cut = limit
        out.append(rest[: cut + 1].strip())
        rest = rest[cut + 1 :].strip()
    if rest:
        out.append(rest)
    return out


def for_speech(text: str) -> Speech:
    """Was vorgelesen werden darf. Ein Treffer der Redaktion sperrt den ganzen Text.

    Bewusst groesser geschnitten als noetig: eine halb vorgelesene Antwort waere
    schlimmer als eine ehrliche Sperre.
    """
    spoken = speakable(text)
    if spoken.startswith("Diese Antwort enthaelt"):
        return Speech(chunks=[spoken], blocked=True, replaced=1)
    return Speech(chunks=chunks(spoken), blocked=False, replaced=0)


def _wav_seconds(path: Path) -> float:
    try:
        with wave.open(str(path), "rb") as w:
            return w.getnframes() / float(w.getframerate() or 1)
    except (wave.Error, OSError, EOFError):  # kein gueltiges WAV: Dauer unbekannt, das prueft der Dekoder
        return 0.0


def transcribe(path: str | Path, model_dir: str | None = None, language: str = "de") -> Transcript:
    p = Path(path)
    if not p.is_file() or p.stat().st_size == 0:
        raise VoiceError(f"Audiodatei fehlt oder ist leer: {p}")
    seconds = _wav_seconds(p)
    if seconds > MAX_SECONDS:
        raise VoiceError(f"Audio laenger als {MAX_SECONDS:.0f} s ({seconds:.0f} s); bitte in Abschnitten")
    try:
        from faster_whisper import (
            WhisperModel,  # nur hier, nicht beim Import des Moduls
        )
    except ImportError as exc:  # pragma: no cover - haengt von der Installation ab
        raise VoiceError("faster-whisper ist nicht installiert (venv-voice)") from exc

    model = WhisperModel(model_dir or DEFAULT_MODEL, device="cpu", compute_type="int8",
                         local_files_only=True)
    try:
        segments, _info = model.transcribe(str(p), language=language, beam_size=5, vad_filter=True)
    except Exception as exc:  # dekodiert oder liest das Format nicht
        raise VoiceError(f"Audio nicht lesbar ({type(exc).__name__}); bitte WAV/WebM/OGG pruefen") from exc
    parts = [s.text.strip() for s in segments]
    raw = " ".join(x for x in parts if x)
    text = prepare(raw)
    if not text:
        raise VoiceError("keine Sprache erkannt")
    return Transcript(text=text, lang=language, seconds=round(seconds, 2), segments=len(parts))


def synthesize(text: str, out: str | Path, voice_path: str | None = None) -> Speech:
    """Schreibt eine WAV-Datei. Gibt zurueck, ob redigiert wurde."""
    speech = for_speech(text)
    try:
        from piper import PiperVoice
    except ImportError as exc:  # pragma: no cover
        raise VoiceError("piper-tts ist nicht installiert (venv-voice)") from exc

    vp = Path(voice_path or DEFAULT_VOICE)
    if not vp.is_file():
        raise VoiceError(f"Stimme fehlt: {vp}")
    voice = PiperVoice.load(str(vp), config_path=str(vp) + ".json")
    target = Path(out)
    target.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(target), "wb") as w:
        for chunk in speech.chunks:
            voice.synthesize_wav(chunk, w)
    return speech


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    st = sub.add_parser("stt", help="Audio -> Text (JSON)")
    st.add_argument("audio")
    st.add_argument("--model", default=None)
    st.add_argument("--lang", default="de")

    tt = sub.add_parser("tts", help="Text -> WAV (redigiert)")
    tt.add_argument("--text", default=None)
    tt.add_argument("--text-file", default=None)
    tt.add_argument("--out", default="/tmp/adc-voice.wav")
    tt.add_argument("--voice", default=None)

    pr = sub.add_parser("plan", help="nur zeigen, was vorgelesen wuerde (ohne Modell)")
    pr.add_argument("--text", required=True)

    a = ap.parse_args(argv)
    try:
        if a.cmd == "stt":
            t = transcribe(a.audio, a.model, a.lang)
            print(json.dumps(t.__dict__, ensure_ascii=False))
        elif a.cmd == "tts":
            text = a.text if a.text is not None else Path(a.text_file).read_text(encoding="utf-8")
            s = synthesize(text, a.out, a.voice)
            print(json.dumps({"out": str(a.out), "blocked": s.blocked,
                              "chunks": len(s.chunks)}, ensure_ascii=False))
        else:
            s = for_speech(a.text)
            print(json.dumps({"blocked": s.blocked, "chunks": s.chunks}, ensure_ascii=False))
    except VoiceError as exc:
        print(f"FEHLER: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
