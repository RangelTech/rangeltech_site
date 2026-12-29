"""Cria na Cakto os produtos da spec 123: Mentoria em grupo (6 meses, pagamento único) e Comunidade Rangel Tech Pro
(assinatura: mensal, anual e fundadores). Grava os ids públicos de oferta em tools/dados/combos.json (o build.py lê de lá)
e põe os dois produtos nos webhooks do checkout (97267) e da área do aluno (79784), que libera e tira o acesso.

Idempotente. Uso: python tools/cria_comunidade.py [--seco]
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.home() / ".claude" / "skills" / "cakto" / "scripts"))
from cakto import api as _api  # noqa: E402

ARQ = Path(__file__).resolve().parent / "dados" / "combos.json"
IDS = Path(__file__).resolve().parent / "dados" / "comunidade_cakto.json"
SECO = "--seco" in sys.argv
CATEGORIA = "b3f8ca44-f8a3-46bc-b3c3-eece854c4f3c"  # Educacional
ACESSO = "https://user.rangeltech.net/primeiro-acesso"
WEBHOOKS = (97267, 79784)
CAMPOS_OFERTA = ("name", "price", "currency", "units", "default", "product", "status", "type", "intervalType", "interval",
                 "recurrence_period", "quantity_recurrences", "trial_days", "max_retries", "retry_interval")

PRODUTOS = {
    "mentoria-grupo": {
        "name": "Mentoria em grupo com o Lucas Rangel · 6 meses", "price": "1997.00", "type": "unique",
        "description": "Seis meses de grupo com o Lucas Rangel e a equipe para montar a sua IA no seu caso real, com a comunidade "
                       "Rangel Tech Pro inteira liberada (skills, guias e aulas). Resposta em até 1 dia útil. Por Lucas Rangel · Rangel Tech.",
        "salesPage": "https://rangeltech.net/loja/mentoria-grupo/", "paymentMethods": ["pix", "credit_card", "threeDs", "picpay", "googlepay", "applepay"],
    },
    "comunidade": {
        "name": "Comunidade Rangel Tech Pro", "price": "97.00", "type": "subscription",
        "description": "O acervo inteiro da Rangel Tech na sua área do aluno: skills, guias em PDF, cursos rápidos e as novidades de "
                       "todo mês, liberados numa trilha mês a mês, mais o grupo da comunidade e uma live por mês com o Lucas Rangel. "
                       "Cancele quando quiser. Por Lucas Rangel · Rangel Tech.",
        "salesPage": "https://rangeltech.net/loja/comunidade/", "paymentMethods": ["pix", "pix_auto", "credit_card"],
    },
}
# ofertas extras da assinatura (a mensal de R$ 97 é a padrão, criada junto com o produto)
EXTRAS = {
    "comunidade-anual": {"name": "Comunidade Rangel Tech Pro · anual", "price": 797.0, "intervalType": "year", "interval": 1, "recurrence_period": 365},
    "comunidade-fundador": {"name": "Comunidade Rangel Tech Pro · fundadores", "price": 47.0, "intervalType": "month", "interval": 1, "recurrence_period": 30},
}


def api(m, path, body=None):
    for i in range(8):
        time.sleep(2.5)
        st, j = _api(m, path, body)
        if st != 429:
            return st, j
        time.sleep(20 * (i + 1))
    return st, j


def gravar(ids: dict) -> None:
    IDS.write_text(json.dumps(ids, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    combos = json.loads(ARQ.read_text(encoding="utf-8"))
    for k, v in ids.items():
        combos[k] = v["oferta"]
    ARQ.write_text(json.dumps(combos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def oferta_padrao(pid: str) -> dict:
    st, lst = api("GET", f"/public_api/offers/?product={pid}")
    res = lst.get("results", []) if isinstance(lst, dict) else []
    return next((o for o in res if o.get("default")), res[0] if res else {})


def main() -> None:
    ids = json.loads(IDS.read_text(encoding="utf-8")) if IDS.exists() else {}
    for slug, p in PRODUTOS.items():
        if slug in ids:
            continue
        corpo = {**p, "currency": "BRL", "status": "active", "contentDeliveries": ["external"], "emailAccessLink": ACESSO, "category": CATEGORIA}
        if SECO:
            print("criaria", slug, p["price"])
            continue
        st, j = api("POST", "/public_api/products/", corpo)
        if st not in (200, 201) or not isinstance(j, dict) or not j.get("id"):
            sys.exit(f"ERRO {slug} {st} {str(j)[:400]}")
        o = oferta_padrao(j["id"])
        if not o:
            sys.exit(f"ERRO sem oferta padrão {slug}")
        ids[slug] = {"produto": j["id"], "oferta": o["id"]}
        gravar(ids)
        print("ok", slug, j["id"], o["id"], o.get("type"), o.get("intervalType"))
    if "comunidade" in ids:
        st, base = api("GET", f"/public_api/offers/{ids['comunidade']['oferta']}/")
        if st != 200:
            sys.exit(f"ERRO oferta base {st}")
        for slug, e in EXTRAS.items():
            if slug in ids:
                continue
            corpo = {**{c: base[c] for c in CAMPOS_OFERTA if c in base}, **e, "default": False, "status": "active"}
            if SECO:
                print("criaria", slug, e["price"])
                continue
            st, j = api("POST", "/public_api/offers/", corpo)
            if st not in (200, 201) or not isinstance(j, dict) or not j.get("id"):
                sys.exit(f"ERRO {slug} {st} {str(j)[:400]}")
            ids[slug] = {"produto": ids["comunidade"]["produto"], "oferta": j["id"]}
            gravar(ids)
            print("ok", slug, j["id"], j.get("intervalType"), j.get("price"))
    # webhooks: o PUT precisa do corpo inteiro (o PATCH dá 405)
    novos = {v["produto"] for v in ids.values()}
    for wid in WEBHOOKS:
        st, w = api("GET", f"/public_api/webhook/{wid}/")
        if st != 200:
            sys.exit(f"ERRO webhook {wid} {st}")
        atuais = [x["id"] if isinstance(x, dict) else x for x in w.get("products", [])]
        falta = sorted(novos - set(atuais))
        tinha = sorted((e.get("custom_id") if isinstance(e, dict) else e) for e in w.get("events", []))
        eventos = sorted(set(tinha) | {"purchase_approved", "refund", "chargeback", "subscription_created", "subscription_renewed",
                                                       "subscription_canceled", "subscription_renewal_refused"})
        if not falta and eventos == tinha:
            print("webhook", wid, "já ok")
            continue
        corpo = {"name": w["name"], "url": w["url"], "status": w.get("status", "active"), "products": atuais + falta, "events": eventos,
                 "fields": w.get("fields") or {}}
        if SECO:
            print("atualizaria webhook", wid, "+", falta, eventos)
            continue
        st, j = api("PUT", f"/public_api/webhook/{wid}/", corpo)
        print("webhook", wid, st, "produtos", len(corpo["products"]), str(j)[:200] if st >= 300 else "")


if __name__ == "__main__":
    main()
