"""Cria na Cakto os produtos da linha Rangel Tech Pro (spec 112 §6): um produto por pacote, guia, código-fonte, kit e
Coleção, com a oferta padrão no preço da §3B, e a oferta-combo do order bump (principal + bump na mesma cobrança).

O link de entrega (emailAccessLink) vem de um arquivo FORA deste repositório público (specs/112_produtos/venda/
entregas_urls.json, gerado por specs/112_produtos/tools/entregas.py). Aqui só ficam os ids públicos de produto e oferta
(tools/dados/pro_cakto.json). Idempotente. Uso: python tools/cria_pro.py [--seco]
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".claude" / "skills" / "cakto" / "scripts"))
from cakto import api as _api  # noqa: E402

import loja_dados as L  # noqa: E402

ARQ = Path(__file__).resolve().parent / "dados" / "pro_cakto.json"
URLS = Path.home() / "Desktop" / "new_ragente" / "specs" / "112_produtos" / "venda" / "entregas_urls.json"
SECO = "--seco" in sys.argv
CATEGORIA = "b3f8ca44-f8a3-46bc-b3c3-eece854c4f3c"  # Educacional (a mesma dos low tickets)
METODOS = ["pix", "credit_card", "threeDs", "picpay", "googlepay", "applepay"]
CAMPOS = ("currency", "units", "type", "intervalType", "interval", "recurrence_period", "quantity_recurrences", "trial_days", "max_retries", "retry_interval")


def api(m, path, body=None):
    """O Cloudflare da Cakto devolve 429 se for rápido demais: espera e tenta de novo."""
    for i in range(8):
        time.sleep(2.5)
        st, j = _api(m, path, body)
        if st != 429:
            return st, j
        time.sleep(20 * (i + 1))
    return st, j


def salvar(feito: dict) -> None:
    ARQ.write_text(json.dumps(feito, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    urls = json.loads(URLS.read_text(encoding="utf-8"))
    feito = json.loads(ARQ.read_text(encoding="utf-8")) if ARQ.exists() else {}
    itens = [(s, p["nome"], p["preco"], p["resumo"]) for s, p in L.PRO.items()]
    itens += [(s, k["nome"], k["preco"], k["chamada"] + " Separados sairiam R$ " + f"{k['separados']:,}".replace(",", ".") + ".") for s, k in L.KITS.items()]
    for slug, nome, preco, desc in itens:
        if slug in feito:
            continue
        corpo = {"name": nome, "description": (desc + " Por Lucas Rangel · Rangel Tech.")[:1000], "price": f"{preco:.2f}", "type": "unique",
                 "currency": "BRL", "status": "active", "salesPage": f"https://rangeltech.net/loja/{slug}/", "paymentMethods": METODOS,
                 "contentDeliveries": ["external"], "emailAccessLink": urls[slug], "category": CATEGORIA}
        if SECO:
            print("criaria", slug, preco)
            continue
        st, j = api("POST", "/public_api/products/", corpo)
        if st not in (200, 201) or not isinstance(j, dict) or not j.get("id"):
            print("ERRO", slug, st, str(j)[:400])
            return
        ofs = j.get("offers") or []
        oferta = next((o["id"] for o in ofs if o.get("default")), ofs[0]["id"] if ofs else "")
        if not oferta:
            st2, lst = api("GET", f"/public_api/offers/?product={j['id']}")
            res = lst.get("results", []) if isinstance(lst, dict) else []
            oferta = next((o["id"] for o in res if o.get("default")), res[0]["id"] if res else "")
        feito[slug] = {"produto": j["id"], "oferta": oferta, "combos": {}}
        salvar(feito)
        print("ok", slug, preco, j["id"], oferta)
    # combos do order bump: oferta do produto principal com preço = principal + bump (§3B)
    for slug, p in L.PRO.items():
        b, valor = p["bump"]
        if slug not in feito or b in feito[slug]["combos"]:
            continue
        st, base = api("GET", f"/public_api/offers/{feito[slug]['oferta']}/")
        if st != 200:
            print("ERRO oferta base", slug, st)
            return
        preco = round(p["preco"] + valor, 2)
        corpo = {"name": f"{p['nome']} + {L.PRO[b]['nome']}"[:250], "price": preco, "product": base["product"], "default": False,
                 "status": "active", **{x: base[x] for x in CAMPOS if x in base}}
        if SECO:
            print("criaria combo", slug, b, preco)
            continue
        st, j = api("POST", "/public_api/offers/", corpo)
        if st not in (200, 201) or not isinstance(j, dict) or not j.get("id"):
            print("ERRO combo", slug, st, str(j)[:300])
            return
        feito[slug]["combos"][b] = j["id"]
        salvar(feito)
        print("ok combo", slug, "+", b, preco, j["id"])
    print("total", len(feito))


if __name__ == "__main__":
    main()
