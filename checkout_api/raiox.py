"""Chat Raio-X do Lucas (/diagnostico/): o que precisa de servidor (spec 111 §18).

- IA (9Router do Gesthor, chave rt-site): ajustar a fala pronta, encaixar texto livre numa opção, responder dúvida e
  escrever "o que eu faria no seu lugar". Tudo com prazo curto: se falhar, o chat usa a fala pronta e segue.
- Lead: ficha com nota de 0 a 100 por e-mail para o comercial + evento Lead na API de Conversões da Meta.
- Eventos do funil pela API de Conversões (o pixel do navegador manda os mesmos com o mesmo event_id; a Meta deduplica).
Nada aqui guarda dado pessoal: o lead vai no e-mail e na Meta (telefone e nome embaralhados)."""
from __future__ import annotations

import hashlib
import html
import itertools
import json
import logging
import os
import re
import smtplib
import ssl
import threading
import time
import unicodedata
from email.message import EmailMessage

import httpx

log = logging.getLogger("raiox")

SISTEMA = (
    "Você é a IA do Lucas Rangel, dono da Rangel Tech (Goiânia), que coloca inteligência artificial dentro de empresas há "
    "12 anos (já atendeu operações como Bradesco, Cielo e Drogasil) e criou o Gesthor. Fale como o Lucas: português do "
    "Brasil, direto, caloroso, confiante, frases curtas. Nunca use emoji, travessão, aspas, markdown ou lista com símbolo. "
    "Nunca invente preço nem prometa resultado garantido. Nunca diga que viu perfil, foto, post ou dado da pessoa. "
    "Não fale de política, saúde, sexualidade, raça nem sindicato. Não cite família da pessoa."
)
FATOS = (
    "Fatos que você pode usar: a Rangel Tech é empresa de verdade, CNPJ 65.505.647/0001-10, em Goiânia. O Raio-X é uma "
    "conversa grátis de 30 minutos com o Lucas, que neste mês sai de R$ 997 por R$ 0. Este chat leva 2 minutos e no fim "
    "mostra o caminho certo para a pessoa, com preço quando for produto. Os prints de clientes estão no botão Quem é o Lucas."
)
EVENTOS = {"ViewContent", "Lead", "Schedule", "InitiateCheckout", "Contact", "StartQuiz", "RaioXPasso", "RaioXResultado", "RaioXSemCall", "RaioXVoltou"}
FAIXAS = {"ate100": 5, "ate400": 10, "ate1k": 15, "ate6k": 30, "ate15k": 45, "15kmais": 60}
FATURA = {"ate20k": 4, "ate50k": 8, "ate200k": 14, "ate1m": 18, "1mmais": 20}


def _limpa(t: str, maximo: int = 420) -> str:
    t = re.sub(r"[\U0001F000-\U0001FFFF\u2600-\u27BF]", "", str(t or ""))
    t = t.replace("—", ", ").replace("–", ", ").replace("**", "").replace("“", "").replace("”", "").replace('"', "")
    t = re.sub(r"\s+", " ", t).strip()
    if len(t) > maximo:
        corte = t[:maximo].rsplit(".", 1)[0]
        t = (corte + ".") if len(corte) > 40 else t[:maximo]
    return t


def _curto(v, n=200) -> str:
    return re.sub(r"\s+", " ", str(v or ""))[:n]


def _hash(v: str) -> str:
    return hashlib.sha256(v.strip().lower().encode()).hexdigest()


def _sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


class IA:
    """Cliente do 9Router (formato Anthropic messages). Alterna Claude e Qwen; cada combo já tem o outro como reserva."""

    def __init__(self, url: str, chave: str, transport: httpx.BaseTransport | None = None):
        self.url, self.chave = url, chave
        self.http = httpx.Client(timeout=httpx.Timeout(7.0, connect=3.0), transport=transport)
        self._roda = itertools.cycle(["rt-site-claude", "rt-site-qwen"])
        self._trava = threading.Lock()

    @property
    def ligada(self) -> bool:
        return bool(self.url and self.chave)

    def pedir(self, texto: str, max_tokens: int = 260, rapido: bool = False) -> str:
        """rapido=True: fala e texto livre (a pessoa espera) vão no combo Claude (~1 s; o Qwen é a reserva dentro dele).
        Senão alterna Claude e Qwen; se o primeiro falhar, tenta o outro uma vez."""
        if not self.ligada:
            return ""
        if rapido:
            return self._chama("rt-site-claude", texto, max_tokens, 6.0)
        with self._trava:
            primeiro = next(self._roda)
        segundo = "rt-site-qwen" if primeiro == "rt-site-claude" else "rt-site-claude"
        return self._chama(primeiro, texto, max_tokens, 5.0) or self._chama(segundo, texto, max_tokens, 4.0)

    def _chama(self, modelo: str, texto: str, max_tokens: int, limite: float) -> str:
        corpo = {"model": modelo, "max_tokens": max_tokens, "stream": False, "thinking": {"type": "disabled"},
                 "system": SISTEMA + " " + FATOS, "messages": [{"role": "user", "content": texto}]}
        try:
            r = self.http.post(self.url, json=corpo, headers={"x-api-key": self.chave, "anthropic-version": "2023-06-01"},
                               timeout=httpx.Timeout(limite, connect=3.0))
            if r.status_code != 200:
                log.warning("ia %s -> %s", modelo, r.status_code)
                return ""
            return "".join(b.get("text", "") for b in r.json().get("content", []) if b.get("type") == "text").strip()
        except (httpx.HTTPError, ValueError) as e:
            log.warning("ia %s falhou: %s", modelo, type(e).__name__)
            return ""


def _json_de(t: str) -> dict:
    m = re.search(r"\{.*\}", t or "", re.S)
    if not m:
        return {}
    try:
        return json.loads(m.group(0))
    except ValueError:
        return {}


IG_CODIGO = re.compile(r"[A-Za-z0-9]{4,20}")


def codigo_ig(*fontes) -> str:
    """Codigo do link rastreado do operador do Instagram (ctx.ig ou utm_content=ig-<codigo>)."""
    for f in fontes:
        if not isinstance(f, dict):
            continue
        v = str(f.get("ig") or "") or (str(f.get("utm_content") or "")[3:] if str(f.get("utm_content") or "").startswith("ig-") else "")
        if IG_CODIGO.fullmatch(v):
            return v
    return ""


class Operador:
    """Operador do Instagram (spec 120): quem veio pelo link da DM/carta ja e conhecido. Fala servidor a servidor pela
    rede interna (ig-web:8772/interno); o contexto nunca vai para o navegador, so o primeiro nome."""

    def __init__(self, url: str, transport: httpx.BaseTransport | None = None):
        self.url = url.rstrip("/")
        self.transport = transport
        self._cache: dict[str, tuple[float, dict | None]] = {}

    @property
    def ligado(self) -> bool:
        return bool(self.url)

    def contexto(self, codigo: str) -> dict | None:
        if not (self.ligado and codigo):
            return None
        hit = self._cache.get(codigo)
        if hit and time.time() - hit[0] < 1800:
            return hit[1]
        try:
            with httpx.Client(timeout=3, transport=self.transport) as h:
                r = h.get(f"{self.url}/interno/funil/{codigo}")
            c = r.json() if r.status_code == 200 else None
        except (httpx.HTTPError, ValueError) as e:
            log.info("operador contexto %s: %s", codigo, e)
            return None  # sem cache: tenta de novo na proxima
        self._cache[codigo] = (time.time(), c)
        return c

    def evento(self, codigo: str, tipo: str, dados: dict | None = None) -> None:
        if not (self.ligado and codigo):
            return

        def manda():
            try:
                with httpx.Client(timeout=5, transport=self.transport) as h:
                    h.post(f"{self.url}/interno/funil/{codigo}/evento", json={"tipo": tipo, "dados": dados or {}})
            except httpx.HTTPError as e:
                log.info("operador evento %s %s: %s", codigo, tipo, e)
        threading.Thread(target=manda, daemon=True).start()

    def enriquecer(self, ctx: dict) -> dict:
        """ctx do navegador + o que o operador sabe (so no servidor). Chave _conhecido vinda do navegador e descartada."""
        ctx = {k: v for k, v in (ctx or {}).items() if not str(k).startswith("_")}
        c = self.contexto(codigo_ig(ctx))
        if c:
            ctx["_conhecido"] = c.get("contexto") or ""
            if c.get("cidade") and not ctx.get("cidade"):
                ctx["cidade"] = c["cidade"]
            if c.get("primeiro_nome") and not ctx.get("nome"):
                ctx["nome"] = c["primeiro_nome"]
        return ctx


def contexto_txt(ctx: dict) -> str:
    partes = []
    for k, rotulo in (("nome", "nome"), ("perfil", "perfil"), ("ramo", "ramo"), ("cidade", "cidade"), ("objetivo", "objetivo")):
        if ctx.get(k):
            partes.append(f"{rotulo}: {_curto(ctx[k], 80)}")
    resp = ctx.get("respostas") or {}
    if isinstance(resp, dict):
        for k, v in list(resp.items())[:12]:
            partes.append(f"{_curto(k, 40)}: {_curto(v if not isinstance(v, list) else ', '.join(map(str, v)), 120)}")
    txt = "; ".join(partes)
    if ctx.get("_conhecido"):
        txt += "\nJa conhecemos esta pessoa (veio pelo link que o Lucas mandou no Instagram):\n" + str(ctx["_conhecido"])[:2200]
    return txt


# ------------------------------------------------------------------ loop agêntico leve: gera, revisa por regra, refaz 1 vez
# Um harness completo (Cérebro/Sócio) leva dezenas de segundos; o quiz precisa de 1 a 3 s. Então: a IA gera, o revisor
# abaixo confere as regras da casa em código (rápido e sem custo), e se algo falhar a IA refaz uma vez com a crítica.
# Falhou de novo: vale o texto pronto.
TERCEIROS = re.compile(r"\b(freela\w*|terceiriz\w*|outra empresa|consultori[ao] externa|contrat\w+ (um|uma) (dev|programador|desenvolvedor|agência|empresa)|chatgpt|gemini|copilot|zapier|make\.com|n8n)\b", re.I)
CALL = re.compile(r"\b(call|raio-x|reuni\w+|agend\w+|marc\w+ (um|uma|o|a) (horário|conversa))\b", re.I)
PRECO = re.compile(r"R\$\s?[\d.,]+")


def _numeros(t: str) -> set[str]:
    return set(re.findall(r"\d+(?:[.,]\d+)?", t or ""))


def _cidade_inventada(t: str, ctx: dict) -> bool:
    cid = str(ctx.get("cidade") or "").lower()
    return any(c in t.lower() and c not in cid for c in ("goiânia", "goiania", "aqui em ", "da sua cidade"))


def revisa_fala(base: str, t: str, ctx: dict) -> list[str]:
    erros = []
    if len(t) < 20:
        erros.append("resposta vazia ou curta demais")
    falta = _numeros(base) - _numeros(t)
    if falta:
        erros.append(f"faltou manter estes números da fala original: {', '.join(sorted(falta))}")
    if _cidade_inventada(t, ctx):
        erros.append("citou cidade que não está no contexto")
    if TERCEIROS.search(t):
        erros.append("indicou terceiro ou ferramenta de fora")
    if len(t) > len(base) * 1.8 + 40:
        erros.append("ficou longa demais, mantenha o tamanho da original")
    return erros


def revisa_passos(passos: list[str], oferta: str, ctx: dict) -> list[str]:
    erros = []
    if len(passos) != 3:
        erros.append("precisa de exatamente 3 passos")
    tudo = " ".join(passos)
    if TERCEIROS.search(tudo):
        erros.append("indicou outra pessoa, freelancer, empresa ou ferramenta de fora; quem resolve é o Lucas e a equipe")
    if "sem call" in oferta and CALL.search(tudo):
        erros.append("falou de call, Raio-X ou agendar, mas o caminho é compra direta sem call")
    if PRECO.search(tudo):
        erros.append("citou preço")
    if _cidade_inventada(tudo, ctx):
        erros.append("citou cidade que não está no contexto")
    if any(len(p.split()) > 24 for p in passos):
        erros.append("algum passo passou de 18 palavras")
    return erros


def revisa_livre(texto: str) -> list[str]:
    erros = []
    precos = {p.replace(" ", "") for p in PRECO.findall(texto)} - {"R$997", "R$0"}
    if precos:
        erros.append("citou preço que não está nos fatos: " + ", ".join(sorted(precos)) + ". Diga que o preço certo aparece no resultado")
    if TERCEIROS.search(texto):
        erros.append("indicou terceiro ou ferramenta de fora")
    return erros


def fala(ia: IA, base: str, ctx: dict) -> str:
    base = _curto(base, 400)
    pedido = ("Reescreva a fala abaixo para esta pessoa, mantendo o mesmo sentido, os mesmos números e o mesmo tamanho "
              f"(no máximo 2 frases). Use o ramo se ajudar; cidade só se estiver no contexto (nunca invente cidade). Responda só com a fala.\nContexto: {contexto_txt(ctx)}\nFala: {base}")
    t = _limpa(ia.pedir(pedido, max_tokens=160, rapido=True), 300)
    erros = revisa_fala(base, t, ctx)
    if erros and t:
        t = _limpa(ia.pedir(pedido + f"\n\nSua versão anterior: {t}\nProblemas: {'; '.join(erros)}. Corrija.", max_tokens=160, rapido=True), 300)
        erros = revisa_fala(base, t, ctx)
    if erros:
        log.info("fala revisada caiu na pronta: %s", "; ".join(erros))
        return base
    return t


def livre(ia: IA, pergunta: str, opcoes: list[str], texto: str, ctx: dict) -> dict:
    opcoes = [_curto(o, 80) for o in opcoes[:8]]
    lista = "\n".join(f"{i}: {o}" for i, o in enumerate(opcoes))
    t = ia.pedir(
        "Num quiz, a pessoa respondeu com texto livre. Decida se o texto responde a pergunta, mesmo que de forma indireta "
        "(ex.: 'tenho uma padaria' responde 'sou dono'; 'uns 80 mil' responde a faixa de 50 a 200 mil), e então escolha a opção "
        "mais próxima; ou se é uma dúvida/comentário (ex.: quem é você, é golpe, quanto custa). Responda APENAS um JSON: "
        '{"opcao": numero ou null, "duvida": true/false, "texto": "resposta curta na voz do Lucas, 1 ou 2 frases"}. '
        "Se for dúvida, responda a dúvida e convide a seguir o Raio-X. Se escolheu opção, o texto valida a resposta.\n"
        f"Contexto: {contexto_txt(ctx)}\nPergunta: {_curto(pergunta, 200)}\nOpções:\n{lista}\nTexto da pessoa: {_curto(texto, 300)}",
        max_tokens=220, rapido=True)
    j = _json_de(t)
    erros = revisa_livre(str(j.get("texto") or ""))
    if erros:
        j2 = _json_de(ia.pedir("Responda de novo o pedido abaixo corrigindo: " + "; ".join(erros) + ".\n\nPedido: Pergunta do quiz: "
                               f"{_curto(pergunta, 200)}\nOpções:\n{lista}\nTexto da pessoa: {_curto(texto, 300)}\n"
                               'Responda APENAS um JSON: {"opcao": numero ou null, "duvida": true/false, "texto": "1 ou 2 frases"}.',
                               max_tokens=220, rapido=True))
        j = j2 if j2 and not revisa_livre(str(j2.get("texto") or "")) else {**j, "texto": ""}
    op = j.get("opcao")
    if isinstance(op, str) and op.strip().isdigit():
        op = int(op)
    if not (isinstance(op, int) and not isinstance(op, bool) and 0 <= op < len(opcoes)):
        op = None
    return {"opcao": op, "duvida": bool(j.get("duvida")) and op is None, "texto": _limpa(j.get("texto") or "", 320)}


def resultado(ia: IA, ctx: dict, oferta: str) -> list[str]:
    pedido = (
        "Escreva o que você faria no lugar desta pessoa, em exatamente 3 passos curtos (uma frase cada, máximo 18 palavras), "
        "concretos para o caso dela, sem preço. Os passos levam ao caminho indicado e o 3º passo é esse caminho. Nunca indique "
        "outra pessoa, freelancer, empresa ou ferramenta de fora: quem resolve é você e a sua equipe. Só fale de call ou Raio-X "
        "se o caminho indicado for uma call. Nunca invente cidade. Responda APENAS um JSON: "
        f'{{"passos": ["...", "...", "..."]}}.\nContexto: {contexto_txt(ctx)}\nCaminho indicado: {_curto(oferta, 200)}')

    def ler(t: str) -> list[str]:
        return [p for p in (_limpa(x, 160) for x in (_json_de(t).get("passos") or []) if isinstance(x, str)) if len(p) > 10][:3]

    passos = ler(ia.pedir(pedido, max_tokens=320))
    erros = revisa_passos(passos, oferta, ctx)
    if erros and passos:
        passos = ler(ia.pedir(pedido + f"\n\nSua versão anterior: {json.dumps(passos, ensure_ascii=False)}\nProblemas: {'; '.join(erros)}. Corrija.",
                              max_tokens=320, rapido=True))
        erros = revisa_passos(passos, oferta, ctx)
    if erros:
        log.info("resultado revisado caiu no padrão: %s", "; ".join(erros))
        return []
    return passos


def nota(resp: dict) -> int:
    """Nota de 0 a 100 do lead (spec 111 §18.14): investimento pesa mais, depois porte, dor e urgência."""
    n = FAIXAS.get(str(resp.get("investe") or ""), 0)
    n += FATURA.get(str(resp.get("fatura") or ""), 0)
    dores = resp.get("dores") or []
    n += min(len(dores) if isinstance(dores, list) else 1, 3) * 4
    perda = str(resp.get("perda") or "")
    n += {"ate2k": 1, "ate10k": 3, "ate50k": 5, "50kmais": 6, "naosei": 2}.get(perda, 0)
    if str(resp.get("prazo") or "") == "30d":
        n += 2
    if resp.get("perfil") == "A":
        n += 2
    return max(0, min(100, n))


class Meta:
    """API de Conversões. Sem pixel ou token fica desligada (o pixel do navegador continua)."""

    def __init__(self, pixel: str, token: str, transport: httpx.BaseTransport | None = None):
        self.pixel, self.token = pixel, token
        self.http = httpx.Client(timeout=10.0, transport=transport)

    @property
    def ligada(self) -> bool:
        return bool(self.pixel and self.token)

    def evento(self, nome: str, ev_id: str, url: str, ip: str, ua: str, fbp: str = "", fbc: str = "",
               telefone: str = "", primeiro_nome: str = "", email: str = "", dados: dict | None = None) -> None:
        if not self.ligada:
            return
        ud = {"client_ip_address": ip, "client_user_agent": _curto(ua, 400)}
        if fbp:
            ud["fbp"] = _curto(fbp, 120)
        if fbc:
            ud["fbc"] = _curto(fbc, 200)
        tel = re.sub(r"\D", "", telefone or "")
        if len(tel) in (10, 11):
            tel = "55" + tel
        if tel:
            ud["ph"] = [_hash(tel)]
        if primeiro_nome:
            ud["fn"] = [_hash(_sem_acento(primeiro_nome))]
        if email:
            ud["em"] = [_hash(email)]
        ev = {"event_name": nome, "event_time": int(time.time()), "event_id": _curto(ev_id, 64) or None, "action_source": "website",
              "event_source_url": _curto(url, 300) or "https://rangeltech.net/diagnostico/", "user_data": ud,
              "custom_data": {k: v for k, v in (dados or {}).items() if isinstance(v, (str, int, float))}}

        def manda():
            try:
                r = self.http.post(f"https://graph.facebook.com/v21.0/{self.pixel}/events",
                                   data={"data": json.dumps([ev]), "access_token": self.token})
                if r.status_code != 200:
                    log.warning("capi %s -> %s %s", nome, r.status_code, r.text[:160])
            except httpx.HTTPError as e:
                log.warning("capi %s falhou: %s", nome, type(e).__name__)
        threading.Thread(target=manda, daemon=True).start()


class Correio:
    def __init__(self, host: str, porta: int, usuario: str, senha: str, para: str):
        self.host, self.porta, self.usuario, self.senha, self.para = host, porta, usuario, senha, para
        self.enviados: list[EmailMessage] = []  # para os testes (sem servidor)

    @property
    def ligado(self) -> bool:
        return bool(self.host and self.usuario and self.senha)

    def enviar(self, assunto: str, corpo_html: str, para: str | None = None, responder: str | None = None) -> None:
        m = EmailMessage()
        m["Subject"], m["From"], m["To"] = assunto, f"Rangel Tech <{self.usuario or 'contato@rangeltech.net'}>", para or self.para
        if responder:
            m["Reply-To"] = responder
        m.set_content(re.sub(r"<[^>]+>", " ", corpo_html))
        m.add_alternative(corpo_html, subtype="html")
        self.enviados.append(m)
        if not self.ligado:
            log.info("correio desligado: %s", assunto)
            return

        def manda():
            try:
                if self.porta == 465:
                    with smtplib.SMTP_SSL(self.host, self.porta, context=ssl.create_default_context(), timeout=20) as s:
                        s.login(self.usuario, self.senha)
                        s.send_message(m)
                else:
                    with smtplib.SMTP(self.host, self.porta, timeout=20) as s:
                        s.starttls(context=ssl.create_default_context())
                        s.login(self.usuario, self.senha)
                        s.send_message(m)
            except (OSError, smtplib.SMTPException) as e:
                log.error("e-mail falhou (%s): %s", assunto, type(e).__name__)
        threading.Thread(target=manda, daemon=True).start()


ROTULOS = {
    "perfil": "Quem é", "ramo": "Ramo", "fatura": "Faturamento/mês", "investe": "Investiria", "dores": "Onde perde",
    "perda": "Perde por mês", "objetivo": "Quer", "area": "Área", "hoje": "Hoje é", "quer": "Objetivo", "usa_ia": "Usa IA",
    "prazo": "1º cliente em", "trava": "O que trava", "sonho": "Quer conquistar", "fatura_empresa": "Faturamento da empresa",
}


def ficha_html(lead: dict, n: int) -> str:
    resp = lead.get("respostas") or {}
    rot = lead.get("rotulos") or {}
    linhas = "".join(
        f"<tr><td style='padding:4px 12px 4px 0;color:#666'>{html.escape(ROTULOS.get(k, k))}</td>"
        f"<td style='padding:4px 0'><b>{html.escape(_curto(rot.get(k) or (', '.join(v) if isinstance(v, list) else v), 200))}</b></td></tr>"
        for k, v in resp.items() if k in ROTULOS)
    tel = re.sub(r"\D", "", lead.get("whatsapp") or "")
    zap = f"https://wa.me/55{tel}" if len(tel) in (10, 11) else ""
    cor = "#1a7f5a" if n >= 60 else "#b7791f" if n >= 30 else "#666"
    extra = "".join(f"<li>{html.escape(_curto(x, 160))}</li>" for x in (lead.get("sinais") or [])[:8])
    return (
        "<div style='font-family:Arial,sans-serif;font-size:15px;color:#111'>"
        f"<h2 style='margin:0 0 6px'>Lead do Raio-X: {html.escape(_curto(lead.get('nome'), 80))}</h2>"
        f"<p style='margin:0 0 12px'>Nota <b style='color:{cor};font-size:20px'>{n}</b>/100 · caminho: <b>{html.escape(_curto(lead.get('oferta'), 120))}</b></p>"
        f"<p>WhatsApp: <b>{html.escape(_curto(lead.get('whatsapp'), 30))}</b> {f'· <a href={chr(39)}{zap}{chr(39)}>abrir conversa</a>' if zap else ''}"
        f"{' · e-mail: ' + html.escape(_curto(lead.get('email'), 120)) if lead.get('email') else ''}</p>"
        f"<table style='border-collapse:collapse'>{linhas}</table>"
        f"{'<p style=margin-top:12px>Sinais:</p><ul>' + extra + '</ul>' if extra else ''}"
        f"<p style='color:#888;font-size:12px;margin-top:16px'>Origem: {html.escape(_curto(lead.get('origem'), 200))}</p></div>")


# ------------------------------------------------------------------ agenda (Apps Script na conta do Lucas, spec 111 §14)
from datetime import date, datetime, timedelta, timezone  # noqa: E402

BRT = timezone(timedelta(hours=-3))  # Brasília sem horário de verão
JANELAS = ((9, 0, 12, 0), (14, 0, 18, 0))
DURACAO, FOLGA, AVISO_MIN = timedelta(minutes=30), timedelta(minutes=15), timedelta(hours=4)
FERIADOS = {date(2026, 12, 24), date(2026, 12, 25), date(2026, 12, 31), date(2027, 1, 1), date(2027, 2, 15), date(2027, 2, 16)}
DIAS = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")


def _iso(d: datetime) -> str:
    return d.astimezone(BRT).isoformat(timespec="seconds")


class Agenda:
    def __init__(self, url: str, segredo: str, transport: httpx.BaseTransport | None = None):
        self.url, self.segredo = url, segredo
        self.http = httpx.Client(timeout=25.0, follow_redirects=True, transport=transport)
        self._cache: tuple[float, list] | None = None

    @property
    def ligada(self) -> bool:
        return bool(self.url and self.segredo)

    def _post(self, corpo: dict) -> dict:
        r = self.http.post(self.url, json={**corpo, "segredo": self.segredo})
        try:
            return r.json()
        except ValueError:
            return {"erro": f"http {r.status_code}"}

    def ocupado(self, de: datetime, ate: datetime) -> list[tuple[datetime, datetime]]:
        j = self._post({"acao": "ocupado", "de": _iso(de), "ate": _iso(ate)})
        if "ocupado" not in j:
            raise RuntimeError(str(j.get("erro") or "agenda indisponível"))
        return [(datetime.fromisoformat(a.replace("Z", "+00:00")), datetime.fromisoformat(b.replace("Z", "+00:00"))) for a, b in j["ocupado"]]

    def horarios(self, agora: datetime | None = None, dias_uteis: int = 6) -> list[dict]:
        """Horários livres dos próximos dias úteis, agrupados por dia (cache de 60 s)."""
        usa_cache = agora is None
        if usa_cache and self._cache and time.time() - self._cache[0] < 60:
            return self._cache[1]
        agora = (agora or datetime.now(BRT)).astimezone(BRT)
        dias, d = [], agora.date()
        while len(dias) < dias_uteis:
            if d.weekday() < 5 and d not in FERIADOS:
                dias.append(d)
            d += timedelta(days=1)
        ini = datetime.combine(dias[0], datetime.min.time(), BRT)
        fim = datetime.combine(dias[-1] + timedelta(days=1), datetime.min.time(), BRT)
        busy = self.ocupado(ini, fim)
        saida = []
        for dia in dias:
            livres = []
            for h1, m1, h2, m2 in JANELAS:
                t = datetime(dia.year, dia.month, dia.day, h1, m1, tzinfo=BRT)
                limite = datetime(dia.year, dia.month, dia.day, h2, m2, tzinfo=BRT)
                while t + DURACAO <= limite:
                    if t >= agora + AVISO_MIN and not any(a < t + DURACAO + FOLGA and b > t - FOLGA for a, b in busy):
                        livres.append({"inicio": _iso(t), "hora": t.strftime("%H:%M")})
                    t += DURACAO
            if livres:
                saida.append({"data": dia.isoformat(), "rotulo": f"{DIAS[dia.weekday()]}, {dia.day:02d}/{dia.month:02d}", "horarios": livres})
        if usa_cache:
            self._cache = (time.time(), saida)
        return saida

    def marcar(self, inicio: datetime, titulo: str, descricao: str, email: str, nome: str) -> dict:
        livre = self.ocupado(inicio - FOLGA, inicio + DURACAO + FOLGA)
        if livre:
            raise ValueError("Esse horário acabou de ser ocupado. Escolha outro.")
        j = self._post({"acao": "marcar", "inicio": _iso(inicio), "fim": _iso(inicio + DURACAO), "titulo": titulo,
                        "descricao": descricao, "email": email, "nome": nome})
        if not j.get("id"):
            raise RuntimeError(str(j.get("detalhe") or j.get("erro") or "agenda indisponível"))
        self._cache = None
        return j


def horario_valido(inicio: str) -> datetime:
    t = datetime.fromisoformat(inicio).astimezone(BRT)
    if t.weekday() >= 5 or t.date() in FERIADOS or t.minute % 30 or t.second:
        raise ValueError("Horário inválido.")
    if not any((h1, m1) <= (t.hour, t.minute) and t + DURACAO <= t.replace(hour=h2, minute=m2) for h1, m1, h2, m2 in JANELAS):
        raise ValueError("Horário fora da agenda.")
    if t < datetime.now(BRT) + AVISO_MIN:
        raise ValueError("Esse horário já passou. Escolha outro.")
    return t


# ------------------------------------------------------------------ banco (Postgres unificado da VPS, banco rt_site)
ESQUEMA = """
create table if not exists raiox_sessao (
  id text primary key, criado timestamptz not null default now(), atualizado timestamptz not null default now(),
  passo int not null default 0, perfil text, oferta text, respostas jsonb not null default '{}'::jsonb,
  origem jsonb not null default '{}'::jsonb, concluiu boolean not null default false);
create table if not exists raiox_lead (
  id bigserial primary key, sessao text, criado timestamptz not null default now(), nome text not null, whatsapp text not null,
  email text, nota int, oferta text, respostas jsonb not null default '{}'::jsonb);
create table if not exists raiox_agendamento (
  id bigserial primary key, sessao text, criado timestamptz not null default now(), inicio timestamptz not null,
  nome text, whatsapp text, email text, nota int, evento_id text, meet text);
create table if not exists venda (
  pedido text primary key, criado timestamptz not null default now(), slug text, oferta text, valor numeric, email text, telefone text);
create index if not exists raiox_sessao_criado on raiox_sessao (criado);
create table if not exists raiox_regua (
  lead_id bigint not null, etapa text not null, enviado timestamptz not null default now(), primary key (lead_id, etapa));
alter table venda add column if not exists nome text;
create table if not exists painel_sessao (
  token text primary key, criado timestamptz not null default now(), expira timestamptz not null, ip text);
create table if not exists painel_zap (
  id int primary key, conexao text, estado text, numero text, segredo text, atualizado timestamptz not null default now());
create table if not exists painel_msg (
  id bigserial primary key, criado timestamptz not null default now(), direcao text not null, telefone text, nome text,
  texto text not null, conversa text, chave text unique, status text);
create index if not exists painel_msg_tel on painel_msg (telefone, criado);
"""


class Banco:
    """Sem DATABASE_URL fica desligado (testes e máquina local). Falha de banco nunca derruba o chat."""

    def __init__(self, url: str):
        self.url = url
        self._pronto = False
        self._trava = threading.Lock()

    @property
    def ligado(self) -> bool:
        return bool(self.url)

    def _exec(self, sql: str, params: tuple = (), buscar: bool = False):
        if not self.ligado:
            return None
        import psycopg
        with self._trava:
            try:
                with psycopg.connect(self.url, connect_timeout=5, autocommit=True) as c:
                    if not self._pronto:
                        c.execute(ESQUEMA)
                        self._pronto = True
                    cur = c.execute(sql, params)
                    return cur.fetchall() if buscar else None
            except Exception as e:  # noqa: BLE001
                log.error("banco: %s", type(e).__name__)
                return None

    def progresso(self, sessao: str, passo: int, perfil: str, oferta: str, respostas: dict, origem: dict, concluiu: bool) -> None:
        self._exec("""insert into raiox_sessao (id, passo, perfil, oferta, respostas, origem, concluiu) values (%s,%s,%s,%s,%s,%s,%s)
            on conflict (id) do update set atualizado=now(), passo=greatest(raiox_sessao.passo, excluded.passo), perfil=excluded.perfil,
            oferta=coalesce(excluded.oferta, raiox_sessao.oferta), respostas=excluded.respostas, concluiu=raiox_sessao.concluiu or excluded.concluiu""",
                   (sessao, passo, perfil or None, oferta or None, json.dumps(respostas), json.dumps(origem), concluiu))

    def lead(self, sessao: str, nome: str, whatsapp: str, email: str, nota_: int, oferta: str, respostas: dict) -> None:
        self._exec("insert into raiox_lead (sessao, nome, whatsapp, email, nota, oferta, respostas) values (%s,%s,%s,%s,%s,%s,%s)",
                   (sessao, nome, whatsapp, email or None, nota_, oferta, json.dumps(respostas)))

    def agendamento(self, sessao: str, inicio: datetime, nome: str, whatsapp: str, email: str, nota_: int, evento: str, meet: str) -> None:
        self._exec("insert into raiox_agendamento (sessao, inicio, nome, whatsapp, email, nota, evento_id, meet) values (%s,%s,%s,%s,%s,%s,%s,%s)",
                   (sessao, inicio, nome, whatsapp, email or None, nota_, evento, meet))

    def venda(self, pedido: str, slug: str, oferta: str, valor: float, email: str, telefone: str, nome: str = "") -> None:
        self._exec("insert into venda (pedido, slug, oferta, valor, email, telefone, nome) values (%s,%s,%s,%s,%s,%s,%s) on conflict do nothing",
                   (pedido, slug, oferta, valor, email, telefone, nome or None))

    def linhas(self, sql: str, params: tuple | dict = ()) -> list[dict]:
        """Consulta do painel (spec 116): devolve dicts; sem banco, lista vazia."""
        if not self.ligado:
            return []
        import psycopg
        from psycopg.rows import dict_row
        with self._trava:
            for tentativa in (1, 2):
                c = getattr(self, "_painel_c", None)
                if c is None or c.closed:
                    c = self._painel_c = psycopg.connect(self.url, connect_timeout=5, autocommit=True, row_factory=dict_row)
                try:
                    if not self._pronto:
                        c.execute(ESQUEMA)
                        self._pronto = True
                    cur = c.execute(sql, params)
                    return cur.fetchall() if cur.description else []
                except (psycopg.OperationalError, psycopg.InterfaceError):
                    # conexão do painel caiu (reinício do Postgres): reabre uma vez
                    self._painel_c = None
                    c.close()
                    if tentativa == 2:
                        raise
            return []

    # §22 régua: leads dos últimos 8 dias que não marcaram call (um por WhatsApp, o mais recente)
    def sem_call(self) -> list[dict]:
        linhas = self._exec("""select distinct on (regexp_replace(l.whatsapp, '\\D', '', 'g')) l.id, l.nome, l.whatsapp, l.email, l.oferta, l.nota, l.criado,
              coalesce((select array_agg(etapa) from raiox_regua r where r.lead_id = l.id), '{}')
            from raiox_lead l
            where l.criado > now() - interval '8 days'
              and not exists (select 1 from raiox_agendamento a where a.sessao = l.sessao
                              or regexp_replace(coalesce(a.whatsapp, ''), '\\D', '', 'g') = regexp_replace(l.whatsapp, '\\D', '', 'g'))
              and not exists (select 1 from venda v where v.criado >= l.criado and length(coalesce(v.telefone, '')) > 7
                              and right(regexp_replace(v.telefone, '\\D', '', 'g'), 10) = right(regexp_replace(l.whatsapp, '\\D', '', 'g'), 10))
            order by regexp_replace(l.whatsapp, '\\D', '', 'g'), l.criado desc""", buscar=True) or []
        return [{"id": r[0], "nome": r[1], "whatsapp": r[2], "email": r[3], "oferta": r[4], "nota": r[5], "criado": r[6], "feitas": list(r[7] or [])} for r in linhas]

    def regua_marca(self, lead_id: int, etapas: list[str]) -> None:
        for e in etapas:
            self._exec("insert into raiox_regua (lead_id, etapa) values (%s,%s) on conflict do nothing", (lead_id, e))


# ------------------------------------------------------------------ §22 régua de quem fez o Raio-X e não marcou call
# Não manda WhatsApp sozinho (o número comercial não tem API ligada ao site): o Lucas recebe um resumo com links wa.me de 1 clique,
# com a mensagem pronta; o lead recebe um e-mail curto. Toques: 24 h, 72 h e domingo antes do preço voltar (R$ 997 → R$ 0 até domingo).
# Spec 114: quem recebeu indicação de produto ouve sobre o produto, não sobre call; quem comprou sai da régua.
VOLTA = "https://rangeltech.net/diagnostico/?utm_source=regua&utm_medium=email&utm_campaign=sem_call"


CALLS = ("individual", "individual-6m", "agentes", "projeto", "implantacao-6m", "projetoBC", "prospeccao")


def etapa_regua(criado: datetime, feitas: list[str], agora: datetime) -> tuple[str, list[str]]:
    """Qual toque cabe agora e o que marcar como feito. Domingo engole os anteriores; nunca 2 toques na mesma rodada."""
    a = agora.astimezone(BRT)
    h = (agora - criado).total_seconds() / 3600
    dom = "domingo-" + a.strftime("%Y%m%d")
    if a.weekday() == 6 and 10 <= a.hour < 21 and h >= 6 and dom not in feitas:
        return "domingo", [dom, "24h", "72h"]
    if h >= 72 and "72h" not in feitas and h < 8 * 24:
        return "72h", ["72h", "24h"]
    if 20 <= h < 72 and "24h" not in feitas:
        return "24h", ["24h"]
    return "", []


def _oferta(oferta: str) -> tuple[bool, str]:
    """'individual · Mentoria individual comigo' vira (é call?, nome do que foi indicado)."""
    k, _, h = (oferta or "").partition(" · ")
    return (not h or k.strip() in CALLS), h.strip()


def msg_regua(etapa: str, nome: str, oferta: str) -> str:
    pn = (nome or "").strip().split(" ")[0].title() or "tudo bem"
    call, h = _oferta(oferta)
    if etapa == "24h":
        return (f"Oi {pn}, aqui é o Lucas Rangel. Vi o seu Raio-X de IA de ontem e já enxerguei por onde a IA começa a pagar a conta aí. "
                + ("Separei um horário de 30 minutos para te mostrar. Quer que eu reserve para você?" if call
                   else f"O caminho que eu te indiquei foi: {h}. Ficou alguma dúvida? Pode me perguntar por aqui."))
    if etapa == "72h":
        return (f"Oi {pn}, Lucas aqui. O seu Raio-X mostrou onde o dinheiro está escapando. "
                + ("A call de diagnóstico, que custa R$ 997, está de graça só até domingo à meia-noite. Te mando dois horários?" if call
                   else f"Quer que eu te explique em 1 minuto como isso funciona no seu caso? ({h})"))
    if call:
        return (f"Oi {pn}, último aviso: hoje à meia-noite a call de diagnóstico volta a custar R$ 997. "
                "Ainda dá tempo de garantir de graça. Quer um horário amanhã cedo?")
    return f"Oi {pn}, Lucas aqui de novo. Se ainda quiser resolver o que o seu Raio-X mostrou ({h}), é só me responder aqui."


def email_lead_regua(etapa: str, nome: str) -> tuple[str, str]:
    pn = html.escape((nome or "").strip().split(" ")[0].title())
    if etapa == "domingo":
        assunto, txt = "Hoje à meia-noite o preço volta", "Hoje à meia-noite a call de diagnóstico volta a custar <b>R$ 997</b>. Até lá, é de graça."
    elif etapa == "72h":
        assunto, txt = "O seu Raio-X ainda está esperando", "O seu Raio-X mostrou onde o dinheiro escapa. A call de diagnóstico comigo, de <b>R$ 997</b>, está <b>de graça até domingo</b>."
    else:
        assunto, txt = "Vi o seu Raio-X de IA", "Olhei o seu Raio-X e já sei por onde a IA começa a pagar a conta aí. Em 30 minutos eu te mostro o caminho, sem custo."
    corpo = ("<div style='font-family:Arial,sans-serif;font-size:16px;color:#111;line-height:1.5;max-width:520px'>"
             f"<p>Oi {pn},</p><p>{txt}</p>"
             f"<p><a href='{VOLTA}&utm_content={etapa}' style='display:inline-block;background:#E0A84A;color:#111;padding:12px 18px;border-radius:10px;"
             "text-decoration:none;font-weight:bold'>Escolher meu horário</a></p>"
             "<p>Lucas Rangel<br><span style='color:#666'>Rangel Tech · rangeltech.net</span></p>"
             "<p style='color:#999;font-size:12px'>Você recebeu porque fez o Raio-X de IA em rangeltech.net. Não quer mais? Responda \"sair\".</p></div>")
    return assunto, corpo


def regua_rodada(banco: "Banco", correio: "Correio", agora: datetime | None = None, leads: list[dict] | None = None) -> int:
    """Uma passada: escolhe o toque de cada lead, manda e-mail ao lead e um resumo ao comercial. Devolve quantos toques saíram."""
    agora = agora or datetime.now(timezone.utc)
    a = agora.astimezone(BRT)
    if not (9 <= a.hour < 21):
        return 0
    leads = banco.sem_call() if leads is None else leads
    itens = []
    for l in leads:
        etapa, marca = etapa_regua(l["criado"], l.get("feitas") or [], agora)
        if not etapa:
            continue
        tel = re.sub(r"\D", "", l.get("whatsapp") or "")
        if len(tel) not in (10, 11) or re.search(r"\b(teste|qa)\b", l.get("nome") or "", re.I) or tel.endswith("0000"):
            continue  # lead de QA não vira toque
        from urllib.parse import quote
        texto = msg_regua(etapa, l.get("nome") or "", l.get("oferta") or "")
        itens.append((l, etapa, f"https://wa.me/55{tel}?text={quote(texto)}", texto))
        if l.get("email"):
            assunto, corpo = email_lead_regua(etapa, l.get("nome") or "")
            correio.enviar(assunto, corpo, para=l["email"], responder="comercial@rangeltech.net")
        banco.regua_marca(l["id"], marca)
    if itens:
        nomes = {"24h": "24 horas", "72h": "72 horas", "domingo": "domingo (último dia de graça)"}
        linhas = "".join(
            f"<tr><td style='padding:8px 12px 8px 0'><b>{html.escape(_curto(l.get('nome'), 60))}</b><br><span style='color:#666'>nota {l.get('nota') or 0} · {html.escape(_curto(l.get('oferta'), 60))}</span></td>"
            f"<td style='padding:8px 12px 8px 0'>{nomes[e]}</td><td style='padding:8px 0'><a href='{html.escape(u)}'>mandar no WhatsApp</a></td></tr>"
            for l, e, u, _ in sorted(itens, key=lambda x: -(x[0].get("nota") or 0)))
        correio.enviar(f"[Régua Raio-X] {len(itens)} para chamar agora",
                       "<div style='font-family:Arial,sans-serif;font-size:15px;color:#111'><h2 style='margin:0 0 8px'>Fizeram o Raio-X e não marcaram nem compraram</h2>"
                       "<p>Toque no link: abre o WhatsApp comercial com a mensagem pronta. Maior nota primeiro.</p>"
                       f"<table style='border-collapse:collapse'>{linhas}</table></div>")
    return len(itens)


def regua_loop(banco: "Banco", correio: "Correio", intervalo: int = 1800) -> None:
    """Roda em linha de fundo dentro da API. Com mais de uma réplica, a tabela raiox_regua evita toque duplicado na mesma etapa."""
    def gira():
        time.sleep(60)
        while True:
            try:
                regua_rodada(banco, correio)
            except Exception as e:  # noqa: BLE001
                log.error("régua: %s", type(e).__name__)
            time.sleep(intervalo)
    threading.Thread(target=gira, daemon=True, name="regua").start()


class Aluno:
    """Spec 113: avisa a área do cliente (user.rangeltech.net) de cada venda aprovada e de cada estorno, para a pessoa ver as
    compras e baixar de novo. Falhar aqui não impede a entrega (página de obrigado + e-mail): só fica no log."""

    def __init__(self, url: str, token: str, transport: httpx.BaseTransport | None = None):
        self.url, self.token = url.rstrip("/"), token
        self.http = httpx.Client(timeout=20.0, transport=transport)
        self.enviados: list[tuple[str, dict]] = []

    @property
    def ligado(self) -> bool:
        return bool(self.url and self.token)

    def _post(self, caminho: str, corpo: dict, tentativas: int = 3) -> bool:
        if not self.ligado:
            return False
        for n in range(tentativas):
            try:
                r = self.http.post(self.url + caminho, json=corpo, headers={"Authorization": "Bearer " + self.token})
                if r.status_code < 300:
                    self.enviados.append((caminho, corpo))
                    return True
                if r.status_code < 500:
                    log.error("área do cliente recusou %s: http %s", caminho, r.status_code)
                    return False
            except httpx.HTTPError as e:
                log.warning("área do cliente fora (%s): %s", caminho, e)
            time.sleep(2 * (n + 1))
        log.error("área do cliente não recebeu %s depois de %d tentativas", caminho, tentativas)
        return False

    def compra(self, corpo: dict) -> bool:
        return self._post("/api/compras", corpo)

    def estorno(self, pedido: str) -> bool:
        return self._post(f"/api/compras/{pedido}/estorno", {})
