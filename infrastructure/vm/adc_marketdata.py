"""Historische BTC/USD-Kurse als Tabelle, Textdiagramm und SVG (Host, Iteration 8). Nur Standardbibliothek, ohne Modell.
Quelle: Blockchain.com Charts API `market-price` (durchschnittlicher Tageskurs in USD, ca. alle 2 Tage abgetastet, oeffentlich,
ohne Schluessel). Rechnerisch: Zahlen kommen aus den Daten, nicht aus einem Sprachmodell. Keine Anlageberatung.
Aufruf: adc_marketdata.py btc|verify [von-jahr] [bis-jahr]   (verify: Gegenpruefung mit Binance und CoinGecko)"""
import datetime
import json
import sys
import urllib.request
from pathlib import Path

URL = "https://api.blockchain.info/charts/market-price?timespan=all&sampled=true&metadata=false&cors=true&format=json"
UA = "adc-research/1.0 (local research helper)"
OUT = Path.home() / "Projekte/adc-research/marktdaten"


def fetch() -> list[tuple[datetime.date, float]]:
    req = urllib.request.Request(URL, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    return [(datetime.datetime.fromtimestamp(v["x"], datetime.UTC).date(), float(v["y"])) for v in data["values"] if v["y"] > 0]


def analyze(points: list[tuple[datetime.date, float]], y1: int, y2: int) -> tuple[str, list[tuple[datetime.date, float]]]:
    pts = [(d, p) for d, p in points if y1 <= d.year <= y2]
    if not pts:
        return "Keine Daten im Zeitraum.", []
    rows = ["| Jahr | Beginn | Ende | Aenderung | Tief | Hoch |", "|---|---:|---:|---:|---:|---:|"]
    for y in range(y1, y2 + 1):
        ys = [p for d, p in pts if d.year == y]
        if ys:
            rows.append(f"| {y} | {ys[0]:,.0f} | {ys[-1]:,.0f} | {100 * (ys[-1] / ys[0] - 1):+.0f} % | {min(ys):,.0f} | {max(ys):,.0f} |")
    quarters: dict[str, float] = {}
    for d, p in pts:
        quarters[f"{d.year}-Q{(d.month - 1) // 3 + 1}"] = p  # letzter Wert des Quartals
    top = max(quarters.values())
    bars = [f"{q}  {'#' * max(1, round(40 * v / top))} {v:,.0f}" for q, v in quarters.items()]
    last_d, last_p = pts[-1]
    text = (f"**BTC/USD {y1}-{y2}** (Blockchain.com `market-price`, durchschnittlicher Tageskurs, ca. alle 2 Tage; "
            f"letzter Wert {last_d}: {last_p:,.0f} USD). Rechnerisch aus den Daten, ohne Sprachmodell, keine Anlageberatung.\n\n"
            + "\n".join(rows) + "\n\n**Quartalsende (USD)**\n\n```\n" + "\n".join(bars) + "\n```\n")
    return text, pts


BINANCE = "https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1M&limit=1000"
COINGECKO = "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd"


def fetch_json(url: str):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
        return json.load(r)


def compare(points: list[tuple[datetime.date, float]], klines: list[list], y1: int, y2: int, spot: float | None) -> str:
    """Vergleicht Blockchain.com (Tagesdurchschnitt) mit Binance BTCUSDT (Monatskerzen): Jahresende, Hoch, Tief."""
    rows = ["| Jahr | Ende Blockchain | Ende Binance | Abweichung | Hoch Blockchain | Hoch Binance | Tief Blockchain | Tief Binance |",
            "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for y in range(y1, y2 + 1):
        bc = [p for d, p in points if d.year == y]
        kl = [k for k in klines if datetime.datetime.fromtimestamp(k[0] / 1000, datetime.UTC).year == y]
        if not bc or not kl:
            continue
        end_b, end_k = bc[-1], float(kl[-1][4])
        rows.append(f"| {y} | {end_b:,.0f} | {end_k:,.0f} | {100 * (end_b / end_k - 1):+.1f} % | {max(bc):,.0f} | "
                    f"{max(float(k[2]) for k in kl):,.0f} | {min(bc):,.0f} | {min(float(k[3]) for k in kl):,.0f} |")
    now = ""
    if spot and points:
        now = (f"\nAktueller Kurs laut CoinGecko: {spot:,.0f} USD; letzter Blockchain.com-Wert ({points[-1][0]}): {points[-1][1]:,.0f} USD "
               f"({100 * (points[-1][1] / spot - 1):+.1f} %).\n")
    return ("**Gegenpruefung mit offenen Quellen**: Binance BTCUSDT (Monatskerzen; Hoch/Tief sind Extremwerte, USDT statt USD) und CoinGecko. "
            "Die Blockchain.com-Werte sind Tagesdurchschnitte, deshalb liegen ihre Hoch-/Tiefwerte erwartungsgemaess **innerhalb** der "
            "Binance-Extremwerte; beim Jahresende sind kleine Abweichungen normal (Zeitpunkt, USDT/USD).\n\n" + "\n".join(rows) + "\n" + now
            + "\nCoinMarketCap wurde **nicht** genutzt: Die offizielle API verlangt einen Schluessel, die Webseite wird nicht ausgelesen. "
              "Mit einem Schluessel (`~/adc-secrets/coinmarketcap.key`) liesse sich die Quelle ergaenzen.\n")


def verify(y1: int, y2: int) -> str:
    points = fetch()
    try:
        spot = float(fetch_json(COINGECKO)["bitcoin"]["usd"])
    except (OSError, ValueError, KeyError):
        spot = None
    return compare(points, fetch_json(BINANCE), y1, y2, spot)


def svg(pts: list[tuple[datetime.date, float]], title: str) -> str:
    w, h, ml, mb, mt = 900, 380, 70, 40, 30
    t0, t1 = pts[0][0].toordinal(), pts[-1][0].toordinal()
    lo, hi = 0.0, max(p for _, p in pts) * 1.05
    px = lambda d: ml + (d.toordinal() - t0) / max(1, t1 - t0) * (w - ml - 20)
    py = lambda p: h - mb - (p - lo) / (hi - lo) * (h - mb - mt)
    line = " ".join(f"{px(d):.1f},{py(p):.1f}" for d, p in pts)
    grid = "".join(f'<line x1="{ml}" x2="{w - 20}" y1="{py(v):.1f}" y2="{py(v):.1f}" stroke="#ddd"/><text x="{ml - 6}" y="{py(v) + 4:.1f}" '
                   f'text-anchor="end" font-size="11">{v:,.0f}</text>' for v in [hi * i / 5 for i in range(6)])
    years = "".join(f'<text x="{px(datetime.date(y, 1, 1)):.1f}" y="{h - 18}" font-size="11" text-anchor="middle">{y}</text>'
                    for y in range(pts[0][0].year + 1, pts[-1][0].year + 1))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" font-family="sans-serif">'
            f'<rect width="100%" height="100%" fill="white"/><text x="{ml}" y="18" font-size="14" font-weight="bold">{title}</text>'
            f'{grid}{years}<polyline fill="none" stroke="#f7931a" stroke-width="1.5" points="{line}"/></svg>')


def btc(y1: int, y2: int) -> tuple[str, Path | None]:
    text, pts = analyze(fetch(), y1, y2)
    if not pts:
        return text, None
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"btc-usd-{y1}-{y2}-{datetime.date.today()}.svg"
    p.write_text(svg(pts, f"BTC/USD {y1}-{y2} (Blockchain.com market-price)"))
    return text + f"\nDiagramm als Datei auf dem Host: `{p}` (im Browser oeffnen).\n", p


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in ("btc", "verify"):
        sys.exit(__doc__)
    y1 = int(sys.argv[2]) if len(sys.argv) > 2 else 2020
    y2 = int(sys.argv[3]) if len(sys.argv) > 3 else datetime.date.today().year
    print(verify(y1, y2) if sys.argv[1] == "verify" else btc(y1, y2)[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
