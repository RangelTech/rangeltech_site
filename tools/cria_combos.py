"""Cria na Cakto as ofertas-combo dos bumps múltiplos (spec 111 §19.5) e grava em tools/dados/combos.json.

Cada combo é uma oferta do produto principal com preço = principal + bumps marcados (preços já publicados).
Idempotente: o que já está no arquivo não é recriado. Uso: python tools/cria_combos.py [--seco]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".claude" / "skills" / "cakto" / "scripts"))
from cakto import api as _api  # noqa: E402
import time  # noqa: E402


def api(m, path, body=None):
    """Cloudflare da Cakto devolve 429 se for rápido demais: espera e tenta de novo."""
    for i in range(8):
        time.sleep(2.5)
        st, j = _api(m, path, body)
        if st != 429:
            return st, j
        time.sleep(20 * (i + 1))
    return st, j

sys.argv, SECO = [sys.argv[0]], "--seco" in sys.argv
import build  # noqa: E402

LEGADO = {"claude-code--prompts": "3fp3mje", "mentoria-whatsapp--agentes9": "i3gmej4", "caixai--agentes9": "33g8we2", "caixai-sem-ia--agentes9": "384qrad"}
CAMPOS = ("currency", "units", "type", "intervalType", "interval", "recurrence_period", "quantity_recurrences", "trial_days", "max_retries", "retry_interval")


def main() -> None:
    arq = build.COMBOS_ARQ
    feito = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    for k, v in LEGADO.items():
        feito.setdefault(k, v)
    for principal, ks in build.BUMPS_DE.items():
        c = build.CHECKOUTS[principal]
        st, base = api("GET", f"/public_api/offers/{c['oferta']}/")
        assert st == 200, (principal, st)
        for sub in build.subconjuntos(ks):
            slug = build.combo_slug(principal, sub)
            if slug in feito:
                continue
            preco = round(c["valor"] + sum(build.BUMPS[k]["valor"] for k in sub), 2)
            nome = (c["nome"] + " + " + " + ".join(build.BUMPS[k]["nome"] for k in sub))[:250]
            corpo = {"name": nome, "price": preco, "product": base["product"], "default": False, "status": "active", **{x: base[x] for x in CAMPOS if x in base}}
            if SECO:
                print("criaria", slug, preco)
                continue
            st, j = api("POST", "/public_api/offers/", corpo)
            if st not in (200, 201) or not isinstance(j, dict) or not j.get("id"):
                print("ERRO", slug, st, str(j)[:300])
                break
            feito[slug] = j["id"]
            arq.write_text(json.dumps(feito, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
            print("ok", slug, preco, j["id"])
        # §22: "leve os 3" com 30% de desconto nos extras (build.leve3)
        slug = principal + "--tudo"
        if slug not in feito:
            preco = round(c["valor"] + build.leve3(principal), 2)
            nome = (c["nome"] + " + leve os 3")[:250]
            corpo = {"name": nome, "price": preco, "product": base["product"], "default": False, "status": "active", **{x: base[x] for x in CAMPOS if x in base}}
            if SECO:
                print("criaria", slug, preco)
            else:
                st, j = api("POST", "/public_api/offers/", corpo)
                if st in (200, 201) and isinstance(j, dict) and j.get("id"):
                    feito[slug] = j["id"]
                    arq.write_text(json.dumps(feito, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
                    print("ok", slug, preco, j["id"])
                else:
                    print("ERRO", slug, st, str(j)[:300])
    # spec 114: preço exclusivo da tela depois da compra
    for s in build.POS_CATALOGO:
        slug, c = s + "-pos", build.CHECKOUTS[s]
        if slug in feito:
            continue
        preco = build.preco_pos(c["valor"])
        if SECO:
            print("criaria", slug, c["valor"], "->", preco)
            continue
        st, base = api("GET", f"/public_api/offers/{c['oferta']}/")
        assert st == 200, (s, st)
        st, j = api("POST", "/public_api/offers/", {"name": (c["nome"] + " · preço da tela depois da compra")[:250], "price": preco, "product": base["product"], "default": False,
                                                    "status": "active", **{x: base[x] for x in CAMPOS if x in base}})
        if st in (200, 201) and isinstance(j, dict) and j.get("id"):
            feito[slug] = j["id"]
            arq.write_text(json.dumps(feito, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
            print("ok", slug, preco, j["id"])
        else:
            print("ERRO", slug, st, str(j)[:300])
    arq.write_text(json.dumps(feito, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("total", len(feito))


if __name__ == "__main__":
    main()
