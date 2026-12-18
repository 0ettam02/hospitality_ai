"""Portable, script-free evaluation report. Excludes free text, credentials and guest data."""
from datetime import datetime
from html import escape
from pathlib import Path
import json
import os
import tempfile

SCENARIOS = {
    "standard": "Ospite standard", "boundary": "Ora limite", "late": "Partenza serale",
    "after": "Oltre la soglia", "experience": "Esperienza precedente", "different_rate": "Tariffa alternativa",
    "occupancy": "Nuovo arrivo", "service": "Pulizie pianificate", "courtesy": "Formula di cortesia",
    "punctuation": "Maiuscole e punteggiatura", "existing": "Frase appresa in precedenza",
    "negation": "Richiesta negata", "different_request": "Richiesta diversa",
}
TITLES = {
    "guest_request": "Richiesta ospite", "late_checkout": "Late check-out",
    "change_booking": "Modifica prenotazione", "maintenance": "Manutenzione",
}
STATUS = {
    "active": "Attiva", "pending_approval": "In attesa di approvazione",
    "rolled_back": "Annullata con ripristino", "deprecated": "Archiviata", "rejected": "Rifiutata",
}
STYLE = """
*{box-sizing:border-box}
body{margin:0;background:#f4f4fa;color:#191c35;font:15px/1.5 system-ui,sans-serif}
main,header>div{max-width:1072px;margin:auto;padding:0 28px}
header{background:#211c48;color:white;padding:25px 0 42px;border-top:5px solid #9283ff}
.brand,.row,summary{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.brand{font-weight:650;font-size:18px;letter-spacing:-.4px}
.brand b{color:#c3baff}
.brand small{padding:5px 12px;border:1px solid #6f65ac;border-radius:20px;font-size:12px;color:#ddd8ff}
h1{font-size:clamp(28px,5vw,45px);margin:38px 0 3px;letter-spacing:-1.6px}
header p{color:#d2cfef;margin:0}
.metrics{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:22px 0 35px}
.metrics div,article,.empty{background:white;border:1px solid #e4e3ef;border-radius:17px;padding:22px}
.metrics b{display:block;color:#39316c;font-size:32px}
h2{font-size:21px;letter-spacing:-.5px}
h3{margin:0;font-size:19px}
article{margin:16px 0}
.tag{border-radius:8px;color:#4635ae;background:#efedff;padding:5px 11px;font-size:13px;font-weight:600}
p,.metrics div,footer{color:#62667b}
.bars{margin:22px 0}
.bar{display:grid;grid-template-columns:112px 1fr 104px;gap:16px;align-items:center;margin:10px 0;font-size:14px}
.bar strong{text-align:right}
.track{border-radius:8px;background:#f0f1f7;height:13px;overflow:hidden}
.track i{display:block;height:100%;background:#a5acbf;border-radius:8px}
.bar:last-child i{background:#6854dc}
.good{color:#087454;font-weight:600}
.bad{color:#b43e47;font-weight:600}
summary{cursor:pointer;color:#5843c7;font-weight:600;border-top:1px solid #ebeaf2;padding:14px 0 0}
summary::after{content:"＋"}
details[open] summary::after{content:"−"}
table{border-collapse:collapse;width:100%;font-size:14px;margin-top:12px}
td,th{padding:10px;text-align:left;border-bottom:1px solid #edecf3}
th{font-size:12px;background:#f7f7fb;color:#636783}
td:nth-child(n+2),th:nth-child(n+2){text-align:right}
footer{padding:10px 0 35px;font-size:13px}
@media(max-width:650px){.metrics{grid-template-columns:repeat(2,1fr)}main,header>div{padding:0 14px}
.bar{grid-template-columns:75px 1fr 75px;font-size:12px;gap:7px}article,.metrics div{padding:14px}
td,th{padding:7px 4px;font-size:12px}}
@media print{body,header{background:white;color:black}header p,.brand small{color:#444}article{break-inside:avoid}}
"""


def percent(value):
    return f"{100 * value:.1f}".replace(".", ",") + "%"


def verdict(value):
    if value is None:
        return "—"
    if value:
        return '<span class="good">Superato</span>'
    return '<span class="bad">Fallito</span>'


def bar(name, values):
    passed = sum(values)
    width = 100 * passed / len(values)
    return (f'<div class="bar"><span>{name}</span><div class="track"><i style="width:{width}%"></i></div>'
            f'<strong>{passed}/{len(values)} · {percent(passed / len(values))}</strong></div>')


def comparison(test, version):
    spec = json.loads(version["spec"])
    rows = json.loads(test["report"])
    title = TITLES.get(spec["intent"], "Procedura personalizzata")
    state = STATUS.get(version["state"], "Valutata")
    before = [row["before"] for row in rows]
    after = [row["passed"] for row in rows]
    previous = ""
    if version["baseline"] is not None:
        previous = bar("v" + str(int(version["baseline"])), before)
    current = bar("v" + str(int(version["version"])), after)
    results = []
    for row in rows:
        case = row["case"]
        name = SCENARIOS.get(case.get("source"), "Scenario PMS")
        if "prompt" not in case:
            if spec["intent"] == "late_checkout":
                name += f" · ore {int(case['hour'])}"
            elif case.get("loyal"):
                name = "Ospite fidelizzato"
        results.append(f'<tr><td>{name}</td><td>{verdict(row["before"])}</td><td>{verdict(row["passed"])}</td></tr>')
    change = "Riconoscimento di nuove frasi" if any("prompt" in row["case"] for row in rows) else "Procedura PMS"
    if spec.get("rule") and change == "Procedura PMS":
        change = f"Gratuità per ospiti fidelizzati fino alle {int(spec['rule']['free_until'])}"
    return f"""
    <article>
      <div class="row"><h3>{title} · v{int(version['version'])}</h3><span class="tag">{state}</span></div>
      <p>{change}</p><div class="bars">{previous}{current}</div>
      <details open><summary>Confronto dei {len(rows)} casi</summary>
      <table><thead><tr><th>Scenario</th><th>Precedente</th><th>Candidata</th></tr></thead>
      <tbody>{''.join(results)}</tbody></table></details>
    </article>"""


def render(console, directory: Path):
    metrics = console.get("/analytics")
    versions = {v["id"]: v for v in console.get("/versions?limit=500")}
    tests = console.get("/evaluations?limit=20")
    cards = "".join(comparison(t, versions[t["version_id"]]) for t in tests if t["version_id"] in versions)
    if not cards:
        cards = '<p class="empty">Nessuna valutazione registrata per questo hotel.</p>'
    timestamp = datetime.now().astimezone().strftime("%d/%m/%Y · %H:%M %Z")
    html = f"""<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Valutazioni del laboratorio · Hospitality AI OS</title><style>{STYLE}</style></head>
<body><header><div><div class="brand"><span>Hospitality <b>AI OS</b></span><small>Laboratorio offline · IA e PMS simulati</small></div>
<h1>Come cambiano le procedure</h1><p>{escape(console.hotel)} · {timestamp}</p></div></header>
<main><div class="metrics">
<div>Task completati<b>{metrics['states'].get('completed', 0)}</b></div>
<div>Competenze attive<b>{metrics['skills']}</b></div>
<div>Cicli completati<b>{metrics['cycles']}</b></div>
<div>Da approvare<b>{metrics['pending']}</b></div></div>
<h2>Risultati delle valutazioni</h2>
<p>Ogni barra mostra quanti casi ha superato una versione al momento del test. Il badge indica il suo stato attuale.</p>
{cards}<footer>Snapshot dal database del laboratorio · fino a 20 valutazioni recenti.
Prove funzionali con dati sintetici e nodi eseguiti in sequenza. Le percentuali descrivono i soli casi eseguiti.
Il report esclude testi degli operatori e dati degli ospiti.</footer></main></body></html>"""
    selected = console.client.headers["X-Hotel-ID"]
    number = next(i for i, x in enumerate(console.hotels, 1) if x["id"] == selected)
    path = directory / f"risultati-{number}.html"
    with tempfile.NamedTemporaryFile("w", dir=directory, delete=False, encoding="utf-8") as file:
        file.write(html)
    os.replace(file.name, path)
    return path
