"""Painel do funil (spec 116): só o Lucas, com uma senha forte. Lê o banco rt_site (Raio-X, contatos, agenda, vendas),
o Umami (visitas) e liga o WhatsApp corporativo pelo rt-canais (Matrix + mautrix-whatsapp). Tudo em /api/painel/*;
a tela é estática (/painel/)."""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import time
import uuid
from pathlib import Path
from typing import Callable

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

import raiox

log = logging.getLogger("painel")
COOKIE = "rt_painel"
DIAS_SESSAO = 30
CONTA_ZAP = 9100001  # conta desta solução no rt-canais (as outras: 7000001, 7999999, 8000001)
PRODUTOS = Path(__file__).parent / "painel_produtos.json"
ROTULOS_VALOR = Path(__file__).parent / "painel_rotulos.json"


# ------------------------------------------------------------------ senha
def hash_senha(senha: str, sal: bytes | None = None) -> str:
    sal = sal or secrets.token_bytes(16)
    h = hashlib.scrypt(senha.encode(), salt=sal, n=2 ** 14, r=8, p=1, dklen=32)
    return f"scrypt:{sal.hex()}:{h.hex()}"  # sem "$": o compose interpola "$" em arquivo de env


def senha_ok(senha: str, guardado: str) -> bool:
    try:
        tipo, sal, h = guardado.split(":")
    except ValueError:
        return False
    if tipo != "scrypt":
        return False
    calc = hashlib.scrypt(senha.encode(), salt=bytes.fromhex(sal), n=2 ** 14, r=8, p=1, dklen=32).hex()
    return hmac.compare_digest(calc, h)


def _sha(x: str) -> str:
    return hashlib.sha256(x.encode()).hexdigest()


def digitos(t: str) -> str:
    return re.sub(r"\D", "", t or "")


def tel_br(t: str) -> str:
    """WhatsApp com país: 62999990000 -> 5562999990000."""
    d = digitos(t)
    return "55" + d if len(d) in (10, 11) else d


# ------------------------------------------------------------------ Umami (visitas), cache de 5 min
class Umami:
    def __init__(self, url: str, usuario: str, senha: str, site: str, transport: httpx.BaseTransport | None = None):
        self.url, self.usuario, self.senha, self.site = url.rstrip("/"), usuario, senha, site
        self.http = httpx.Client(timeout=20, transport=transport)
        self._tok, self._cache = "", {}

    @property
    def ligado(self) -> bool:
        return bool(self.url and self.usuario and self.senha and self.site)

    def _get(self, caminho: str, params: dict) -> object:
        chave = caminho + json.dumps(params, sort_keys=True)
        c = self._cache.get(chave)
        if c and time.time() - c[0] < 300:
            return c[1]
        for tentativa in (1, 2):
            if not self._tok:
                r = self.http.post(self.url + "/api/auth/login", json={"username": self.usuario, "password": self.senha})
                r.raise_for_status()
                self._tok = r.json()["token"]
            r = self.http.get(self.url + caminho, params=params, headers={"Authorization": "Bearer " + self._tok})
            if r.status_code == 401 and tentativa == 1:
                self._tok = ""
                continue
            r.raise_for_status()
            self._cache[chave] = (time.time(), r.json())
            return r.json()
        return None

    def resumo(self, dias: int) -> dict:
        fim = int(time.time() * 1000)
        ini = fim - dias * 86400000
        base = {"startAt": ini, "endAt": fim}
        w = f"/api/websites/{self.site}"
        out = {"stats": self._get(w + "/stats", base),
               "serie": self._get(w + "/pageviews", {**base, "unit": "hour" if dias <= 1 else "day", "timezone": "America/Sao_Paulo"})}
        for tipo in ("url", "referrer", "device", "country", "city", "event", "os", "browser"):
            out[tipo] = self._get(w + "/metrics", {**base, "type": tipo, "limit": 15})
        return out


# ------------------------------------------------------------------ rt-canais (WhatsApp pelo Matrix)
class Zap:
    def __init__(self, url: str, token: str, conta: int = CONTA_ZAP, transport: httpx.BaseTransport | None = None):
        self.url, self.token, self.conta = url.rstrip("/") + "/internal/channels", token, conta
        self.http = httpx.Client(timeout=60, transport=transport)

    @property
    def ligado(self) -> bool:
        return bool(self.token)

    def _r(self, metodo: str, caminho: str, **kw) -> dict:
        r = self.http.request(metodo, self.url + caminho, headers={"Authorization": f"Bearer {self.token}"}, **kw)
        if r.status_code >= 400:
            raise HTTPException(502 if r.status_code >= 500 else 409, f"WhatsApp: {r.text[:160]}")
        return r.json() if r.content else {}

    def conectar(self) -> dict:
        return self._r("POST", "/connections", json={"account_id": self.conta, "provider": "whatsapp", "actor_id": "lucas",
                                                     "consent": {"accepted": True, "version": "rangeltech-painel-2026-12"}, "login_flow": "qr"})

    def status(self, cid: str) -> dict:
        return self._r("GET", f"/connections/{cid}", params={"account_id": self.conta})

    def entrega(self, cid: str, url: str, segredo: str) -> dict:
        return self._r("PUT", f"/connections/{cid}/delivery", json={"account_id": self.conta, "webhook_url": url,
                                                                   "webhook_secret": segredo, "inbox_ref": "rangeltech-painel"})

    def desconectar(self, cid: str) -> dict:
        return self._r("POST", f"/connections/{cid}/disconnect", json={"account_id": self.conta, "actor_id": "lucas"})

    def conversa(self, cid: str, telefone: str) -> str:
        return str(self._r("POST", f"/connections/{cid}/conversations", json={"account_id": self.conta, "phone": telefone})["conversation_ref"])

    def enviar(self, cid: str, conversa: str, texto: str, chave: str) -> dict:
        return self._r("POST", f"/connections/{cid}/send", json={"account_id": self.conta, "idempotency_key": chave,
                                                                "conversation_ref": conversa, "text": texto})


def assinatura_ok(segredo: str, ts: str, assinatura: str, corpo: bytes, tolerancia: int = 300) -> bool:
    try:
        t = int(ts)
    except (TypeError, ValueError):
        return False
    if abs(time.time() - t) > tolerancia:
        return False
    esperado = "sha256=" + hmac.new(segredo.encode(), f"{t}.".encode() + corpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, assinatura or "")


def qr_svg(texto: str) -> str:
    try:
        import segno
        return segno.make(texto, error="m").svg_inline(scale=5, border=2, omitsize=True, dark="#0b0c0f", light="#ffffff")
    except Exception:  # noqa: BLE001
        return ""


# ------------------------------------------------------------------ rotas
def registrar(app: FastAPI, banco: raiox.Banco, agenda: raiox.Agenda, ofertas: dict, ip_de: Callable, limite: Callable,
              corpo_json: Callable, senha_hash: str | None = None, umami: Umami | None = None, zap: Zap | None = None,
              webhook_base: str | None = None) -> None:
    senha_hash = os.environ.get("PAINEL_SENHA_HASH", "") if senha_hash is None else senha_hash
    umami = umami or Umami(os.environ.get("UMAMI_URL", "https://metricas.rangeltech.net"), os.environ.get("UMAMI_USUARIO", ""),
                           os.environ.get("UMAMI_SENHA", ""), os.environ.get("UMAMI_SITE", "358ca3b4-0801-4a18-9b67-4d4e98ad5213"))
    zap = zap or Zap(os.environ.get("CANAIS_URL", "http://rt-gateway:8100"), os.environ.get("CANAIS_TOKEN", ""))
    # o rt-gateway sai por proxy (só fala direto com quem está no NO_PROXY dele): o webhook vem pela URL pública, assinado
    webhook_base = (os.environ.get("PAINEL_WEBHOOK_BASE", "https://rangeltech.net") if webhook_base is None else webhook_base).rstrip("/")
    produtos = json.loads(PRODUTOS.read_text(encoding="utf-8")) if PRODUTOS.exists() else []
    rot_valor = json.loads(ROTULOS_VALOR.read_text(encoding="utf-8")) if ROTULOS_VALOR.exists() else {}
    falhas: dict[str, list[float]] = {}

    def exigir(request: Request) -> None:
        if not senha_hash or not banco.ligado:
            raise HTTPException(503, "painel desligado")
        tok = request.cookies.get(COOKIE) or ""
        if not tok or not banco.linhas("select 1 from painel_sessao where token=%s and expira > now()", (_sha(tok),)):
            raise HTTPException(401, "entre com a senha")
        if request.method == "POST" and request.headers.get("x-painel") != "1":
            raise HTTPException(403, "origem inválida")

    def dias_de(request: Request) -> int:
        try:
            return max(1, min(365, int(request.query_params.get("dias") or 7)))
        except ValueError:
            return 7

    def sem_cache(dados) -> JSONResponse:
        return JSONResponse(json.loads(json.dumps(dados, default=str)), headers={"Cache-Control": "no-store"})

    # ---- entrar / sair
    @app.post("/api/painel/entrar")
    async def entrar(request: Request):
        if not senha_hash or not banco.ligado:
            raise HTTPException(503, "painel desligado")
        ip = ip_de(request)
        agora = time.time()
        erros = [t for t in falhas.get(ip, []) if t > agora - 900]
        if len(erros) >= 5:  # 5 senhas erradas em 15 min bloqueiam o IP; login certo não conta
            raise HTTPException(429, "Muitas tentativas. Aguarde alguns minutos.")
        j = await corpo_json(request, 2000)
        if not senha_ok(str(j.get("senha") or ""), senha_hash):
            falhas[ip] = erros + [agora]
            log.warning("painel: senha errada de %s", ip)
            raise HTTPException(401, "senha incorreta")
        tok = secrets.token_urlsafe(32)
        banco.linhas("insert into painel_sessao (token, expira, ip) values (%s, now() + make_interval(days => %s), %s)",
                     (_sha(tok), DIAS_SESSAO, ip[:64]))
        banco.linhas("delete from painel_sessao where expira < now()")
        r = JSONResponse({"ok": True})
        r.set_cookie(COOKIE, tok, max_age=DIAS_SESSAO * 86400, httponly=True, secure=os.environ.get("PAINEL_COOKIE_INSEGURO") != "1",
                     samesite="strict", path="/api/painel")
        return r

    @app.post("/api/painel/sair")
    async def sair(request: Request):
        tok = request.cookies.get(COOKIE) or ""
        if tok:
            banco.linhas("delete from painel_sessao where token=%s", (_sha(tok),))
        r = JSONResponse({"ok": True})
        r.delete_cookie(COOKIE, path="/api/painel")
        return r

    @app.get("/api/painel/eu")
    async def eu(request: Request):
        exigir(request)
        return {"ok": True}

    # ---- visão geral (Hoje + Funil)
    @app.get("/api/painel/resumo")
    async def resumo(request: Request):
        exigir(request)
        d = dias_de(request)
        p = {"d": d}
        funil = banco.linhas("""
            select count(*) as comecou,
              count(*) filter (where passo >= 1) as p1, count(*) filter (where passo >= 2) as p2, count(*) filter (where passo >= 3) as p3,
              count(*) filter (where passo >= 4) as p4, count(*) filter (where passo >= 5) as p5, count(*) filter (where passo >= 6) as p6,
              count(*) filter (where passo >= 7) as p7, count(*) filter (where concluiu or passo = 99) as resultado
            from raiox_sessao where criado > now() - make_interval(days => %(d)s)""", p)[0]
        funil["contato"] = banco.linhas("select count(distinct regexp_replace(whatsapp, '\\D', '', 'g')) as n from raiox_lead where criado > now() - make_interval(days => %(d)s)", p)[0]["n"]
        funil["agendou"] = banco.linhas("select count(*) as n from raiox_agendamento where criado > now() - make_interval(days => %(d)s)", p)[0]["n"]
        v = banco.linhas("select count(*) as n, coalesce(sum(valor), 0) as total from venda where criado > now() - make_interval(days => %(d)s)", p)[0]
        funil["comprou"], funil["faturado"] = v["n"], float(v["total"])
        origens = banco.linhas("""
            select coalesce(nullif(origem->>'utm_source', ''), nullif(substring(origem->>'ref' from '://(?:www\\.|m\\.|l\\.)?([^/]+)'), ''), 'direto') as origem,
              count(*) as sessoes, count(*) filter (where concluiu or passo = 99) as resultado,
              count(*) filter (where exists (select 1 from raiox_lead l where l.sessao = s.id)) as contato
            from raiox_sessao s where criado > now() - make_interval(days => %(d)s) group by 1 order by 2 desc limit 15""", p)
        campanhas = banco.linhas("""
            select coalesce(nullif(origem->>'utm_campaign', ''), '(sem campanha)') as campanha, coalesce(origem->>'utm_content', '') as anuncio,
              count(*) as sessoes, count(*) filter (where concluiu or passo = 99) as resultado
            from raiox_sessao where criado > now() - make_interval(days => %(d)s) and origem ? 'utm_source' group by 1, 2 order by 3 desc limit 20""", p)
        perfis = banco.linhas("""
            select coalesce(perfil, '?') as perfil, count(*) as n, count(*) filter (where concluiu or passo = 99) as resultado
            from raiox_sessao where criado > now() - make_interval(days => %(d)s) group by 1 order by 2 desc""", p)
        aparelhos = banco.linhas("""
            select coalesce(origem->>'aparelho', '?') as aparelho, count(*) as n from raiox_sessao
            where criado > now() - make_interval(days => %(d)s) group by 1 order by 2 desc""", p)
        hoje = {
            "calls": banco.linhas("""select inicio, nome, whatsapp, email, meet, nota from raiox_agendamento
                                    where inicio >= date_trunc('day', now() at time zone 'America/Sao_Paulo') at time zone 'America/Sao_Paulo'
                                      and inicio < now() + interval '7 days' order by inicio"""),
            "contatos_24h": banco.linhas("select count(*) as n from raiox_lead where criado > now() - interval '24 hours'")[0]["n"],
            "vendas_hoje": banco.linhas("""select count(*) as n, coalesce(sum(valor), 0) as total from venda
                                          where criado >= date_trunc('day', now() at time zone 'America/Sao_Paulo') at time zone 'America/Sao_Paulo'""")[0],
            "parou_24h": banco.linhas("""select count(*) as n from raiox_sessao where criado > now() - interval '24 hours'
                                       and passo between 1 and 7 and not concluiu""")[0]["n"],
            "msgs_novas": banco.linhas("select count(*) as n from painel_msg where direcao = 'in' and criado > now() - interval '24 hours'")[0]["n"],
        }
        visitas = None
        if umami.ligado:
            try:
                st = umami.resumo(d)
                diag = sum(int(x.get("y") or 0) for x in (st.get("url") or []) if str(x.get("x") or "").startswith("/diagnostico"))
                visitas = {"pessoas": st["stats"]["visitors"]["value"], "visitas": st["stats"]["visits"]["value"],
                           "paginas": st["stats"]["pageviews"]["value"], "diagnostico": diag}
            except Exception as e:  # noqa: BLE001
                log.warning("umami: %s", type(e).__name__)
        return sem_cache({"dias": d, "funil": funil, "visitas": visitas, "origens": origens, "campanhas": campanhas, "perfis": perfis,
                          "aparelhos": aparelhos, "hoje": hoje})

    # ---- pessoas
    @app.get("/api/painel/pessoas")
    async def pessoas(request: Request):
        exigir(request)
        d = dias_de(request)
        filtro = request.query_params.get("filtro") or "todos"
        busca = (request.query_params.get("q") or "").strip().lower()[:80]
        if filtro == "anonimos":
            linhas = banco.linhas("""
                select s.id as sessao, s.criado, s.atualizado, s.passo, s.perfil, s.oferta, s.respostas, s.origem, s.concluiu
                from raiox_sessao s where s.criado > now() - make_interval(days => %(d)s)
                  and not exists (select 1 from raiox_lead l where l.sessao = s.id) order by s.atualizado desc limit 300""", {"d": d})
            return sem_cache({"pessoas": linhas, "rotulos": raiox.ROTULOS, "valores": rot_valor})
        linhas = banco.linhas("""
            with l as (
              select distinct on (right(regexp_replace(whatsapp, '\\D', '', 'g'), 10)) id, sessao, criado, nome, whatsapp, email, nota, oferta, respostas
              from raiox_lead where criado > now() - make_interval(days => %(d)s)
              order by right(regexp_replace(whatsapp, '\\D', '', 'g'), 10), criado desc)
            select l.id, l.sessao, l.criado, l.nome, l.whatsapp, l.email, l.nota, l.oferta, s.atualizado,
              l.respostas || coalesce(s.respostas, '{}'::jsonb) as respostas, right(regexp_replace(l.whatsapp, '\\D', '', 'g'), 10) as tel10,
              s.passo, s.perfil, s.origem, coalesce(s.concluiu, false) as concluiu, s.oferta as oferta_sessao,
              (select json_agg(json_build_object('inicio', a.inicio, 'meet', a.meet) order by a.inicio) from raiox_agendamento a
                 where a.sessao = l.sessao or right(regexp_replace(coalesce(a.whatsapp, ''), '\\D', '', 'g'), 10) = right(regexp_replace(l.whatsapp, '\\D', '', 'g'), 10)) as calls,
              (select json_agg(json_build_object('pedido', v.pedido, 'slug', v.slug, 'valor', v.valor, 'criado', v.criado) order by v.criado) from venda v
                 where (length(coalesce(v.telefone, '')) > 7 and right(regexp_replace(v.telefone, '\\D', '', 'g'), 10) = right(regexp_replace(l.whatsapp, '\\D', '', 'g'), 10))
                    or (l.email is not null and lower(v.email) = lower(l.email))) as compras,
              (select array_agg(etapa order by enviado) from raiox_regua r where r.lead_id = l.id) as regua,
              (select count(*) from painel_msg m where m.telefone like '%%' || right(regexp_replace(l.whatsapp, '\\D', '', 'g'), 8)) as msgs
            from l left join raiox_sessao s on s.id = l.sessao
            order by l.criado desc limit 500""", {"d": d})
        for x in linhas:
            x["comprou"] = bool(x.get("compras"))
            x["agendou"] = bool(x.get("calls"))
            x["parou"] = not x["comprou"] and not x["agendou"]
            x["wa"] = tel_br(x.get("whatsapp") or "")
        if filtro == "parou":
            linhas = [x for x in linhas if x["parou"]]
        elif filtro == "agendou":
            linhas = [x for x in linhas if x["agendou"]]
        elif filtro == "comprou":
            linhas = [x for x in linhas if x["comprou"]]
        if busca:
            linhas = [x for x in linhas if busca in (str(x.get("nome") or "") + " " + str(x.get("email") or "") + " " + str(x.get("whatsapp") or "")).lower()]
        return sem_cache({"pessoas": linhas, "rotulos": raiox.ROTULOS, "valores": rot_valor})

    # ---- vendas
    @app.get("/api/painel/vendas")
    async def vendas(request: Request):
        exigir(request)
        d = dias_de(request)
        linhas = banco.linhas("""select pedido, criado, slug, oferta, valor, nome, email, telefone from venda
                                 where criado > now() - make_interval(days => %(d)s) order by criado desc limit 500""", {"d": d})
        for x in linhas:
            x["produto"] = (ofertas.get(x.get("slug") or "") or {}).get("nome") or x.get("slug")
            x["wa"] = tel_br(x.get("telefone") or "")
        return sem_cache({"vendas": linhas, "total": sum(float(x["valor"] or 0) for x in linhas)})

    # ---- agenda
    @app.get("/api/painel/agenda")
    async def agenda_(request: Request):
        exigir(request)
        calls = banco.linhas("""select a.inicio, a.criado, a.nome, a.whatsapp, a.email, a.nota, a.meet, s.respostas, s.oferta
                                from raiox_agendamento a left join raiox_sessao s on s.id = a.sessao
                                where a.inicio > now() - interval '7 days' order by a.inicio limit 200""")
        for x in calls:
            x["wa"] = tel_br(x.get("whatsapp") or "")
        livres, erro = [], ""
        if agenda.ligada:
            try:
                import asyncio
                livres = await asyncio.to_thread(agenda.horarios)
            except Exception as e:  # noqa: BLE001
                erro = "agenda do Google indisponível agora"
                log.warning("painel agenda: %s", type(e).__name__)
        return sem_cache({"calls": calls, "livres": livres, "erro": erro, "rotulos": raiox.ROTULOS, "valores": rot_valor})

    # ---- métricas do Umami
    @app.get("/api/painel/metricas")
    async def metricas(request: Request):
        exigir(request)
        if not umami.ligado:
            raise HTTPException(503, "Umami sem credencial no painel")
        try:
            import asyncio
            return sem_cache(await asyncio.to_thread(umami.resumo, dias_de(request)))
        except httpx.HTTPError as e:
            log.warning("umami: %s", e)
            raise HTTPException(502, "Umami não respondeu")

    # ---- produtos
    @app.get("/api/painel/produtos")
    async def produtos_(request: Request):
        exigir(request)
        return sem_cache({"produtos": produtos})

    # ---- WhatsApp
    def zap_linha() -> dict | None:
        r = banco.linhas("select * from painel_zap where id = 1")
        return r[0] if r else None

    def zap_vista(view: dict | None = None) -> dict:
        k = zap_linha()
        if view and k:
            con = view.get("connection") or view
            num = digitos(str(con.get("external_label") or ""))
            banco.linhas("update painel_zap set estado=%s, numero=case when %s <> '' then %s else numero end, atualizado=now() where id=1",
                         (con.get("state") or "pending_auth", num, num))
            k = zap_linha()
        passo = (view or {}).get("step") or {}
        qr = str((passo.get("qr") or {}).get("data") or "")
        return {"ligado": zap.ligado, "estado": (k or {}).get("estado") or "desligado", "numero": (k or {}).get("numero") or "",
                "qr_img": qr if qr.startswith("data:image") else "", "qr_svg": qr_svg(qr) if qr and not qr.startswith("data:") else "",
                "codigo": passo.get("pairing_code") or ""}

    @app.get("/api/painel/zap")
    async def zap_estado(request: Request):
        exigir(request)
        k = zap_linha()
        view = None
        if k and k.get("conexao") and k.get("estado") != "connected" and zap.ligado:
            try:
                import asyncio
                view = await asyncio.to_thread(zap.status, k["conexao"])
            except HTTPException as e:
                log.warning("zap status: %s", e.detail)
        return sem_cache(zap_vista(view))

    @app.post("/api/painel/zap/conectar")
    async def zap_conectar(request: Request):
        exigir(request)
        if not zap.ligado:
            raise HTTPException(503, "WhatsApp sem token do rt-canais")
        import asyncio
        view = await asyncio.to_thread(zap.conectar)
        con = view.get("connection") or view
        segredo = secrets.token_urlsafe(32)
        banco.linhas("""insert into painel_zap (id, conexao, estado, numero, segredo) values (1, %s, %s, '', %s)
                        on conflict (id) do update set conexao=excluded.conexao, estado=excluded.estado, segredo=excluded.segredo, atualizado=now()""",
                     (con["id"], con.get("state") or "pending_auth", segredo))
        await asyncio.to_thread(zap.entrega, con["id"], webhook_base + "/api/painel/zap/webhook", segredo)
        return sem_cache(zap_vista(view))

    @app.post("/api/painel/zap/desconectar")
    async def zap_desconectar(request: Request):
        exigir(request)
        k = zap_linha()
        if k and k.get("conexao"):
            import asyncio
            try:
                await asyncio.to_thread(zap.desconectar, k["conexao"])
            except HTTPException as e:
                log.warning("zap desconectar: %s", e.detail)
            banco.linhas("update painel_zap set estado='disconnected', atualizado=now() where id=1")
        return sem_cache(zap_vista())

    @app.post("/api/painel/zap/enviar")
    async def zap_enviar(request: Request):
        exigir(request)
        j = await corpo_json(request, 8000)
        tel, texto = tel_br(str(j.get("telefone") or "")), str(j.get("texto") or "").strip()
        if len(tel) < 12 or not texto:
            raise HTTPException(400, "Confira o telefone e a mensagem.")
        k = zap_linha()
        if not k or k.get("estado") not in ("connected", "degraded"):
            raise HTTPException(409, "Conecte o WhatsApp antes (aba WhatsApp).")
        chave = str(j.get("chave") or uuid.uuid4())[:80]
        if banco.linhas("select 1 from painel_msg where chave=%s", (chave,)):
            return {"ok": True, "repetido": True}
        import asyncio
        conversa = await asyncio.to_thread(zap.conversa, k["conexao"], tel)
        r = await asyncio.to_thread(zap.enviar, k["conexao"], conversa, texto[:4000], chave)
        banco.linhas("insert into painel_msg (direcao, telefone, nome, texto, conversa, chave, status) values ('out', %s, %s, %s, %s, %s, %s) on conflict (chave) do nothing",
                     (tel, str(j.get("nome") or "")[:120] or None, texto[:4000], conversa, chave, str(r.get("status") or "enviado")[:40]))
        return {"ok": True}

    @app.get("/api/painel/zap/conversas")
    async def zap_conversas(request: Request):
        exigir(request)
        tel = digitos(request.query_params.get("tel") or "")
        if tel:
            return sem_cache({"mensagens": banco.linhas("""select criado, direcao, texto, status, nome from painel_msg
                                                         where right(telefone, 10) = right(%s, 10) order by criado limit 500""", (tel,))})
        return sem_cache({"conversas": banco.linhas("""
            select distinct on (right(telefone, 10)) telefone, criado, direcao, texto,
              (select max(nome) from painel_msg n where right(n.telefone, 10) = right(m.telefone, 10)) as nome,
              (select max(l.nome) from raiox_lead l where right(regexp_replace(l.whatsapp, '\\D', '', 'g'), 10) = right(m.telefone, 10)) as lead,
              (select count(*) from painel_msg n where right(n.telefone, 10) = right(m.telefone, 10)) as total
            from painel_msg m where telefone is not null order by right(telefone, 10), criado desc""")})

    @app.post("/api/painel/zap/webhook")
    async def zap_webhook(request: Request):
        k = zap_linha()
        corpo = await request.body()
        if not k or not assinatura_ok(k.get("segredo") or "", request.headers.get("x-luar-timestamp", ""),
                                      request.headers.get("x-luar-signature", ""), corpo):
            return JSONResponse({"detail": "assinatura"}, status_code=401)
        ev = json.loads(corpo)
        tipo = ev.get("type")
        if tipo == "connection.state":
            st = (ev.get("state") or {}).get("state")
            if st:
                banco.linhas("update painel_zap set estado=%s, atualizado=now() where id=1", (st,))
            return {"ok": True}
        if tipo != "message.created":
            return {"ok": True, "ignorado": tipo}
        conv, msg = ev.get("conversation") or {}, ev.get("message") or {}
        externo = str(conv.get("external_id") or "")
        # contato do WhatsApp: o id na rede é o número (5562...); contas novas podem vir como "lid-..." (sem número)
        tel = digitos(externo.split("@")[0]) if externo and not externo.startswith("lid") else externo
        if not tel:
            return {"ok": True}
        direcao = "out" if msg.get("direction") in ("outgoing", "outgoing_echo") else "in"
        texto = str(msg.get("text") or "").strip() or "[anexo]"
        chave = "msg:" + str(msg.get("external_id") or ev.get("event_id") or uuid.uuid4())
        nome = str((conv.get("contact") or {}).get("name") or conv.get("name") or "")[:120] or None
        banco.linhas("insert into painel_msg (direcao, telefone, nome, texto, conversa, chave, status) values (%s,%s,%s,%s,%s,%s,'recebido') on conflict (chave) do nothing",
                     (direcao, tel, nome, texto[:4000], externo, chave))
        return {"ok": True}
