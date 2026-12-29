"""Confere na Cakto o preço de cada oferta do checkout (checkout_api/ofertas.json) e corrige a que estiver diferente do site.
A Cakto cobra o preço da OFERTA; se o site muda o preço e a oferta não, o cliente veria um valor e pagaria outro.
Uso: python tools/ajusta_precos.py <prefixo> [<prefixo>...] [--seco]   (ex.: agentes mentoria-grupo)
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".claude" / "skills" / "cakto" / "scripts"))
from cakto import api as _api  # noqa: E402

CAMPOS = ("name", "price", "currency", "units", "default", "product", "status", "type", "intervalType", "interval", "recurrence_period",
          "quantity_recurrences", "trial_days", "max_retries", "retry_interval")
SECO = "--seco" in sys.argv
PREF = [a for a in sys.argv[1:] if not a.startswith("--")]


def api(m, path, body=None):
    for i in range(8):
        time.sleep(2.5)
        st, j = _api(m, path, body)
        if st != 429:
            return st, j
        time.sleep(20 * (i + 1))
    return st, j


ofertas = json.loads((Path(__file__).resolve().parent.parent / "checkout_api" / "ofertas.json").read_text(encoding="utf-8"))
for slug, o in ofertas.items():
    if not any(slug == p or slug.startswith(p + "--") or slug.startswith(p + "-pos") for p in PREF):
        continue
    st, c = api("GET", f"/public_api/offers/{o['oferta']}/")
    if st != 200:
        print("ERRO", slug, st)
        continue
    if abs(float(c["price"]) - float(o["valor"])) < 0.005:
        print("ok", slug, c["price"])
        continue
    print("muda", slug, c["price"], "->", o["valor"])
    if not SECO:
        st, j = api("PUT", f"/public_api/offers/{o['oferta']}/", {**{k: c[k] for k in CAMPOS if k in c}, "price": o["valor"]})
        print("  put", st, str(j)[:160] if st >= 300 else "")
