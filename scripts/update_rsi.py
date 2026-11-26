"""Regenera rsi/index.html con RSI(14) diario y variación en el año del panel líder.

Fuente: Yahoo Finance (cotizaciones de BYMA, sufijo .BA).
Uso: python scripts/update_rsi.py
"""
import json
import time
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "rsi" / "template.html"
OUTPUT = ROOT / "rsi" / "index.html"
ART = timezone(timedelta(hours=-3))

PANEL = [
    ("ALUA", "Aluar"), ("BBAR", "BBVA Argentina"), ("BMA", "Banco Macro"),
    ("BYMA", "Bolsas y Mercados Argentinos"), ("CEPU", "Central Puerto"),
    ("COME", "Sociedad Comercial del Plata"), ("CRES", "Cresud"), ("EDN", "Edenor"),
    ("GGAL", "Grupo Financiero Galicia"), ("IRSA", "IRSA"), ("LOMA", "Loma Negra"),
    ("METR", "Metrogas"), ("PAMP", "Pampa Energía"), ("SUPV", "Grupo Supervielle"),
    ("TECO2", "Telecom Argentina"), ("TGNO4", "Transportadora de Gas del Norte"),
    ("TGSU2", "Transportadora de Gas del Sur"), ("TRAN", "Transener"),
    ("TXAR", "Ternium Argentina"), ("VALO", "Grupo Financiero Valores"), ("YPFD", "YPF"),
]


def fetch(ticker):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}.BA?range=2y&interval=1d"
    for attempt in range(4):
        for host in ("query1", "query2"):
            try:
                req = urllib.request.Request(url.replace("query1", host),
                                             headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    res = json.load(r)["chart"]["result"][0]
                closes = res["indicators"]["quote"][0]["close"]
                pts = [(t, c) for t, c in zip(res["timestamp"], closes) if c is not None]
                last = res["meta"].get("regularMarketPrice")
                if last and pts:
                    pts[-1] = (pts[-1][0], last)
                return pts
            except Exception as e:  # noqa: BLE001
                err = e
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"{ticker}: {err}")


def rsi(c, n=14):
    g = l = 0.0
    for i in range(1, n + 1):
        d = c[i] - c[i - 1]
        g += max(d, 0)
        l += max(-d, 0)
    g, l = g / n, l / n
    for i in range(n + 1, len(c)):
        d = c[i] - c[i - 1]
        g = (g * (n - 1) + max(d, 0)) / n
        l = (l * (n - 1) + max(-d, 0)) / n
    return 100.0 if l == 0 else 100 - 100 / (1 + g / l)


def main():
    now = datetime.now(ART)
    year_start = datetime(now.year, 1, 1, tzinfo=ART).timestamp()
    rows, base_dates = [], []
    for tk, name in PANEL:
        pts = fetch(tk)
        prev = [p for p in pts if p[0] < year_start][-1]
        last = pts[-1][1]
        rows.append([tk, name, round(last, 2), round(rsi([p[1] for p in pts]), 2),
                     round((last / prev[1] - 1) * 100, 2)])
        base_dates.append(datetime.fromtimestamp(prev[0], ART).strftime("%d/%m/%Y"))
        time.sleep(0.5)

    html = TEMPLATE.read_text(encoding="utf-8")
    start, end = html.index("/*DATA*/"), html.index("/*END*/") + len("/*END*/")
    html = html[:start] + json.dumps(rows, ensure_ascii=False) + html[end:]

    def put(tag, value):
        nonlocal html
        a, b = f"<!--{tag}-->", f"<!--/{tag}-->"
        i, j = html.index(a) + len(a), html.index(b)
        html = html[:i] + value + html[j:]

    put("UPDATED", now.strftime("%d/%m/%Y %H:%M"))
    put("BASE", max(set(base_dates), key=base_dates.count))
    OUTPUT.write_text(html, encoding="utf-8")
    print(f"OK {len(rows)} especies · {now:%d/%m/%Y %H:%M}")


if __name__ == "__main__":
    main()
