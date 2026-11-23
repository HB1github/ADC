import base64
import io
import sys
from datetime import date

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import decide
import game
from sim import load, simulate

COL = {"Preis halten": "#4c72b0", "Preis senken": "#dd8452", "Marketing": "#55a868"}


def png(fig):
    b = io.BytesIO()
    fig.savefig(b, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return '<img src="data:image/png;base64,%s">' % base64.b64encode(b.getvalue()).decode()


def fan_chart(P):
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.6), sharey=True)
    for a, name in zip(ax, decide.OWN):
        pm, c, b = decide.own_params(P, name)
        cash = simulate(P, P["markt"]["basis"], pm, 1.0, c, b, 1)
        x = np.arange(1, P["monate"] + 1)
        lo, md, hi = np.percentile(cash, [5, 50, 95], axis=0)
        a.fill_between(x, lo, hi, color=COL[name], alpha=0.25, label="5–95 %")
        a.plot(x, md, color=COL[name], label="Median")
        a.axhline(0, color="k", lw=0.6)
        a.set_title(name)
        a.set_xlabel("Monat")
    ax[0].set_ylabel("Kapital (€, Platzhalter)")
    ax[0].legend()
    return png(fig)


def hist_chart(P):
    fig, ax = plt.subplots(figsize=(7, 3.6))
    for name in decide.OWN:
        pm, c, b = decide.own_params(P, name)
        ax.hist(simulate(P, P["markt"]["basis"], pm, 1.0, c, b, 1)[:, -1], bins=60, alpha=0.5, color=COL[name], label=name)
    ax.set_xlabel("Kapital nach 12 Monaten (Basis-Markt)")
    ax.legend()
    return png(fig)


def table(head, rows):
    h = "".join(f"<th>{x}</th>" for x in head)
    r = "".join("<tr>" + "".join(f"<td>{x}</td>" for x in row) + "</tr>" for row in rows)
    return f"<table><tr>{h}</tr>{r}</table>"


def build(P, out):
    rows = decide.strategy_table(P)
    cr = decide.criteria(P, rows)
    names = list(decide.OWN)
    best = lambda k, f: f(cr[k], key=cr[k].get)
    t1 = table(["Strategie"] + [f"{s} (Ø €)" for s in P["markt"]] + ["Erwartung", "Maximin", "Max. Bedauern", "Ruin-Risiko"],
               [[n] + [f"{rows[(n, s)]['mean']:,.0f}" for s in P["markt"]] +
                [f"{cr['erwartung'][n]:,.0f}", f"{cr['maximin'][n]:,.0f}", f"{cr['max_regret'][n]:,.0f}", f"{cr['ruin'][n]:.1%}"]
                for n in names])
    A, B = decide.price_game(P)
    lab = ["halten", "senken"]
    t2 = table(["Ich \\ Wettbewerber"] + lab,
               [[lab[i]] + [f"{A[i, j]:,.0f} | {B[i, j]:,.0f}" for j in range(2)] for i in range(2)])
    ne = game.pure_nash(A, B)
    pn = [(lab[i], lab[j]) for i, j in ne]
    mn = game.mixed_nash_2x2(A, B)
    dilemma = len(ne) == 1 and A[0, 0] > A[ne[0]] and B[0, 0] > B[ne[0]]
    html = f"""<!doctype html><meta charset=utf-8><title>ADC Entscheidungssimulator</title>
<style>body{{font:15px system-ui;max-width:1100px;margin:2em auto;padding:0 1em}}table{{border-collapse:collapse;margin:1em 0}}
td,th{{border:1px solid #bbb;padding:4px 10px;text-align:right}}th{{background:#eee}}.w{{background:#fff3cd;padding:.6em 1em;border-left:4px solid #e0a800}}</style>
<h1>ADC Entscheidungssimulator</h1><p>Stand {date.today()} · {P['runs']:,} Monte-Carlo-Läufe · {P['monate']} Monate</p>
<div class=w><b>Alle Eingabewerte sind Platzhalter</b> (<code>params.json</code>), keine echten Unternehmenszahlen. Die Ergebnisse zeigen die Methode, keine Prognose.</div>
<h2>1. Kapitalverlauf (Basis-Markt)</h2>{fan_chart(P)}{hist_chart(P)}
<h2>2. Strategievergleich über Marktszenarien</h2>{t1}
<p>Nach Erwartung: <b>{best('erwartung', max)}</b> · Maximin: <b>{best('maximin', max)}</b> · geringstes max. Bedauern: <b>{best('max_regret', min)}</b> · geringstes Ruin-Risiko: <b>{best('ruin', min)}</b>.
Marketing gewinnt hier teils per Konstruktion: +30 % Nachfrage für 300 €/Monat ist ein Platzhalter-Annahmeeffekt.</p>
<h2>3. Preisspiel gegen Wettbewerber (Spieltheorie)</h2>
<p>Auszahlung: ich = Ø Endkapital (Monte-Carlo) | Wettbewerber = Umsatz über 12 Monate (vereinfachte Annahme).</p>{t2}
<p>Reine Nash-Gleichgewichte: <b>{pn or 'keine'}</b>. Gemischtes Gleichgewicht: <b>{mn or 'keines'}</b>.
{'Gefangenendilemma: beide senken, obwohl beide mit „halten“ besser führen.' if dilemma else ''}</p>
<h2>Grenzen</h2><ul><li>Keine Korrelation zwischen Variablen außer dem Marktszenario; Wettbewerber-Modell sehr einfach.</li>
<li>Kein Steuer-, Zins- oder Personenmodell. Zahlungsverzug nur 0–2 Monate.</li><li>Quantum-Computing wird nicht verwendet (siehe docs/quantum).</li></ul>"""
    open(out, "w").write(html)


if __name__ == "__main__":
    build(load(), sys.argv[1] if len(sys.argv) > 1 else "report.html")
