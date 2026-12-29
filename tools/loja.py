"""Prateleira rangeltech.net/loja/ (spec 112 §6): loja com todos os produtos num lugar só.

- checkouts_pro(): entradas do checkout próprio para a linha Rangel Tech Pro (pacotes, guias, M1, kits, Coleção) e as
  ofertas-combo do order bump. build.py junta com os outros checkouts (o mesmo ofertas.json cobra e mostra o preço).
- gerar(raiz, checkouts, codigo, faq): vitrine /loja/ e uma landing de venda por item em /loja/<slug>/ (loja_landing.py + loja_dores.py).
"""
from __future__ import annotations

import html
import json
import math
import urllib.parse
from pathlib import Path

import loja_dados as L
from loja_dores import D
from loja_pare import PARE

PRO_CAKTO = json.loads((Path(__file__).resolve().parent / "dados" / "pro_cakto.json").read_text(encoding="utf-8"))
WA = "https://wa.me/5562999671998"
DEPOIS = "Assim que o pagamento for aprovado, o acesso chega no seu e-mail e aparece aqui nesta tela."
TIPO = {"carreira": "Guia em PDF", "fonte": "Código-fonte + guia"}
CSS_V = "9"
IMG_V = "3"  # troca quando as fotos mudam (o navegador guarda a imagem antiga)
JUROS = {12: 23.94, 3: 10.99}  # % que a Cakto soma no cartão (GET /api/checkout/<slug>, 21/12/2026): a parcela da loja é a que o cliente paga
TIPO_CURTO = {"carreira": "Guia", "fonte": "Código-fonte"}
SECAO_FONTE = ("sistemas", "Sistemas e código-fonte")


def brl(v: float) -> str:
    i, d = divmod(round(v * 100), 100)
    return "R$ " + f"{i:,}".replace(",", ".") + (f",{d:02d}" if d else "")


def parcelas(v: float) -> int:
    return 12 if v >= 97 else 3


def parcela(v: float) -> str:
    n = parcelas(v)
    return f"{n}x de " + brl(math.ceil(round(v * (1 + JUROS[n] / 100) / n * 100, 6)) / 100)


def img(slug: str) -> str:
    return f"/loja/img/{slug}.webp?v={IMG_V}"


def capa(slug: str) -> str:
    """Capa de código-fonte: a tela real do sistema com o rótulo do que é (loja_imagens.py --capas)."""
    return f"/loja/img/capa-{slug}.webp?v={IMG_V}"


def e(t: str) -> str:
    return html.escape(str(t), quote=True)


# ------------------------------------------------------------------------------------------------ checkout
def checkouts_pro() -> dict:
    cks: dict = {}
    base = dict(metodos=["pix", "credit_card"], ciclo="pagamento único", tema="lucas", depois=DEPOIS)
    for slug, p in L.PRO.items():
        if slug not in PRO_CAKTO:
            continue
        tipo = TIPO.get(p["cat"], "Pacote de skills + guia")
        mp = parcelas(p["preco"])
        c = {**base, "nome": p["nome"], "oferta": PRO_CAKTO[slug]["oferta"], "valor": float(p["preco"]), "preco": brl(p["preco"]),
             "max_parcelas": mp, "tipo": tipo, "img": img(slug), "voltar": f"/loja/{slug}/", "itens": [slug],
             "nota": f"Acesso imediato no e-mail. Pix ou até {mp}x no cartão. Garantia de 7 dias.", "recebe": p["tem"][:5]}
        # bumps: 3 por produto, montados em build._combos (loja_bumps.py). O bump único antigo (p["bump"]) saiu em 21/12.
        cks[slug] = c
    for slug, k in L.KITS.items():
        if slug not in PRO_CAKTO:
            continue
        mp = parcelas(k["preco"])
        cks[slug] = {**base, "nome": k["nome"], "oferta": PRO_CAKTO[slug]["oferta"], "valor": float(k["preco"]), "preco": brl(k["preco"]),
                     "max_parcelas": mp, "tipo": f"Kit com {len(k['itens'])} produtos", "img": img(slug), "voltar": f"/loja/{slug}/",
                     "itens": [slug], "nota": f"Separados sairiam {brl(k['separados'])}. Acesso imediato no e-mail. Pix ou até {mp}x. Garantia de 7 dias.",
                     "recebe": [L.PRO[i]["nome"] for i in k["itens"]][:8]}
    return cks


def pos_cadeia() -> dict:
    out = {s: list(p["pos"]) for s, p in L.PRO.items()}
    out.update({s: list(k["pos"]) for s, k in L.KITS.items()})
    return out


def pos_txt() -> dict:
    t = {}
    for s, k in L.KITS.items():
        eco = brl(k["separados"] - k["preco"])
        t[s] = (f"Leve o {k['nome']} inteiro e economize {eco}", k["chamada"] + f" Separados: {brl(k['separados'])}.")
    t["colecao-completa"] = ("Quer a prateleira inteira? A Coleção Completa sai por menos da metade",
                             f"Os 19 produtos da linha Rangel Tech Pro por {brl(L.KITS['colecao-completa']['preco'])}. Separados: {brl(L.KITS['colecao-completa']['separados'])}.")
    t["documentos-corporativos"] = ("Então leve o pacote de Documentos Corporativos", L.PRO["documentos-corporativos"]["chamada"])
    t["carreira-ia"] = ("Então leve o guia Carreira em IA", L.PRO["carreira-ia"]["chamada"])
    t["engenharia-software-ia"] = ("Quer o método sênior completo, do spec ao deploy?", L.PRO["engenharia-software-ia"]["resumo"])
    t["ia-no-seu-negocio"] = ("Quer o método completo para colocar IA na sua empresa?", L.PRO["ia-no-seu-negocio"]["resumo"])
    return t


# ------------------------------------------------------------------------------------------------ páginas
ICO = {
    "x": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "seta": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    "zap": '<path d="M4 14a1 1 0 0 1-.78-1.63l9.9-10.2a.5.5 0 0 1 .86.46l-1.92 6.02A1 1 0 0 0 13 10h7a1 1 0 0 1 .78 1.63l-9.9 10.2a.5.5 0 0 1-.86-.46l1.92-6.02A1 1 0 0 0 11 14z"/>',
    "escudo": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "livro": '<path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/>',
    "caixa": '<path d="M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="m3.3 7 8.7 5 8.7-5"/><path d="M12 22V12"/>',
    "msg": '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
    "codigo": '<path d="m16 18 6-6-6-6"/><path d="m8 6-6 6 6 6"/>',
    "mail": '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
}


def ic(n: str, cls: str = "i") -> str:
    return f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICO[n]}</svg>'


def doc(titulo: str, desc: str, corpo: str, rota: str, og: str = "", ld: dict | list | None = None, extra: str = "", corpo_cls: str = "") -> str:
    og = og or "/loja/img/colecao-completa.webp"
    lds = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' if ld else ""
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(titulo)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="https://rangeltech.net{rota}">
<meta property="og:type" content="website"><meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="https://rangeltech.net{og}"><meta property="og:url" content="https://rangeltech.net{rota}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.ico"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700;800&family=Geist+Mono:wght@500;600&display=swap" rel="stylesheet"><meta name="theme-color" content="#0B0B0E">
<link rel="stylesheet" href="/loja/loja.css?v={CSS_V}">{lds}
<script src="/assets/rastro.js?v=1" defer></script>{extra}
</head><body class="{corpo_cls}">
<header class="topo"><div class="w topo-in"><a class="marca" href="/loja/"><span class="marca-av" aria-hidden="true"></span><span class="marca-p">Rangel Tech</span><span class="marca-s">Loja</span></a>
<nav><a href="/loja/#pro">Rangel Tech Pro</a><a href="/loja/#kits">Kits</a><a href="/loja/#sistemas">Código-fonte</a><a href="/loja/#comigo">Fazer comigo</a>
<a class="topo-ent" href="https://user.rangeltech.net/login" aria-label="Área do cliente" title="Área do cliente"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg></a><a class="topo-zap" href="{WA}?text={e('Olá! Tenho uma dúvida sobre os produtos da loja.')}" target="_blank" rel="noopener">{ic('msg', 'i i-s')}Dúvidas</a></nav></div></header>
<main>{corpo}</main>
<footer class="rodape"><div class="w">
<p><b>Rangel Tech</b> · Rangel Technologia e Informação Ltda · CNPJ 65.505.647/0001-10</p>
<p>Pagamento processado pela Cakto. Acesso imediato no e-mail. Garantia de 7 dias em todos os produtos digitais.</p>
<p><a href="/privacidade/">Privacidade</a> · <a href="{WA}" target="_blank" rel="noopener">WhatsApp (62) 99967-1998</a> · comercial@rangeltech.net</p>
</div></footer>
</body></html>
"""


def preco_html(preco: float, de: float, grande: bool = False) -> str:
    de_h = f'<s>{brl(de)}</s>' if de else ""
    return (f'<div class="preco{" preco-g" if grande else ""}">{de_h}<strong>{brl(preco)}</strong>'
            f'<span>no Pix, ou até {parcela(preco)} no cartão</span></div>')


def selos(p: dict) -> str:
    out = []
    if p.get("skills"):
        out.append(f'<span class="tag">{ic("caixa", "i i-s")}{p["skills"]} skills</span>')
    out.append(f'<span class="tag">{ic("livro", "i i-s")}Guia {p["paginas"]} p.</span>')
    if p["cat"] == "fonte":
        out.append(f'<span class="tag">{ic("codigo", "i i-s")}Código-fonte</span>')
    return "".join(out)


def chamada(slug: str) -> str:
    """Frase do card: o \"pare de pagar\" do produto (loja_pare), ou a manchete."""
    return PARE[slug][0] if slug in PARE else D[slug]["h"]


def card(slug: str, p: dict) -> str:
    return f"""<article class="card" data-cat="{p['cat']}">
<a class="card-img" href="/loja/{slug}/"><img src="{capa(slug) if p['cat'] == 'fonte' else img(slug)}" alt="{e(p['nome'])}" width="1200" height="800" loading="lazy">{'' if p['cat'] == 'fonte' else f'<span class="tipo">{TIPO_CURTO.get(p["cat"], "Pacote de skills")}</span>'}</a>
<div class="card-c"><div class="tags">{selos(p)}</div>
<h3><a href="/loja/{slug}/">{e(p['nome'])}</a></h3><p>{e(chamada(slug))}</p>
<div class="card-pe">{preco_html(p['preco'], p['de'])}
<div class="card-acoes"><a class="btn btn-sec" href="/loja/{slug}/">Ver por dentro</a><a class="btn btn-ac" href="/checkout/{slug}/">Comprar</a></div></div></div>
</article>"""


def card_kit(slug: str, k: dict) -> str:
    eco = round(100 * (1 - k["preco"] / k["separados"]))
    nomes = ", ".join(L.PRO[i]["nome"] for i in k["itens"]) if slug != "colecao-completa" else "Todos os 17 pacotes e os 2 guias de carreira"
    return f"""<article class="card card-kit">
<a class="card-img" href="/loja/{slug}/"><img src="{img(slug)}" alt="{e(k['nome'])}" width="1200" height="800" loading="lazy"><span class="eco">-{eco}%</span><span class="tipo">Kit · {len(k['itens'])} produtos</span></a>
<div class="card-c"><div class="tags"><span class="tag">{ic('caixa', 'i i-s')}{len(k['itens'])} produtos</span></div>
<h3><a href="/loja/{slug}/">{e(k['nome'])}</a></h3><p>{e(chamada(slug))}</p><p class="itens-kit">{e(nomes)}</p>
<div class="card-pe">{preco_html(k['preco'], k['separados'])}
<div class="card-acoes"><a class="btn btn-sec" href="/loja/{slug}/">Ver o kit</a><a class="btn btn-ac" href="/checkout/{slug}/">Comprar</a></div></div></div>
</article>"""


def card_simples(href: str, comprar: str, imagem: str, nome: str, texto: str, preco: str, tag: str, sub: str = "", botao: str = "Comprar") -> str:
    fora = ' target="_blank" rel="noopener"' if comprar.startswith("http") else ""
    return f"""<article class="card">
<a class="card-img" href="{href}"><img src="{imagem}" alt="{e(nome)}" width="1200" height="800" loading="lazy"></a>
<div class="card-c"><div class="tags"><span class="tag">{e(tag)}</span></div>
<h3><a href="{href}">{e(nome)}</a></h3><p>{e(texto)}</p>
<div class="card-pe"><div class="preco"><strong>{e(preco)}</strong><span>{e(sub)}</span></div>
<div class="card-acoes"><a class="btn btn-sec" href="{href}">Ver por dentro</a><a class="btn btn-ac" href="{comprar}"{fora}>{e(botao)}</a></div></div></div>
</article>"""


FAQ = [
    ("Como eu recebo?", "Na hora. Assim que o pagamento é aprovado, o link de acesso chega no seu e-mail e aparece na própria tela da compra. Pix aprova em segundos."),
    ("Funciona no Claude Code e no Codex?", "Sim. Cada pacote traz as skills prontas para o Claude Code (pasta ~/.claude/skills) e para o Codex (~/.codex/skills), e o LEIA-ME mostra onde colocar no Cursor e no Roo. Você pede em português e a skill certa entra sozinha."),
    ("O que é uma skill?", "É um manual que o seu agente de IA lê antes de trabalhar: o passo a passo, as regras e os programas prontos daquele assunto. Com a skill, o agente faz do jeito certo na primeira vez, em vez de inventar."),
    ("Preciso saber programar?", "Depende do pacote. IA no seu Negócio, Documentos Corporativos e os guias de carreira são para qualquer pessoa. Os pacotes técnicos explicam tudo em linguagem simples, mas rendem mais para quem já mexe com sistema."),
    ("E se eu não gostar?", "Você tem 7 dias de garantia. Pediu o reembolso dentro do prazo, o dinheiro volta, sem pergunta."),
    ("Tem nota fiscal?", "Sim, a compra é feita com a Rangel Tech (CNPJ 65.505.647/0001-10). Informe CPF ou CNPJ no pagamento."),
    ("Os casos do guia são reais?", "São. Cada guia foi escrito a partir de sistemas que estão no ar e de projetos reais, sem expor dado de cliente. Os números que aparecem foram medidos."),
]


FAQ_GUIA = [FAQ[0], FAQ[4], FAQ[5]]


def faq_html() -> str:
    return "".join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in FAQ)


def loja_index(checkouts: dict, codigo: dict) -> str:
    col = L.KITS["colecao-completa"]
    secoes = []
    for cat, tit, sub in L.CATS:
        if cat == "fonte":
            continue
        itens = [card(s, p) for s, p in L.PRO.items() if p["cat"] == cat and s in PRO_CAKTO]
        if itens:
            secoes.append(f'<section class="secao" id="{cat}"><div class="secao-t"><h2>{e(tit)}</h2><p>{e(sub)}</p></div><div class="grade">{"".join(itens)}</div></section>')
    kits = "".join(card_kit(s, k) for s, k in L.KITS.items() if s != "colecao-completa" and s in PRO_CAKTO)
    chips = "".join(f'<a class="chip" href="#{cat}">{e(tit)}</a>' for cat, tit, _ in L.CATS if cat != "fonte")
    outros = [card_simples(f"/loja/{s}/", f"/checkout/{s}/", img(s), checkouts[s]["nome"], chamada(s), checkouts[s]["preco"], tag, f"no Pix, ou até {parcela(checkouts[s]['valor'])} no cartão")
              for s, tag in (("claude-code", "Guia em PDF"), ("pack-agentes", "Agentes prontos"), ("kit-agentes", "Agentes prontos"), ("prompts", "Guia em PDF"))]
    sistemas = []
    for slug, p in codigo.items():
        if p.get("servico"):
            continue
        v = checkouts[slug]["valor"]
        sistemas.append(card_simples(f"/loja/{slug}/", f"/checkout/{slug}/", capa(slug), f"{p['nome']}: {p['categoria']}", chamada(slug), f"R$ {p['preco']}",
                                     "Código-fonte + instalação", f"uma vez só, ou até {parcela(v)} no cartão"))
    sistemas += [card(s, p) for s, p in L.PRO.items() if p["cat"] == "fonte" and s in PRO_CAKTO]
    sistemas.append(card_simples("/loja/gesthor-essencial/", "/checkout/gesthor-essencial-teste/", img("gesthor-essencial"), "Gesthor: o sistema da sua loja", chamada("gesthor-essencial"),
                                 "R$ 129,90", "Assinatura, sem código", "por mês, 3 dias grátis", "Testar"))
    comigo = "".join((
        card_simples("/loja/prospeccao-ia/", "/checkout/prospeccao-ia/", img("prospeccao-ia"), "Agente de prospecção com IA", chamada("prospeccao-ia"), "R$ 1.997", "Implantação na sua empresa", f"uma vez só, sem mensalidade, ou até {parcela(1997)} no cartão", "Quero"),
        card_simples("/loja/comunidade/", "/checkout/comunidade/", img("comunidade"), "Comunidade Rangel Tech Pro", chamada("comunidade"), "R$ 97", "Assinatura", "por mês, cancele quando quiser", "Entrar"),
        card_simples("/loja/mentoria-grupo/", "/checkout/mentoria-grupo/", img("mentoria-grupo"), "Mentoria em grupo comigo · 6 meses", chamada("mentoria-grupo"), "R$ 1.997", "Mentoria", f"no Pix, ou até {parcela(1997)} no cartão", "Quero"),
        card_simples("/loja/agentes/", "/checkout/agentes/", capa("agentes"), "Agente de IA sob medida", chamada("agentes"), "R$ 5.997", "Projeto", "a partir de", "Contratar"),
        card_simples("/loja/mentoria-whatsapp/", "/checkout/mentoria-whatsapp/", img("mentoria-whatsapp"), "Mentoria no WhatsApp comigo", chamada("mentoria-whatsapp"), "R$ 997", "Mentoria", f"no Pix, ou até {parcela(997)} no cartão", "Quero"),
        card_simples("/loja/software-house/", "/checkout/software-house/", img("software-house"), "Software house pronta", chamada("software-house"), "R$ 9.900", "Código + marca + mentoria", f"no Pix, ou até {parcela(9900)} no cartão", "Quero")))
    mosaico = "".join(f'<a href="/loja/{s}/" tabindex="-1"><img src="{img(s)}" alt="" width="600" height="400"></a>'
                      for s in ("emissao-fiscal-ia", "atendimento-omnicanal-ia", "llm-proprio", "visao-cameras"))
    ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Loja Rangel Tech",
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"https://rangeltech.net/loja/{s}/"} for i, s in enumerate(D)]}
    corpo = f"""
<section class="heroi"><div class="w heroi-in"><div>
<div class="assina"><span class="av" aria-hidden="true"></span><span><b>Lucas Rangel</b>12 anos em dados e IA · 61 mentorados em 25 estados</span></div>
<span class="selo">Rangel Tech Pro · prateleira completa</span>
<h1>Qual problema você quer <em>parar de ter?</em></h1>
<p class="lead">Nota que custa mensalidade, WhatsApp sem resposta, número que não bate, sistema que quebra. Escolha a sua dor: aqui está o que eu uso para resolver cada uma.</p>
<div class="chips">{chips}<a class="chip" href="#sistemas">Código-fonte para revender</a><a class="chip" href="#comigo">Fazer comigo</a><a class="chip" href="#kits">Kits</a><a class="chip" href="#outros">Primeiros passos</a></div>
<ul class="garantias"><li>{ic('zap', 'i i-s')}Acesso imediato</li><li>{ic('escudo', 'i i-s')}Garantia de 7 dias</li><li>{ic('check', 'i i-s')}Pix ou até 12x</li><li>{ic('check', 'i i-s')}Funciona no Claude Code e no Codex</li></ul>
</div><div class="mosaico" aria-hidden="true">{mosaico}</div></div></section>
<section class="w"><a class="colecao" href="/loja/colecao-completa/">
<img src="{img('colecao-completa')}" alt="Coleção Completa Rangel Tech Pro" width="1200" height="800">
<div class="colecao-c"><span class="selo selo-claro">A prateleira inteira</span><h2>Coleção Completa Rangel Tech Pro</h2>
<p>Os 19 produtos da linha: 17 pacotes de skills e os 2 guias de carreira. Separados sairiam {brl(col['separados'])}.</p>
{preco_html(col['preco'], col['separados'], True)}<span class="btn btn-ac btn-g">Ver a coleção {ic('seta', 'i i-s')}</span></div></a></section>
<div id="pro"></div>{''.join(secoes)}
<section class="secao" id="kits"><div class="secao-t"><h2>Kits por perfil</h2><p>Os pacotes que andam juntos, com até 46% de desconto.</p></div><div class="grade grade-4">{kits}</div></section>
<section class="secao" id="outros"><div class="secao-t"><h2>Primeiros passos com IA</h2><p>Para começar hoje, mesmo sem saber programar.</p></div><div class="grade grade-4">{''.join(outros)}</div></section>
<section class="secao" id="sistemas"><div class="secao-t"><h2>O sistema inteiro, com o código na sua mão</h2><p>Você compra uma vez. Eu e a minha equipe instalamos no seu servidor, com a sua marca. Depois você usa ou revende, pelo preço que quiser.</p></div>
<div class="passos3"><div><b>1. Você recebe o código-fonte</b>O sistema completo, sem trava e sem mensalidade para nós.</div><div><b>2. Nós instalamos</b>Com o seu nome e o seu domínio, em até 5 dias úteis.</div><div><b>3. Você usa ou vende</b>Planos e cobrança já vêm prontos nos sistemas de assinatura.</div></div>
<div class="grade">{''.join(sistemas)}</div></section>
<section class="secao" id="comigo"><div class="secao-t"><h2>Prefere fazer comigo?</h2><p>Eu entro no seu caso: implanto na empresa, monto o sistema ou te acompanho até ele rodar.</p></div><div class="grade grade-4">{comigo}</div></section>
<section class="secao w-estreito" id="faq"><div class="secao-t"><h2>Perguntas frequentes</h2></div><div class="faq">{faq_html()}</div></section>
"""
    return doc("Loja Rangel Tech: pacotes de skills, guias e código-fonte de IA",
               "Pacotes de skills para Claude Code e Codex, guias com casos reais, kits e código-fonte: nota fiscal, Pix, atendimento, dados, IA em produção e mais. Acesso imediato.",
               corpo, "/loja/", ld=ld)


def evidencia_cameras() -> str:
    """Prova do M1: o próprio sistema rodando em vídeo público (gerador: specs/112_produtos/tools/evidencia_cameras.py)."""
    fotos = "".join(f'<figure><img src="/loja/img/evid-cam-{n}.webp" alt="{e(a)}" width="960" height="540" loading="lazy"><figcaption><b>{e(t)}</b>{e(d)}</figcaption></figure>' for n, a, t, d in (
        ("area", "Pessoa de colete dentro da área marcada, com a caixa vermelha", "Área restrita", "Pisou na área marcada, o sistema tira a foto e avisa."),
        ("porta", "Três pessoas entrando pela porta, com a linha de contagem no chão", "Contagem na porta", "Conta quem entra e quem sai pela linha que você desenha."),
        ("loja", "Corredor de loja com quatro pessoas marcadas", "Lotação e permanência", "Avisa quando o corredor enche ou quando alguém fica parado.")))
    return f"""<section class="secao w-estreito" id="rodando"><div class="secao-t"><h2>O sistema rodando de verdade</h2>
<p>Este é o código que você recebe, sem adaptação, analisando vídeos públicos num notebook comum, sem placa de vídeo.</p></div>
<div class="evid"><video src="/loja/img/evid-cam.mp4" poster="/loja/img/evid-cam-poster.webp" width="960" height="540" muted loop autoplay playsinline controls preload="metadata" aria-label="Sistema marcando pessoas no depósito, na porta e na loja"></video>
<div class="evid-n"><strong>7 de 7</strong><p>pessoas contadas na porta, com três entrando juntas e uma correndo. Vídeo analisado quadro a quadro e conferido à mão.</p>
<p class="mini">Ao vivo, com 4 câmeras no mesmo notebook, deu de 4 a 7. O guia mostra como medir no local e quanto computador a porta pede.</p></div></div>
<figure class="evid-painel"><img src="/loja/img/evid-cam-painel.webp" alt="Painel do sistema com quatro câmeras ao vivo e a lista dos últimos eventos com foto" width="1800" height="900" loading="lazy"><figcaption>O painel que vem no pacote: câmeras ao vivo, contagem e cada evento com foto, no computador e no celular.</figcaption></figure>
<div class="evid-fotos">{fotos}</div></section>"""


def gerar(raiz: Path, checkouts: dict, codigo: dict, faq_codigo: list) -> list[str]:
    import loja_landing  # usa as peças deste arquivo; importar aqui evita o ciclo

    def grava(rota: str, conteudo: str) -> None:
        d = raiz / rota.strip("/")
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(conteudo, encoding="utf-8", newline="\n")

    rotas = ["/loja/"]
    grava("/loja/", loja_index(checkouts, codigo))
    for s, pagina in loja_landing.todas(checkouts, codigo, faq_codigo).items():
        grava(f"/loja/{s}/", pagina)
        rotas.append(f"/loja/{s}/")
    return rotas
