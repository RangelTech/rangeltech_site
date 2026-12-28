"""API do checkout transparente da loja rangeltech.net (/api/checkout/...). As páginas são estáticas (tools/build.py gera
/checkout/<produto>/); esta API só cria a cobrança na Cakto e acompanha o status. Produtos e ofertas: ofertas.json,
gerado pelo mesmo build.py, então o preço da página e o cobrado vêm da mesma fonte."""
from __future__ import annotations

import asyncio
import html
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
import painel
import raiox

log = logging.getLogger("checkout")
OFERTAS = json.loads((Path(__file__).parent / "ofertas.json").read_text(encoding="utf-8"))
CACHE_TAXAS = 6 * 3600


NOMES_ENTREGA = {"claude": "Guia Claude Code (PDF)", "prompts": "100 prompts (PDF)", "agentes3": "Kit 3 agentes (PDF)", "agentes9": "Pack 9 agentes (PDF)"}


def nome_entrega(item: str) -> str:
    """Nome do link de acesso: os 4 PDFs antigos têm nome próprio; os produtos da loja (spec 112 §6) usam o nome do checkout."""
    return NOMES_ENTREGA.get(item) or OFERTAS.get(item, {}).get("nome") or item


def _env_json(nome: str) -> dict:
    try:
        v = json.loads(os.environ.get(nome) or "{}")
        return v if isinstance(v, dict) else {}
    except ValueError:
        log.error("%s não é JSON válido", nome)
        return {}


def criar_app(client_id: str | None = None, client_secret: str | None = None, transport: httpx.BaseTransport | None = None,
              ia: raiox.IA | None = None, meta: raiox.Meta | None = None, correio: raiox.Correio | None = None,
              entregas: dict | None = None, segredo_webhook: str | None = None, agenda: raiox.Agenda | None = None,
              banco: raiox.Banco | None = None, aluno: raiox.Aluno | None = None, painel_opcoes: dict | None = None,
              operador: raiox.Operador | None = None) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    ia = ia or raiox.IA(os.environ.get("RAIOX_IA_URL", ""), os.environ.get("RAIOX_IA_CHAVE", ""))
    meta = meta or raiox.Meta(os.environ.get("META_PIXEL_ID", ""), os.environ.get("META_CAPI_TOKEN", ""))
    correio = correio or raiox.Correio(os.environ.get("SMTP_HOST", ""), int(os.environ.get("SMTP_PORT") or 465), os.environ.get("SMTP_USER", ""),
                                       os.environ.get("SMTP_PASSWORD", ""), os.environ.get("LEAD_PARA", "comercial@rangeltech.net"))
    entregas = _env_json("ENTREGAS") if entregas is None else entregas
    agenda = agenda or raiox.Agenda(os.environ.get("AGENDA_URL", ""), os.environ.get("AGENDA_SEGREDO", ""))
    banco = banco or raiox.Banco(os.environ.get("DATABASE_URL", ""))
    if banco.ligado and os.environ.get("REGUA_LIGADA", "1") == "1":
        raiox.regua_loop(banco, correio)  # §22: quem fez o Raio-X e não marcou call
    segredo_webhook = os.environ.get("CAKTO_WEBHOOK_SECRET", "") if segredo_webhook is None else segredo_webhook
    aluno = aluno or raiox.Aluno(os.environ.get("ALUNO_URL", "https://user.rangeltech.net"), os.environ.get("ALUNO_API_TOKEN", ""))
    app.state.aluno = aluno
    # spec 120: quem veio pelo link do operador do Instagram ja e conhecido (funil personalizado)
    operador = operador or raiox.Operador(os.environ.get("IG_OPERADOR_URL", "http://ig-web:8772"))
    tarefas: set = set()

    def em_segundo_plano(fn, *a) -> None:
        t = asyncio.create_task(asyncio.to_thread(fn, *a))
        tarefas.add(t)
        t.add_done_callback(tarefas.discard)
    por_oferta = {v["oferta"]: k for k, v in OFERTAS.items()}
    webhooks_vistos: set[str] = set()
    app.state.correio, app.state.meta = correio, meta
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

    def limite(chave: str, ip: str, maximo: int, janela: int = 600) -> None:
        agora = time.time()
        k = chave + ":" + ip
        lst = [t for t in tentativas.get(k, []) if t > agora - janela]
        if len(lst) >= maximo:
            raise HTTPException(429, "Muitas tentativas. Aguarde alguns minutos.")
        tentativas[k] = lst + [agora]

    async def corpo_json(request: Request, maximo: int = 16000) -> dict:
        b = await request.body()
        if len(b) > maximo:
            raise HTTPException(413, "grande demais")
        try:
            j = json.loads(b or b"{}")
        except ValueError:
            raise HTTPException(400, "json inválido")
        if not isinstance(j, dict):
            raise HTTPException(400, "json inválido")
        return j

    def links(slug: str) -> list[dict]:
        return [{"nome": nome_entrega(i), "url": entregas[i]} for i in OFERTAS.get(slug, {}).get("itens", []) if entregas.get(i)]

    # ------------------------------------------------------------ chat Raio-X (spec 111 §18)
    @app.post("/api/raiox/fala")
    async def raiox_fala(request: Request):
        limite("ia", ip_de(request), 120)
        j = await corpo_json(request)
        base = str(j.get("base") or "")
        if not base:
            raise HTTPException(400, "sem fala")
        ctx = await asyncio.to_thread(operador.enriquecer, j.get("contexto") or {})
        return {"texto": await asyncio.to_thread(raiox.fala, ia, base, ctx)}

    @app.post("/api/raiox/livre")
    async def raiox_livre(request: Request):
        limite("ia", ip_de(request), 120)
        j = await corpo_json(request)
        opcoes = [str(o) for o in (j.get("opcoes") or []) if o][:8]
        texto = str(j.get("texto") or "").strip()
        if not texto:
            raise HTTPException(400, "sem texto")
        ctx = await asyncio.to_thread(operador.enriquecer, j.get("contexto") or {})
        r = await asyncio.to_thread(raiox.livre, ia, str(j.get("pergunta") or ""), opcoes, texto, ctx)
        return r

    @app.post("/api/raiox/resultado")
    async def raiox_resultado(request: Request):
        limite("ia", ip_de(request), 120)
        j = await corpo_json(request)
        ctx = await asyncio.to_thread(operador.enriquecer, j.get("contexto") or {})
        return {"passos": await asyncio.to_thread(raiox.resultado, ia, ctx, str(j.get("oferta") or ""))}

    @app.get("/api/raiox/conhecido")
    async def raiox_conhecido(request: Request, ig: str = ""):
        """Abertura personalizada: so o primeiro nome e o @ (o resto do contexto fica no servidor)."""
        limite("conhecido", ip_de(request), 30)
        c = await asyncio.to_thread(operador.contexto, raiox.codigo_ig({"ig": ig}))
        if not c:
            raise HTTPException(404, "desconhecido")
        return {"primeiro_nome": c.get("primeiro_nome") or "", "usuario": c.get("usuario") or ""}

    @app.post("/api/raiox/lead")
    async def raiox_lead(request: Request):
        ip = ip_de(request)
        limite("lead", ip, 6)
        j = await corpo_json(request, 24000)
        nome, tel = str(j.get("nome") or "").strip()[:80], re.sub(r"\D", "", str(j.get("whatsapp") or ""))
        if len(nome) < 2 or len(tel) not in (10, 11, 12, 13):
            raise HTTPException(400, "Confira o nome e o WhatsApp com DDD.")
        resp = j.get("respostas") if isinstance(j.get("respostas"), dict) else {}
        n = raiox.nota(resp)
        lead = {**j, "nome": nome, "respostas": resp, "origem": f"{str(j.get('url') or '')[:160]} · IP {ip}"}
        correio.enviar(f"[Raio-X {n}] {nome} · {str(j.get('oferta') or '')[:60]}", raiox.ficha_html(lead, n))
        sessao = str(j.get("sessao") or "")[:64]
        await asyncio.to_thread(banco.lead, sessao, nome, tel, str(j.get("email") or "")[:160], n, str(j.get("oferta") or "")[:120], resp)
        meta.evento("Lead", str(j.get("event_id") or ""), str(j.get("url") or ""), ip, request.headers.get("user-agent", ""),
                    str(j.get("fbp") or ""), str(j.get("fbc") or ""), tel, nome.split()[0], str(j.get("email") or ""),
                    {"content_name": str(j.get("oferta") or "")[:80], "nota": n, "perfil": str(resp.get("perfil") or "")})
        operador.evento(raiox.codigo_ig(j.get("origem") if isinstance(j.get("origem"), dict) else {}, j.get("contexto") if isinstance(j.get("contexto"), dict) else {}),
                        "lead", {"nome": nome, "whatsapp": tel, "oferta": str(j.get("oferta") or "")[:120], "nota": n})
        log.info("lead raiox nota=%s perfil=%s oferta=%s", n, resp.get("perfil"), j.get("oferta"))
        return {"ok": True, "nota": n}

    @app.post("/api/raiox/progresso")
    async def raiox_progresso(request: Request):
        limite("prog", ip_de(request), 300)
        j = await corpo_json(request)
        sessao = str(j.get("sessao") or "")
        if not re.fullmatch(r"[\w-]{8,64}", sessao):
            raise HTTPException(400, "sessão inválida")
        resp = j.get("respostas") if isinstance(j.get("respostas"), dict) else {}
        origem = j.get("origem") if isinstance(j.get("origem"), dict) else {}
        origem = {k: str(v)[:160] for k, v in list(origem.items())[:12]}
        await asyncio.to_thread(banco.progresso, sessao, int(j.get("passo") or 0), str(j.get("perfil") or "")[:4],
                                str(j.get("oferta") or "")[:120], resp, origem, bool(j.get("concluiu")))
        cod = raiox.codigo_ig(origem)
        if cod and (bool(j.get("concluiu")) or int(j.get("passo") or 0) == 1):
            operador.evento(cod, "concluiu" if j.get("concluiu") else "comecou", {"oferta": str(j.get("oferta") or "")[:120]})
        return {"ok": True}

    @app.get("/api/raiox/horarios")
    async def raiox_horarios(request: Request):
        limite("hor", ip_de(request), 60)
        if not agenda.ligada:
            raise HTTPException(503, "agenda indisponível")
        try:
            return {"dias": await asyncio.to_thread(agenda.horarios)}
        except (RuntimeError, httpx.HTTPError) as e:
            log.error("agenda horarios: %s", e)
            raise HTTPException(503, "agenda indisponível")

    @app.post("/api/raiox/agendar")
    async def raiox_agendar(request: Request):
        ip = ip_de(request)
        limite("agendar", ip, 5)
        if not agenda.ligada:
            raise HTTPException(503, "agenda indisponível")
        j = await corpo_json(request, 24000)
        nome, tel = str(j.get("nome") or "").strip()[:80], re.sub(r"\D", "", str(j.get("whatsapp") or ""))
        email = str(j.get("email") or "").strip().lower()[:160]
        if len(nome) < 2 or len(tel) not in (10, 11, 12, 13):
            raise HTTPException(400, "Confira o nome e o WhatsApp com DDD.")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise HTTPException(400, "Confira o e-mail: o convite com o link da chamada vai para ele.")
        try:
            inicio = raiox.horario_valido(str(j.get("inicio") or ""))
        except ValueError as e:
            raise HTTPException(400, str(e) if str(e) else "Horário inválido.")
        resp = j.get("respostas") if isinstance(j.get("respostas"), dict) else {}
        n = raiox.nota(resp)
        lead = {**j, "nome": nome, "respostas": resp, "origem": f"{str(j.get('url') or '')[:160]} · IP {ip}"}
        desc = (f"Raio-X de IA (grátis) com {nome}. WhatsApp: {tel}. Nota do lead: {n}/100. Caminho: {str(j.get('oferta') or '')[:100]}.\n\n"
                + "\n".join(f"{raiox.ROTULOS.get(k, k)}: {(j.get('rotulos') or {}).get(k) or v}" for k, v in resp.items() if k in raiox.ROTULOS)
                + "\n\nMarcado pelo chat rangeltech.net/diagnostico")
        try:
            ev = await asyncio.to_thread(agenda.marcar, inicio, f"Raio-X de IA · {nome}", desc, email, nome)
        except ValueError as e:
            raise HTTPException(409, str(e))
        except (RuntimeError, httpx.HTTPError) as e:
            log.error("agenda marcar: %s", e)
            raise HTTPException(503, "Não consegui marcar agora. Tente de novo ou chame no WhatsApp.")
        sessao = str(j.get("sessao") or "")[:64]
        await asyncio.to_thread(banco.agendamento, sessao, inicio, nome, tel, email, n, str(ev.get("id")), str(ev.get("meet") or ""))
        quando = f"{raiox.DIAS[inicio.weekday()]}, {inicio.day:02d}/{inicio.month:02d} às {inicio.strftime('%H:%M')}"
        operador.evento(raiox.codigo_ig(j.get("origem") if isinstance(j.get("origem"), dict) else {}), "agendou",
                        {"inicio": quando, "oferta": str(j.get("oferta") or "")[:120]})
        correio.enviar(f"[Call marcada {n}] {nome} · {quando}", raiox.ficha_html(lead, n).replace("Lead do Raio-X", f"Call marcada {quando}:"))
        meta.evento("Schedule", str(j.get("event_id") or ""), str(j.get("url") or ""), ip, request.headers.get("user-agent", ""),
                    str(j.get("fbp") or ""), str(j.get("fbc") or ""), tel, nome.split()[0], email, {"nota": n})
        return {"ok": True, "quando": quando, "meet": ev.get("meet") or ""}

    @app.post("/api/raiox/evento")
    async def raiox_evento(request: Request):
        ip = ip_de(request)
        limite("ev", ip, 200)
        j = await corpo_json(request, 8000)
        nome = str(j.get("evento") or "")
        if nome not in raiox.EVENTOS:
            raise HTTPException(400, "evento desconhecido")
        dados = j.get("dados") if isinstance(j.get("dados"), dict) else {}
        meta.evento(nome, str(j.get("event_id") or ""), str(j.get("url") or ""), ip, request.headers.get("user-agent", ""),
                    str(j.get("fbp") or ""), str(j.get("fbc") or ""), dados=dados)
        return {"ok": True}

    # ------------------------------------------------------------ webhook da Cakto: entrega do bump + Purchase na Meta
    @app.post("/api/checkout/webhook")
    async def webhook(request: Request):
        j = await corpo_json(request, 200000)
        if not segredo_webhook or str(j.get("secret") or "") != segredo_webhook:
            raise HTTPException(403, "segredo inválido")
        d = j.get("data")
        d = d[0] if isinstance(d, list) and d else d
        if j.get("event") in ("refund", "chargeback") and isinstance(d, dict) and d.get("id"):
            if por_oferta.get(str((d.get("offer") or {}).get("id") or "")):
                em_segundo_plano(aluno.estorno, str(d["id"]))  # spec 113: some o botão de baixar na área do cliente
            return {"ok": True, "estorno": True}
        if str(j.get("event") or "").startswith("subscription_") and isinstance(d, dict):
            # assinatura (acompanhamento mensal): a Cakto cobra sozinha; aqui só avisa o Lucas para abrir, manter ou encerrar o atendimento
            que = {"subscription_created": "Assinatura nova", "subscription_renewed": "Assinatura renovada", "subscription_canceled": "Assinatura cancelada",
                   "subscription_renewal_refused": "Cobrança da assinatura recusada"}.get(str(j["event"]), "Assinatura")
            chave = f"{j['event']}:{d.get('id')}"
            slug = por_oferta.get(str((d.get("offer") or {}).get("id") or ""))
            if slug and chave not in webhooks_vistos:
                webhooks_vistos.add(chave)
                cli = d.get("customer") or {}
                nome_, tel_ = html.escape(str(cli.get("name") or "")[:80]), re.sub(r"\D", "", str(cli.get("phone") or ""))
                correio.enviar(f"[{que}] {OFERTAS[slug]['nome']} · {str(cli.get('name') or '')[:60]}",
                               f"<p><b>{nome_}</b> · {html.escape(str(cli.get('email') or ''))}</p><p>{html.escape(OFERTAS[slug]['nome'])}</p>"
                               + (f"<p><a href='https://wa.me/55{tel_[-11:]}'>Chamar no WhatsApp</a></p>" if len(tel_) >= 10 else ""))
            return {"ok": True, "assinatura": bool(slug)}
        if j.get("event") != "purchase_approved" or not isinstance(d, dict):
            return {"ok": True, "ignorado": True}
        pid = str(d.get("id") or "")
        if pid in webhooks_vistos:
            return {"ok": True, "repetido": True}
        webhooks_vistos.add(pid)
        oferta = str((d.get("offer") or {}).get("id") or "")
        slug = por_oferta.get(oferta)
        cli = d.get("customer") or {}
        meta.evento("Purchase", pid, "https://rangeltech.net/checkout/", "", "", telefone=str(cli.get("phone") or ""),
                    primeiro_nome=str(cli.get("name") or "").split(" ")[0], email=str(cli.get("email") or ""),
                    dados={"value": float(d.get("amount") or 0), "currency": "BRL", "content_name": slug or oferta})
        if not slug:
            return {"ok": True, "fora": True}
        principal = OFERTAS[slug]
        banco.venda(pid, slug, oferta, float(d.get("amount") or 0), str(cli.get("email") or ""), str(cli.get("phone") or ""), str(cli.get("name") or "")[:120])
        itens_area = [{"slug": i, "nome": nome_entrega(i), "url": entregas[i]} for i in dict.fromkeys(principal.get("itens", []) + principal.get("extras", [])) if entregas.get(i)]
        if itens_area:  # spec 113: a compra aparece em "Minhas compras" (login e senha vão por e-mail para quem é novo)
            em_segundo_plano(aluno.compra, {"pedido": pid, "slug": slug, "nome": principal["nome"], "valor": float(d.get("amount") or 0),
                                            "cliente": {"nome": str(cli.get("name") or ""), "email": str(cli.get("email") or ""),
                                                        "cpf": str(cli.get("docNumber") or ""), "telefone": str(cli.get("phone") or "")},
                                            "itens": itens_area})
        extras = [{"nome": nome_entrega(i), "url": entregas[i]} for i in principal.get("extras", []) if entregas.get(i)]
        if cli.get("email") and extras:
            itens = "".join(f"<li><a href='{x['url']}'>{x['nome']}</a></li>" for x in extras)
            correio.enviar(f"Seu acesso: {principal['nome']}", f"<p>Oi, {str(cli.get('name') or '').split(' ')[0]}! Obrigado pela compra.</p>"
                           f"<p>Aqui está o que você levou junto:</p><ul>{itens}</ul><p>Lucas Rangel · Rangel Tech</p>", para=str(cli["email"]))
        correio.enviar(f"[Venda] {principal['nome']} · R$ {d.get('amount')}", f"<p>Venda aprovada: <b>{principal['nome']}</b> ({slug}).</p>"
                       f"<p>Cliente: {cli.get('name')} · {cli.get('phone')} · {cli.get('email')}</p>")
        return {"ok": True}

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.get("/api/checkout/status/{pid}")
    async def status(pid: str, p: str = ""):
        if not re.fullmatch(r"[0-9a-f-]{32,40}", pid):
            raise HTTPException(404, "pagamento não encontrado")
        try:
            ped = await asyncio.to_thread(pag.pedido, pid)
        except pagamento.PagamentoErro as e:
            raise HTTPException(e.status, str(e))
        st = ped.get("status")
        r = {"status": st, "pago": st in pagamento.PAGO, "recusado": st in pagamento.RECUSADO}
        oferta = str((ped.get("offer") or {}).get("id") or "") if isinstance(ped.get("offer"), dict) else str(ped.get("offer") or "")
        if r["pago"] and p in OFERTAS and OFERTAS[p]["oferta"] == oferta:
            r["entregas"] = links(p)
        return r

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
            if b.get("utm") and isinstance(b["utm"], dict):
                corpo["metadata"].update({k: str(v)[:80] for k, v in list(b["utm"].items())[:6] if k.startswith("utm_")})
            r = pagamento.resumo(await asyncio.to_thread(pag.criar, corpo))
        except pagamento.PagamentoErro as e:
            raise HTTPException(e.status, str(e))
        except (ValueError, TypeError):
            raise HTTPException(400, "Confira os dados e tente de novo.")
        if r.get("pix"):
            r["pix"]["qr_svg"] = segno.make(r["pix"]["copia_e_cola"], error="m").svg_inline(scale=6, omitsize=True, dark="#0b0c0f", light="#ffffff")
        log.info("checkout: %s %s %s -> %s", slug, corpo["paymentMethod"], r.get("id"), r.get("status"))
        return r

    painel.registrar(app, banco, agenda, OFERTAS, ip_de, limite, corpo_json, **(painel_opcoes or {}))  # spec 116
    return app


app = criar_app()
