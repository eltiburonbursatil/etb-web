"""Guarda en dolar/data.json las cotizaciones del día y los últimos 31 días de histórico.

Fuentes: dolarapi.com (vivo) y api.argentinadatos.com (histórico).
Uso: python scripts/update_dolar.py
"""
import json
import time
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "dolar" / "data.json"
ART = timezone(timedelta(hours=-3))
HIST = "https://api.argentinadatos.com/v1/cotizaciones/dolares/"


def get(url):
    err = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"{url}: {err}")


def main():
    live = [
        {k: d.get(k) for k in ("casa", "nombre", "compra", "venta", "fechaActualizacion")}
        for d in get("https://dolarapi.com/v1/dolares")
    ]
    hist = {}
    for key, casa in (("mep", "bolsa"), ("ccl", "contadoconliqui"), ("oficial", "oficial")):
        try:
            hist[key] = [{"fecha": d["fecha"], "venta": d["venta"]} for d in get(HIST + casa)[-31:]]
        except Exception as e:  # noqa: BLE001
            print("Sin histórico de", casa, e)
            hist[key] = []
    now = datetime.now(ART)
    data = {"actualizado": now.strftime("%d/%m/%Y %H:%M"), "fecha": now.strftime("%Y-%m-%d"),
            "live": live, "hist": hist}
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("OK", data["actualizado"], len(live), "cotizaciones")


if __name__ == "__main__":
    main()
