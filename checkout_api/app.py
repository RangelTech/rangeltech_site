"""API do checkout transparente da loja rangeltech.net (/api/checkout/...). As páginas são estáticas (tools/build.py gera
/checkout/<produto>/); esta API só cria a cobrança na Cakto e acompanha o status. Produtos e ofertas: ofertas.json,
gerado pelo mesmo build.py, então o preço da página e o cobrado vêm da mesma fonte."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import time
from pathlib import Path

import httpx
import segno
from fastapi import FastAPI, HTTPException, Request

import pagamento

log = logging.getLogger("checkout")
OFERTAS = json.loads((Path(__file__).parent / "ofertas.json").read_text(encoding="utf-8"))
CACHE_TAXAS = 6 * 3600


def criar_app(client_id: str | None = None, client_secret: str | None = None, transport: httpx.BaseTransport | None = None) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    cid = os.environ.get("CAKTO_CLIENT_ID", "") if client_id is None else client_id
    sec = os.environ.get("CAKTO_CLIENT_SECRET", "") if client_secret is None else client_secret
    pag = pagamento.Cakto(cid, sec, transport)
    tentativas: dict[str, list[float]] = {}
    taxas: dict = {"em": 0.0, "juros": {}, "taxa": 0.0}

    def produto(slug: str) -> dict:
        p = OFERTAS.get(slug)
        if not p:
            raise HTTPException(404, "produto não encontrado")
        return p

    def ler_taxas() -> tuple[dict[int, float], float]:
        if time.time() - taxas["em"] > CACHE_TAXAS:
            try:
                taxas["juros"], taxas["taxa"] = pag.taxas()
                taxas["em"] = time.time()
            except (pagamento.PagamentoErro, httpx.HTTPError):
                log.warning("taxas da Cakto indisponíveis; mostrando só à vista")
        return taxas["juros"], taxas["taxa"]

    def ip_de(request: Request) -> str:
        return (request.headers.get("cf-connecting-ip") or (request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
                or (request.client.host if request.client else ""))

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.get("/api/checkout/status/{pid}")
    async def status(pid: str):
        if not re.fullmatch(r"[0-9a-f-]{32,40}", pid):
            raise HTTPException(404, "pagamento não encontrado")
        try:
            p = await asyncio.to_thread(pag.pedido, pid)
        except pagamento.PagamentoErro as e:
            raise HTTPException(e.status, str(e))
        st = p.get("status")
        return {"status": st, "pago": st in pagamento.PAGO, "recusado": st in pagamento.RECUSADO}

    @app.get("/api/checkout/{slug}")
    async def dados(slug: str):
        p = produto(slug)
        juros, taxa = await asyncio.to_thread(ler_taxas)
        maximo = p["max_parcelas"] if juros else 1
        return {"nome": p["nome"], "valor": p["valor"], "metodos": p["metodos"], "taxa_servico": taxa,
                "parcelas": pagamento.parcelas(p["valor"], juros, maximo), "sdk_client_id": cid, "ativo": pag.configurado}

    @app.post("/api/checkout/{slug}/pagar")
    async def pagar(slug: str, request: Request):
        p = produto(slug)
        if not pag.configurado:
            raise HTTPException(503, "O pagamento está indisponível agora.")
        ip = ip_de(request)
        agora = time.time()
        lst = [t for t in tentativas.get(ip, []) if t > agora - 600]
        if len(lst) >= 8:
            raise HTTPException(429, "Muitas tentativas. Aguarde alguns minutos e tente de novo.")
        tentativas[ip] = lst + [agora]
        try:
            b = await request.json()
        except ValueError:
            raise HTTPException(400, "Recarregue a página e tente de novo.")
        try:
            corpo = pagamento.montar(p["oferta"], str(b.get("metodo") or ""), b.get("cliente") or {}, str(b.get("fingerprint") or ""), ip,
                                     str(b.get("card_token") or ""), str(b.get("antifraude") or ""), int(b.get("parcelas") or 1),
                                     max_parcelas=p["max_parcelas"], metodos=tuple(p["metodos"]))
            corpo["metadata"] = {"origem": "rangeltech.net", "produto": slug}
            r = pagamento.resumo(await asyncio.to_thread(pag.criar, corpo))
        except pagamento.PagamentoErro as e:
            raise HTTPException(e.status, str(e))
        except (ValueError, TypeError):
            raise HTTPException(400, "Confira os dados e tente de novo.")
        if r.get("pix"):
            r["pix"]["qr_svg"] = segno.make(r["pix"]["copia_e_cola"], error="m").svg_inline(scale=6, omitsize=True, dark="#0b0c0f", light="#ffffff")
        log.info("checkout: %s %s %s -> %s", slug, corpo["paymentMethod"], r.get("id"), r.get("status"))
        return r

    return app


app = criar_app()
