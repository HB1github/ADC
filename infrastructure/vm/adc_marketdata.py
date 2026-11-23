"""Historische BTC/USD-Kurse als Tabelle, Textdiagramm und SVG (Host, Iteration 8). Nur Standardbibliothek, ohne Modell.
Quelle: Blockchain.com Charts API `market-price` (durchschnittlicher Tageskurs in USD, ca. alle 2 Tage abgetastet, oeffentlich,
ohne Schluessel). Rechnerisch: Zahlen kommen aus den Daten, nicht aus einem Sprachmodell. Keine Anlageberatung.
Aufruf: adc_marketdata.py btc|verify [von-jahr] [bis-jahr] | asset <name> [von] [bis]   (verify: Gegenpruefung mit Binance und CoinGecko)"""
import datetime
import itertools
import json
import math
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


def analyze(points: list[tuple[datetime.date, float]], y1: int, y2: int, label: str = "BTC/USD",
            source: str = "Blockchain.com `market-price`, durchschnittlicher Tageskurs, ca. alle 2 Tage") -> tuple[str, list[tuple[datetime.date, float]]]:
    fm = lambda v: f"{v:,.0f}" if v >= 500 else f"{v:,.2f}"  # kleine Preise (Silber, Coins) mit Nachkommastellen
    pts = [(d, p) for d, p in points if y1 <= d.year <= y2]
    if not pts:
        return "Keine Daten im Zeitraum.", []
    rows = ["| Jahr | Beginn | Ende | Aenderung | Tief | Hoch |", "|---|---:|---:|---:|---:|---:|"]
    for y in range(y1, y2 + 1):
        ys = [p for d, p in pts if d.year == y]
        if ys:
            rows.append(f"| {y} | {fm(ys[0])} | {fm(ys[-1])} | {100 * (ys[-1] / ys[0] - 1):+.0f} % | {fm(min(ys))} | {fm(max(ys))} |")
    quarters: dict[str, float] = {}
    for d, p in pts:
        quarters[f"{d.year}-Q{(d.month - 1) // 3 + 1}"] = p  # letzter Wert des Quartals
    top = max(quarters.values())
    bars = [f"{q}  {'#' * max(1, round(40 * v / top))} {fm(v)}" for q, v in quarters.items()]
    last_d, last_p = pts[-1]
    text = (f"**{label} {y1}-{y2}** ({source}; "
            f"letzter Wert {last_d}: {fm(last_p)} USD). Rechnerisch aus den Daten, ohne Sprachmodell, keine Anlageberatung.\n\n"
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


GOLD_CSV = "https://raw.githubusercontent.com/datasets/gold-prices/main/data/monthly.csv"
GOLD_SPOT = "https://api.gold-api.com/price/XAU"
PAXG = "https://api.coingecko.com/api/v3/simple/price?ids=pax-gold&vs_currencies=usd"


def fetch_gold() -> list[tuple[datetime.date, float]]:
    req = urllib.request.Request(GOLD_CSV, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        lines = r.read().decode().splitlines()[1:]
    out = []
    for ln in lines:
        d, _, v = ln.partition(",")
        if len(d) == 7 and v:
            out.append((datetime.date(int(d[:4]), int(d[5:7]), 15), float(v)))
    return out


def scenario(points: list[tuple[datetime.date, float]], spot: float, end: datetime.date, label: str, window_days: int = 1100) -> str:
    """Szenario-Bandbreite (KEINE Prognose): logarithmische Zufallsbewegung ohne Trend, Schwankung aus den letzten Jahren."""
    horizon = (end - datetime.date.today()).days
    recent = [(d, p) for d, p in points if (points[-1][0] - d).days <= window_days]
    if horizon <= 0 or len(recent) < 12:
        return ""
    var = [math.log(b[1] / a[1]) ** 2 / max(1, (b[0] - a[0]).days) for a, b in itertools.pairwise(recent)]
    sigma_d = math.sqrt(sum(var) / len(var))
    sd = sigma_d * math.sqrt(horizon)
    rows = ["| Wahrscheinlichkeit, dass der Kurs darunter liegt | Kurs am " + str(end) + " (USD) | gegenueber heute |", "|---:|---:|---:|"]
    for q, z in [(5, -1.645), (25, -0.674), (50, 0.0), (75, 0.674), (95, 1.645)]:
        v = spot * math.exp(z * sd)
        rows.append(f"| {q} % | {v:,.0f} | {100 * (v / spot - 1):+.1f} % |")
    return (f"\n**Szenario-Bandbreite {label} bis {end}** (**keine Vorhersage**): Ausgangspunkt heute {spot:,.0f} USD, Schwankung aus den "
            f"letzten Jahren (rund {100 * sigma_d * math.sqrt(365):.0f} % pro Jahr), kein Trend, {horizon} Tage. Das ist reine Rechnung "
            f"(Zufallsbewegung) und sagt nichts darueber, wohin der Kurs tatsaechlich geht; Boersenkurse lassen sich nicht verlaesslich "
            f"vorhersagen. Keine Anlageberatung.\n\n" + "\n".join(rows) + "\n")


def gold(y1: int, y2: int, forecast: bool = False) -> tuple[str, Path | None]:
    points = fetch_gold()
    text, pts = analyze(points, y1, y2, "Gold (XAU/USD)", "monatliche Durchschnittspreise in USD je Feinunze, Datensammlung `datasets/gold-prices`")
    if not pts:
        return text, None
    spot = None
    try:
        spot = float(fetch_json(GOLD_SPOT)["price"])
        paxg = float(fetch_json(PAXG)["pax-gold"]["usd"])
        text += (f"\nAktueller Spotpreis (gold-api.com): {spot:,.0f} USD je Unze; PAX Gold (an Gold gekoppelter Token, CoinGecko): {paxg:,.0f} USD "
                 f"({100 * (paxg / spot - 1):+.1f} % gegenueber Spot). Letzter Monatswert in der Tabelle: {points[-1][0].strftime('%Y-%m')}.\n")
    except (OSError, ValueError, KeyError):
        text += "\nAktueller Spotpreis konnte nicht abgerufen werden.\n"
    if forecast and spot:
        text += scenario(points, spot, datetime.date(max(y2, datetime.date.today().year), 12, 31), "Gold")
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"gold-usd-{y1}-{y2}-{datetime.date.today()}.svg"
    p.write_text(svg(pts, f"Gold XAU/USD {y1}-{y2} (Monatsdurchschnitt)"))
    return text + f"\nDiagramm als Datei auf dem Host: `{p}` (im Browser oeffnen).\n", p


COINS = {  # Name -> (Binance-Symbol, CoinGecko-ID, Anzeigename)
    "eth": ("ETHUSDT", "ethereum", "Ethereum"), "ethereum": ("ETHUSDT", "ethereum", "Ethereum"),
    "sol": ("SOLUSDT", "solana", "Solana"), "solana": ("SOLUSDT", "solana", "Solana"),
    "bnb": ("BNBUSDT", "binancecoin", "BNB"), "xrp": ("XRPUSDT", "ripple", "XRP"), "ripple": ("XRPUSDT", "ripple", "XRP"),
    "ada": ("ADAUSDT", "cardano", "Cardano"), "cardano": ("ADAUSDT", "cardano", "Cardano"),
    "doge": ("DOGEUSDT", "dogecoin", "Dogecoin"), "dogecoin": ("DOGEUSDT", "dogecoin", "Dogecoin"),
    "ltc": ("LTCUSDT", "litecoin", "Litecoin"), "litecoin": ("LTCUSDT", "litecoin", "Litecoin"),
    "link": ("LINKUSDT", "chainlink", "Chainlink"), "chainlink": ("LINKUSDT", "chainlink", "Chainlink"),
    "avax": ("AVAXUSDT", "avalanche-2", "Avalanche"), "dot": ("DOTUSDT", "polkadot", "Polkadot"), "polkadot": ("DOTUSDT", "polkadot", "Polkadot"),
    "trx": ("TRXUSDT", "tron", "TRON"), "tron": ("TRXUSDT", "tron", "TRON"),
}
SILVER_NAMES = {"silver", "silber", "xag"}
SILVER_SPOT = "https://api.gold-api.com/price/XAG"
KAG = "https://api.coingecko.com/api/v3/coins/kinesis-silver/market_chart?vs_currency=usd&days=365&interval=daily"


def fetch_binance(symbol: str, y1: int) -> list[tuple[datetime.date, float]]:
    """Tageskerzen (Schlusskurs) von Binance, oeffentliche Marktdaten, ab y1 (hoechstens ab 2017)."""
    start = int(datetime.datetime(max(y1, 2017), 1, 1, tzinfo=datetime.UTC).timestamp() * 1000)
    out: list[tuple[datetime.date, float]] = []
    for _ in range(12):  # je 1000 Tage
        rows = fetch_json(f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval=1d&limit=1000&startTime={start}")
        out += [(datetime.datetime.fromtimestamp(r[0] / 1000, datetime.UTC).date(), float(r[4])) for r in rows]
        if len(rows) < 1000:
            break
        start = rows[-1][0] + 86_400_000
    return out


def coin_report(asset: str, y1: int, y2: int, forecast: bool) -> tuple[str, Path | None]:
    sym, gid, name = COINS[asset]
    points = fetch_binance(sym, y1)
    text, pts = analyze(points, y1, y2, f"{name} ({sym[:-4]}/USDT)", "Binance Tageskerzen (Schlusskurs), oeffentliche Marktdaten, USDT statt USD")
    if not pts:
        return text, None
    try:
        spot = float(fetch_json(f"https://api.coingecko.com/api/v3/simple/price?ids={gid}&vs_currencies=usd")[gid]["usd"])
        text += (f"\nGegenprobe aktueller Kurs (CoinGecko): {spot:,.2f} USD; letzter Binance-Wert ({points[-1][0]}): {points[-1][1]:,.2f} USDT "
                 f"({100 * (points[-1][1] / spot - 1):+.1f} %).\n")
    except (OSError, ValueError, KeyError):
        spot = points[-1][1]
        text += "\nGegenprobe bei CoinGecko nicht moeglich.\n"
    if forecast:
        text += scenario(points, spot, datetime.date(max(y2, datetime.date.today().year), 12, 31), name, 365)
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{asset}-usd-{y1}-{y2}-{datetime.date.today()}.svg"
    p.write_text(svg(pts, f"{name} {y1}-{y2} (Binance, Tagesschluss)"))
    return text + f"\nDiagramm als Datei auf dem Host: `{p}` (im Browser oeffnen).\n", p


def silver_report(forecast: bool) -> tuple[str, Path | None]:
    """Silber: Spotpreis (gold-api.com) und 12-Monats-Verlauf ueber einen silbergedeckten Token (Kinesis Silver, KAG) als Naeherung."""
    spot = float(fetch_json(SILVER_SPOT)["price"])
    prices = fetch_json(KAG)["prices"]
    points = [(datetime.datetime.fromtimestamp(t / 1000, datetime.UTC).date(), float(p)) for t, p in prices]
    y1, y2 = points[0][0].year, points[-1][0].year
    text, pts = analyze(points, y1, y2, "Silber (Naeherung)", "12 Monate Verlauf ueber den silbergedeckten Token Kinesis Silver (KAG), kein offizieller Silberpreis")
    text += (f"\nAktueller Silber-Spotpreis (gold-api.com): {spot:,.2f} USD je Feinunze; letzter KAG-Wert: {points[-1][1]:,.2f} USD "
             f"({100 * (points[-1][1] / spot - 1):+.1f} % gegenueber Spot).\n\n**Hinweis:** Eine freie Tageshistorie fuer Silber ueber mehrere Jahre "
             "ist ohne Konto/Schluessel nicht verfuegbar (LBMA und FRED sind fuer Programme gesperrt); deshalb nur die letzten 12 Monate als Naeherung.\n")
    if forecast:
        text += scenario(points, spot, datetime.date(max(y2, datetime.date.today().year), 12, 31), "Silber", 365)
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"silber-usd-{datetime.date.today()}.svg"
    p.write_text(svg(pts, "Silber (Naeherung ueber KAG) 12 Monate"))
    return text + f"\nDiagramm als Datei auf dem Host: `{p}` (im Browser oeffnen).\n", p


def report(asset: str, y1: int, y2: int, forecast: bool = False) -> tuple[str, Path | None] | None:
    """Zentrale Einstiegsfunktion: Anlageklasse nach Namen, None = nicht unterstuetzt."""
    a = asset.lower().strip()
    if a in ("btc", "bitcoin"):
        return btc(y1, y2, forecast)
    if a in ("gold", "xau"):
        return gold(y1, y2, forecast)
    if a in SILVER_NAMES:
        return silver_report(forecast)
    if a in COINS:
        return coin_report(a, y1, y2, forecast)
    return None


SUPPORTED = "Bitcoin, Gold, Silber (nur 12 Monate, Naeherung), Ethereum, Solana, BNB, XRP, Cardano, Dogecoin, Litecoin, Chainlink, Avalanche, Polkadot, TRON"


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


def btc(y1: int, y2: int, forecast: bool = False) -> tuple[str, Path | None]:
    allp = fetch()
    text, pts = analyze(allp, y1, y2)
    if not pts:
        return text, None
    if forecast:
        text += scenario(allp, allp[-1][1], datetime.date(max(y2, datetime.date.today().year), 12, 31), "Bitcoin", 365)
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"btc-usd-{y1}-{y2}-{datetime.date.today()}.svg"
    p.write_text(svg(pts, f"BTC/USD {y1}-{y2} (Blockchain.com market-price)"))
    return text + f"\nDiagramm als Datei auf dem Host: `{p}` (im Browser oeffnen).\n", p


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in ("btc", "verify", "gold", "asset"):
        sys.exit(__doc__)
    if sys.argv[1] == "asset":
        r = report(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2020, int(sys.argv[4]) if len(sys.argv) > 4 else datetime.date.today().year, True)
        print(r[0] if r else f"Nicht unterstuetzt. Verfuegbar: {SUPPORTED}")
        return 0
    y1 = int(sys.argv[2]) if len(sys.argv) > 2 else 2020
    y2 = int(sys.argv[3]) if len(sys.argv) > 3 else datetime.date.today().year
    print(verify(y1, y2) if sys.argv[1] == "verify" else gold(y1, y2, True)[0] if sys.argv[1] == "gold" else btc(y1, y2)[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
