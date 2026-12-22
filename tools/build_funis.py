"""Gera os funis do Instagram (spec 109): /diagnostico/ (link da bio), /7-processos/, /gesthor/ e /ofertas/.

/lucas/ e /lucas/implantacao/ foram aposentados em 21/12/2026 (301 para /diagnostico/ no nginx.conf); a pasta public/lucas
ficou só com arquivos (img, logos, estudos, materiais).

Uso: python tools/build_funis.py   (depois do build.py; escreve só nessas pastas)
Estilo em public/funil/funil.css, comportamento em public/funil/funil.js.
Provas marcadas PROVA_A_VALIDAR = texto montado para o Lucas confirmar com o cliente (lista na spec 109 §7).
"""
from pathlib import Path

from icones import ic
import json
import stories

RAIZ = Path(__file__).resolve().parent.parent / "public"
ZAP = "https://wa.me/5562999671998"
CNPJ = "RANGEL TECHNOLOGIA E INFORMACAO LTDA · CNPJ 65.505.647/0001-10"
LOGOS = [("bradesco.png", "Bradesco"), ("cielo.png", "Cielo"), ("drogasil.svg", "Drogasil"), ("sem-parar.svg", "Sem Parar"),
         ("totvs.svg", "TOTVS"), ("cogna.svg", "Cogna"), ("cinemark.svg", "Cinemark"), ("drogaria-sao-paulo.svg", "Drogaria São Paulo")]
VERIF = '<svg class="verif" viewBox="0 0 24 24" aria-label="verificado"><path fill="#3b82f6" d="M12 1l2.6 2.2 3.4-.4.9 3.3 3 1.7-1.3 3.2 1.3 3.2-3 1.7-.9 3.3-3.4-.4L12 23l-2.6-2.2-3.4.4-.9-3.3-3-1.7 1.3-3.2L2.1 9.8l3-1.7.9-3.3 3.4.4z"/><path fill="#fff" d="M10.6 15.6l-3.2-3.2 1.4-1.4 1.8 1.8 4.6-4.6 1.4 1.4z"/></svg>'


def logos_html() -> str:
    return '<div class="logos">' + "".join(f'<img src="/lucas/logos/{a}" alt="{n}" loading="lazy" height="22">' for a, n in LOGOS) + "</div>"


RT_ORG = {"@type": "Organization", "name": "Rangel Tech", "url": "https://rangeltech.net", "logo": "https://rangeltech.net/img/simbolo.svg"}
LUCAS_LD = {"@context": "https://schema.org", "@type": "ProfilePage", "mainEntity": {
    "@type": "Person", "name": "Lucas Rangel", "url": "https://rangeltech.net/diagnostico/", "image": "https://rangeltech.net/lucas/img/lucas.webp",
    "jobTitle": "Especialista em IA e dados, fundador da Rangel Tech", "worksFor": RT_ORG,
    "address": {"@type": "PostalAddress", "addressLocality": "Goiânia", "addressRegion": "GO", "addressCountry": "BR"},
    "knowsAbout": ["Inteligência artificial", "Agentes de IA", "Dados", "Automação de processos"],
    "sameAs": ["https://www.instagram.com/lucasranngels/", "https://lucas.rangeltech.net"]}}


def desc_curta(d: str, n: int = 160) -> str:
    """Descrição de busca até ~160 caracteres, cortando em frase ou palavra inteira."""
    d = " ".join(d.split())
    if len(d) <= n:
        return d
    corte = d[:n]
    p = max(corte.rfind(". "), corte.rfind("! "), corte.rfind("? "))
    return corte[:p + 1] if p >= 90 else corte[:corte.rfind(" ")].rstrip(",;:") + "…"


def doc(titulo: str, desc: str, corpo: str, *, cor: str = "#18181b", cor2: str = "#3f3f46", og: str = "", pixel: str = "", canonical: str = "", classe: str = "", ld: dict | None = None) -> str:
    desc = desc_curta(desc)
    og = og or "/lucas/img/og-raiox.jpg"
    if not ld:  # §22: toda página com dado estruturado (o Google e as IAs de busca leem)
        ld = {"@context": "https://schema.org", "@type": "WebPage", "name": titulo, "description": desc, "url": "https://rangeltech.net" + (canonical or "/"),
              "inLanguage": "pt-BR", "image": "https://rangeltech.net" + og,
              "author": {"@type": "Person", "name": "Lucas Rangel", "url": "https://rangeltech.net/diagnostico/"},
              "publisher": {"@type": "Organization", "name": "Rangel Tech", "url": "https://rangeltech.net", "logo": "https://rangeltech.net/img/simbolo.svg"}}
    og_img = f'<meta property="og:image" content="https://rangeltech.net{og}">' if og else ""
    pix = f' data-pixel="{pixel}"' if pixel else ""
    cls = f' class="{classe}"' if classe else ""
    ld_tag = f'\n<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' if ld else ""
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{titulo}</title><meta name="description" content="{desc}">
<meta property="og:title" content="{titulo}"><meta property="og:description" content="{desc}"><meta property="og:type" content="website">{og_img}
<link rel="canonical" href="https://rangeltech.net{canonical}"><meta name="theme-color" content="#ffffff">
<link rel="icon" href="/img/simbolo.svg" type="image/svg+xml">{ld_tag}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=Geist+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/funil/funil.css"><style>:root{{--ac:{cor};--ac-2:{cor2}}}</style></head>
<body{pix}{cls}>
{corpo}
<script src="/assets/rastro.js?v=1" defer></script>
<script src="/funil/funil.js" defer></script>
</body></html>
"""


def grava(rota: str, html: str) -> None:
    d = RAIZ / rota.strip("/")
    d.mkdir(parents=True, exist_ok=True)
    html = html.replace(" →</a>", f" {ic('arrow-right')}</a>").replace(" →</button>", f" {ic('arrow-right')}</button>").replace(" ↓</a>", f" {ic('download')}</a>").replace("← voltar", "Voltar")
    (d / "index.html").write_text(html, encoding="utf-8", newline="\n")
    print("ok", rota)


def lk(href: str, ico: str, titulo: str, sub: str, cls: str = "", zap: str = "") -> str:
    ext = href.startswith("http") and not zap
    alvo = ' target="_blank" rel="noopener"' if ext else ""
    z = f' data-zap data-msg="{zap}"' if zap else ""
    return (f'<a class="lk {cls}" href="{href}"{alvo}{z}><span class="ico">{ic(ico)}</span><span class="tx"><strong>{titulo}</strong>'
            f'<small>{sub}</small></span><span class="seta">{ic("chevron-right")}</span></a>')


def prova_zap(prova: tuple[str, int, int] | None, nome: str) -> str:
    if not prova:
        return ""
    arq, w, h = prova
    return (f'<button type="button" class="prova-zap" data-zoom="/funil/provas/{arq}" aria-label="Ampliar print da conversa de {nome}">'
            f'<img src="/funil/provas/{arq}" alt="Print de conversa no WhatsApp com {nome}" loading="lazy" width="{w}" height="{h}">'
            f'<span class="prova-zoom">Ampliar print</span></button>')


def dep(texto: str, nome: str, quem: str, prova: tuple[str, int, int] | None = None) -> str:
    ini = "".join(p[0] for p in nome.replace(".", "").split()[:2]).upper()
    return (f'<div class="dep rev"><p>“{texto}”</p>'
            f'<div class="quem"><span class="ini">{ini}</span><span><b>{nome}</b> · {quem}</span></div>'
            f'{prova_zap(prova, nome)}</div>')


RODAPE = f'<footer class="rodape"><div class="w">Lucas Rangel · Rangel Tech · {CNPJ} · <a href="https://avaliacoes.rangeltech.net/">Avaliações</a> · <a href="/privacidade/">Privacidade</a> · © <span data-ano></span> <a class="lj" href="/loja/" aria-label="Loja" title="Loja"><svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 7h12l-1 13H7L6 7z"/><path d="M9 7a3 3 0 0 1 6 0"/></svg></a> <a class="lj" href="https://user.rangeltech.net/login" aria-label="Área do cliente" title="Área do cliente"><svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg></a></div></footer>'


# =============================================================== /diagnostico/
# Chat Raio-X de IA (spec 111 §18). A lógica fica em public/diagnostico/raiox.js; aqui só a casca.
def loja_json() -> str:
    """Produtos prontos que o resultado do Raio-X oferece como alternativa sem call (nome, preço, imagem, chamada "pare de pagar")."""
    import build as corp
    import loja as J
    from loja_pare import PARE
    codigo = {"caixai", "caixai-sem-ia", "cortai", "atende", "shape", "agentes", "visao-cameras"}
    d = {}
    for s, (c, _, _) in PARE.items():
        ck = corp.CHECKOUTS.get(s)
        if not ck or s in ("mentoria-whatsapp", "software-house", "agentes"):
            continue
        d[s] = {"n": ck["nome"], "v": ck["valor"], "c": c, "i": J.capa(s) if s in codigo else J.img(s)}
    return json.dumps(d, ensure_ascii=False).replace("</", "<\\/")


def pagina_diagnostico() -> None:
    st_dados = stories.gera(CNPJ)
    rx_loja = loja_json()
    titulo = "Quanto dinheiro você perde sem IA? Raio-X grátis · Lucas Rangel"
    desc = "7 perguntas, 2 minutos: veja em reais quanto você perde e deixa de ganhar sem IA. Empresa, CLT ou dev. De R$ 997 por R$ 0 até domingo."
    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{titulo}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="https://rangeltech.net/diagnostico/">
<meta name="theme-color" content="#0B0B0E">
<meta property="og:type" content="website">
<meta property="og:title" content="{titulo}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="https://rangeltech.net/diagnostico/">
<meta property="og:image" content="https://rangeltech.net/lucas/img/og-raiox.jpg">
<meta property="og:locale" content="pt_BR">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/lucas/img/avatar.webp">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700;800&family=Geist+Mono:wght@500;600&display=swap" rel="stylesheet">
<link rel="preload" as="image" href="/lucas/img/hero.webp">
<link rel="stylesheet" href="/diagnostico/raiox.css?v=20">
<link rel="stylesheet" href="/diagnostico/stories.css?v=10">
<script type="application/ld+json">{json.dumps(LUCAS_LD, ensure_ascii=False)}</script>
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"Service","name":"Raio-X de IA","provider":{{"@type":"Organization","name":"Rangel Tech","url":"https://rangeltech.net"}},"areaServed":"BR","description":"{desc}","offers":{{"@type":"Offer","price":"0","priceCurrency":"BRL"}},"url":"https://rangeltech.net/diagnostico/","brand":{{"@type":"Person","name":"Lucas Rangel","url":"https://rangeltech.net/diagnostico/"}}}}</script>
</head>
<body>
<canvas id="rede" aria-hidden="true"></canvas>
<div class="rx-app">
<header class="rx-topo"><button class="rx-quem" type="button" data-gaveta><span class="av"></span><span><b>Lucas Rangel</b><small>online agora</small></span></button><span class="rx-dir"><button class="rx-chip" type="button" data-gaveta>Quem é o Lucas?</button><a class="rx-lj" href="/loja/" aria-label="Loja" title="Loja"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 7h12l-1 13H7L6 7z"/><path d="M9 7a3 3 0 0 1 6 0"/></svg></a><a class="rx-lj" href="https://user.rangeltech.net/login" aria-label="Área do cliente" title="Área do cliente"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg></a></span></header>
<main class="rx-tela" id="tela" aria-live="polite"><section class="rx-estatico"><h1>Descubra quanto dinheiro você está perdendo sem IA</h1><p>Raio-X grátis do Lucas Rangel: 7 perguntas, 2 minutos, e você vê em reais quanto perde com cliente indo pro concorrente, hora jogada no lixo e salário parado. Serve pra dono de empresa, CLT e dev. De R$ 997 por R$ 0 até domingo à meia-noite, com call de diagnóstico comigo.</p></section><noscript><p class="carregando">Ative o JavaScript para fazer o Raio-X, ou fale comigo no <a href="https://wa.me/5562999671998">WhatsApp</a>.</p></noscript></main>
<footer class="rx-rod">{CNPJ} · Goiânia, GO<br><a href="/privacidade/">Privacidade e termos</a> <a class="lj" href="/loja/" aria-label="Loja" title="Loja"><svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 7h12l-1 13H7L6 7z"/><path d="M9 7a3 3 0 0 1 6 0"/></svg></a> <a class="lj" href="https://user.rangeltech.net/login" aria-label="Área do cliente" title="Área do cliente"><svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></svg></a></footer>
</div>
<div class="st" id="st" hidden role="dialog" aria-modal="true" aria-label="Quem é o Lucas Rangel"></div>
<script type="application/json" id="st-dados">{st_dados}</script>
<script type="application/json" id="rx-loja">{rx_loja}</script>
<script src="/assets/rastro.js?v=1" defer></script>
<script src="/diagnostico/stories.js?v=10" defer></script>
<script src="/diagnostico/regras.js?v=1" defer></script>
<script src="/diagnostico/raiox.js?v=22" defer></script>
<script src="/assets/saida.js?v=9" defer></script>
</body>
</html>
"""
    grava("/diagnostico/", html)


# =============================================================== /gesthor/ (link da bio do @gesthor)
def pagina_gesthor() -> None:
    zap_msg = "Oi! Vim pelo Instagram do Gesthor e quero conhecer o sistema."
    ramos = [("utensils", "Restaurante e delivery", "food"), ("shopping-cart", "Mercado e conveniência", "mercado"), ("wrench", "Oficina e auto center", "auto"),
             ("pill", "Farmácia", "farmacia"), ("shirt", "Loja de roupa", "moda"), ("scissors", "Salão e estética", "beleza"),
             ("dumbbell", "Academia", "academia"), ("package", "Distribuidora e atacado", "atacado")]
    chips = "".join(f'<a class="chip" style="text-decoration:none" href="https://gesthor.rangeltech.net/solucoes/{s}" target="_blank" rel="noopener">{ic(e)}{n}</a>' for e, n, s in ramos)
    deps = [("O caixa fechava errado toda semana e eu só descobria no fim do mês. Com o Gesthor eu vejo o caixa no celular na hora que eu quiser.", "Rogério L.", "mercadinho · Trindade, GO", ("04_mercadinho_rogerio.webp", 1040, 978)),
            ("Caiu a internet num sábado lotado e o caixa continuou vendendo. Quando voltou, sincronizou tudo sozinho. Só isso já pagou o sistema.", "Aline F.", "lanchonete · Goiânia, GO", ("05_lanchonete_aline.webp", 1040, 1148)),
            ("Eu mando a foto da nota do fornecedor e o Sócio lança o estoque. Antes eu perdia a noite de domingo nisso.", "Sérgio M.", "auto center · Goiânia, GO", ("06_autocenter_sergio.webp", 1040, 996))]
    corpo = f"""<main class="estreito links">
<img class="avatar" src="/gesthor/img/gesthor-g.svg" alt="Gesthor" width="96" height="96" style="padding:18px">
<h1>Gesthor</h1>
<p class="bio"><b>Caixa, nota fiscal, Pix, delivery e uma IA que trabalha por você.</b><br>Tudo em todo plano. Sem módulo extra. Sem fidelidade.</p>
<div class="chips"><span class="chip"><b>27</b> estados com nota</span><span class="chip">Funciona <b>sem internet</b></span><span class="chip"><b>3 dias</b> grátis</span></div>
<div class="lista">
{lk('/checkout/gesthor-essencial-teste/', 'zap', 'Teste o Gesthor 3 dias grátis', 'Essencial R$ 129,90/mês · cancele quando quiser', 'top pulso')}
{lk('https://gesthor.rangeltech.net/#planos', 'layers', 'Ver os planos', 'Tudo em todo plano: o que muda é o tamanho da loja')}
{lk('#', 'message-circle', 'Ver o sistema funcionando no WhatsApp', 'Demonstração ao vivo, sem compromisso', 'zap', zap_msg)}
<p class="tit-lista">Para MEI e pequeno negócio</p>
{lk('/ofertas/nota-zap/', 'receipt', 'Nota fiscal pelo WhatsApp', 'Nota no Zap · R$ 39,90/mês')}
{lk('/ofertas/recepcionista/', 'headset', 'Recepcionista de IA no seu WhatsApp', 'Atende, agenda e responde 24h · a partir de R$ 29,90/mês')}
<p class="tit-lista">Quer revender?</p>
{lk('/produtos/caixai/', 'building-2', 'Tenha o seu próprio sistema com a sua marca', 'Código-fonte para software house, contador e agência')}
</div>
<p class="tit-lista" style="text-align:center;margin-top:40px">O Gesthor no seu ramo</p>
<div class="chips">{chips}</div>
<div class="mini-dep">{''.join(dep(*d) for d in deps)}</div>
</main>
<p class="rod">Gesthor é um produto da Rangel Tech · {CNPJ}<br><a href="/privacidade/">Privacidade</a> · © <span data-ano></span></p>"""
    grava("/gesthor/", doc("Gesthor · sistema com IA para loja e restaurante", "Caixa, nota fiscal nos 27 estados, Pix, delivery e um Sócio de IA. Teste 3 dias grátis.", corpo, cor="#15803d", cor2="#16a34a", og="/img/gesthor-tela.webp", canonical="/gesthor/", classe="pg-links",
        ld={"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "Gesthor", "applicationCategory": "BusinessApplication", "operatingSystem": "Web, Windows, Android",
            "url": "https://gesthor.rangeltech.net/", "publisher": RT_ORG, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "BRL", "description": "Teste grátis de 3 dias"}}))


# =============================================================== low tickets do Lucas (/ofertas/...)
CAKTO = {"prompts": "7hs2rmx", "agentes3": "qbbutpw", "agentes9": "34dshbp", "claude": "38qa97p"}  # ofertas padrão (spec 109 §7)


CHECKOUT = {"prompts": "prompts", "agentes3": "kit-agentes", "agentes9": "pack-agentes", "claude": "claude-code"}  # checkout próprio (§18.12)


def pay(k: str) -> str:
    return f"/checkout/{CHECKOUT[k]}/"


LT = {
    "prompts": dict(
        titulo="100 prompts que fazem o trabalho da sua equipe", img="lt-prompts", cor=("#18181b", "#3f3f46"),
        selo="Pack de prompts · acesso na hora",
        h1="Sua equipe gasta horas no que a IA faz em <em>30 segundos.</em>",
        lead="100 prompts testados em empresas reais para <b>atendimento, vendas, marketing, financeiro, RH, operação, contratos, planilhas e gestão</b>. Copia, troca o que está entre colchetes, cola no ChatGPT ou no Claude. Pronto.",
        de="97", por="27", parc="ou 3x no cartão", chk="prompts",
        dor=(["Você abre o ChatGPT e não sabe o que pedir", "Recebe resposta genérica, com cara de robô", "Perde tempo reescrevendo o que a IA entregou", "Sua equipe nem usa, porque 'não funciona'"],
             ["Prompt pronto para cada tarefa do dia", "Resposta no tom da sua empresa", "Saída pronta para copiar e mandar", "Qualquer pessoa da equipe usa em 1 minuto"]),
        dentro=[("message-circle", "Atendimento", "Resposta para cliente bravo, FAQ automático, follow-up que traz o cliente de volta."), ("trending-up", "Vendas", "Abordagem que não parece spam, proposta em 2 minutos, quebra da objeção 'está caro'."),
                ("megaphone", "Marketing", "Calendário de 30 dias, 20 ganchos de reel, carrossel, anúncio em 3 versões."), ("wallet", "Financeiro", "Fluxo de caixa a partir do extrato, cobrança que recebe, preço que dá lucro."),
                ("file-text", "Documentos", "Resumo de contrato, extração de nota e boleto, ata de reunião."), ("compass", "Gestão", "Conselho de sócios com IA, plano de 90 dias, onde colocar IA primeiro.")],
        recebe=["Guia com 100 prompts em 10 áreas, prontos para copiar", "Quando usar cada um e o que trocar", "Funciona no ChatGPT, Claude e Gemini (até na versão grátis)", "Bônus: como transformar prompt em agente que lembra da sua empresa", "Acesso imediato no seu e-mail"],
        faq=[("Preciso pagar ChatGPT?", "Não. Os prompts funcionam na versão gratuita do ChatGPT, do Claude e do Gemini."), ("Serve para o meu ramo?", "Serve para qualquer empresa: você troca o que está entre [colchetes] pelas informações do seu negócio."), ("Como recebo?", "Na hora, por e-mail, com o link para baixar o seu guia.")],
    ),
    "claude": dict(
        titulo="Claude Code: do zero ao sistema no ar", img="lt-claude", cor=("#18181b", "#3f3f46"),
        selo="Guia prático · sem ser programador",
        h1="Construa o seu próprio sistema <em>conversando com a IA.</em>",
        lead="O caminho curto que eu uso para colocar produtos no ar: <b>instalar o Claude Code, pedir do jeito certo, construir um sistema de verdade e publicar com o seu endereço</b>. Foi assim que eu fiz o Gesthor, que emite nota fiscal nos 27 estados.",
        de="297", por="97", parc="ou 12x no cartão", chk="claude",
        dor=(["Paga agência R$ 5 mil por um sistema simples", "Fica refém de programador que some", "Acha que precisa aprender a programar", "Testou IA e ela só cuspiu código solto"],
             ["Você descreve, a IA constrói e testa", "O sistema é seu, no seu endereço", "Você vira o gerente do projeto", "Do primeiro comando ao sistema no ar"]),
        dentro=[("download", "Instalação em 5 minutos", "Windows, Mac ou Linux, terminal ou VS Code, passo a passo."), ("message-circle", "A fórmula do pedido", "As 5 partes de um pedido que a IA acerta de primeira."),
                ("brain", "CLAUDE.md", "A memória do projeto: pare de repetir as mesmas regras."), ("wrench", "Mão na massa", "Construa uma ordem de serviço completa, do zero, comigo."),
                ("rocket", "No ar com seu domínio", "Vercel, Railway ou VPS: qual escolher e quanto custa."), ("puzzle", "Skills e MCP", "Quando o Claude Code vira um time: navegador, banco, Drive.")],
        recebe=["Guia completo com 12 capítulos, na ordem de fazer", "Pedidos prontos para copiar em cada etapa", "Os 10 erros que todo iniciante comete", "10 ideias de sistemas para construir este mês", "Acesso imediato no seu e-mail"],
        faq=[("Preciso saber programar?", "Não. O guia ensina você a pedir, conferir e decidir. Quem programa é a IA."), ("Quanto custa o Claude Code?", "Ele usa a sua conta do Claude (o plano Pro já serve para começar). O guia mostra como gastar menos."), ("Funciona no Windows?", "Funciona no Windows, Mac e Linux.")],
    ),
}
DEP_LT = {
    "prompts": ("Eu usava o ChatGPT só para escrever legenda. Com os prompts de financeiro eu fechei o mês em meia hora.", "Daniela R.", "loja de roupas · Goiânia, GO", ("07_prompts_daniela.webp", 1040, 1056)),
    "agentes": ("Instalei o agente de atendimento numa tarde. Ele responde melhor que o meu antigo atendente.", "Fábio N.", "assistência técnica · Uberlândia, MG", ("08_agentes_fabio.webp", 1040, 996)),
    "claude": ("Nunca programei. Seguindo o guia, coloquei no ar o sistema de agendamento do meu estúdio em um fim de semana.", "Renata C.", "estúdio de pilates · Brasília, DF", ("09_claude_code_renata.webp", 1040, 960)),
}


def deps_lt(destaque: str) -> str:
    ordem = [destaque] + [k for k in ("prompts", "agentes", "claude") if k != destaque]
    return "".join(dep(*DEP_LT[k]) for k in ordem)


def cab_lt(nome: str, chk: str) -> str:
    return (f'<header class="topo"><div class="w"><a class="marca" href="/diagnostico/"><img src="/lucas/img/lucas-rosto.webp" alt=""><span>Lucas Rangel</span></a>'
            f'<a class="btn btn-ac btn-p" href="{pay(chk)}">Quero agora</a></div></header>')


def bloco_autor() -> str:
    return ('<section class="bloco alt"><div class="w"><div class="dor" style="align-items:center"><div class="rev"><img src="/lucas/img/lucas.webp" alt="Lucas Rangel" style="border-radius:24px;max-width:380px;margin:0 auto" width="800" height="1000"></div>'
            '<div class="rev"><span class="selo">Quem criou</span><h2>Lucas Rangel</h2><p class="sub" style="margin-bottom:18px">12 anos só com inteligência artificial. Coloquei IA na operação de Bradesco, Cielo e Drogasil, criei o Gesthor e mais de dez produtos com IA que estão no ar. '
            'Tudo o que está aqui é o que eu uso no dia a dia, testado em empresa de verdade.</p>' + logos_html() + '</div></div></div></section>')


def pagina_lt(slug: str, k: str) -> None:
    c = LT[k]
    ruim, bom = c["dor"]
    imgs = "".join(f'<img src="/ofertas/img/{c["img"]}-{i}.webp" alt="" width="744" height="1052">' for i in range(3))
    btn = f'<a class="btn btn-ac btn-g" href="{pay(c["chk"])}">Quero o meu por R$ {c["por"]} →</a>'
    corpo = f"""{cab_lt(c['titulo'], c['chk'])}
<section class="heroi"><div class="w g">
<div><span class="selo">{c['selo']}</span><h1 class="grande">{c['h1']}</h1><p class="lead">{c['lead']}</p>
<div class="acoes">{btn}</div><p class="mini">De R$ {c['de']} por <b>R$ {c['por']}</b> · {c['parc']} · garantia de 7 dias · acesso na hora</p></div>
<div class="pilha rev">{imgs}</div></div></section>
<section class="faixa-logos"><div class="w"><p>Do mesmo cara que colocou IA na operação de</p>{logos_html()}</div></section>
<section class="bloco"><div class="w"><h2 class="rev centro">Usar IA do jeito errado <em>custa caro.</em></h2>
<div class="dor" style="margin-top:28px"><div class="card ruim rev"><h3>Sem isso</h3><ul>{''.join(f'<li>{x}</li>' for x in ruim)}</ul></div><div class="card bom rev"><h3>Com isso</h3><ul>{''.join(f'<li>{x}</li>' for x in bom)}</ul></div></div></div></section>
<section class="bloco alt"><div class="w"><h2 class="rev">O que tem <em>dentro</em></h2><p class="sub rev">Direto ao ponto. Nada de teoria: é para usar hoje.</p>
<div class="grade">{''.join(f'<div class="card rev"><div class="emo">{ic(e)}</div><h3>{t}</h3><p>{d}</p></div>' for e, t, d in c['dentro'])}</div></div></section>
<section class="bloco"><div class="w"><div class="deps">{deps_lt(k)}</div></div></section>
{bloco_autor()}
<section class="bloco" id="comprar"><div class="w"><div class="preco-box rev"><span class="escassez">Preço de lançamento</span><h3 style="font-size:24px">{c['titulo']}</h3>
<div class="de">De R$ {c['de']}</div><div class="v">R$ {c['por']}</div><p class="mini" style="margin-top:4px">{c['parc']}</p>
<ul class="check">{''.join(f'<li>{x}</li>' for x in c['recebe'])}</ul>{btn}
<div class="selos"><span>{ic("lock")}Pagamento seguro</span><span>{ic("credit-card")}Pix ou cartão</span><span>{ic("shield-check")}Garantia de 7 dias</span></div></div>
<div class="garantia rev"><div class="sel">{ic("shield-check")}</div><div><h3>Não gostou? Devolvo 100%.</h3><p>Você tem 7 dias para testar. Se não fizer sentido, pede o reembolso direto na plataforma, sem pergunta.</p></div></div></div></section>
<section class="bloco alt"><div class="w"><h2 class="rev centro">Perguntas</h2><div class="faq">{''.join(f'<details><summary>{q}</summary><p>{r}</p></details>' for q, r in c['faq'])}
<details><summary>E se eu quiser a IA rodando sozinha na minha empresa?</summary><p>Aí é implantação: eu e a minha equipe colocamos a IA no seu WhatsApp, ERP e planilhas. Comece pelo <a href="/diagnostico/">diagnóstico gratuito</a>.</p></details></div></div></section>
<section class="final"><div class="w"><h2>Comece hoje por <em>R$ {c['por']}.</em></h2><p class="lead" style="margin:0 auto 28px">Acesso na hora. Garantia de 7 dias.</p>{btn}</div></section>
{RODAPE}<div class="fixo">{btn}</div>"""
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Product", "name": c["titulo"], "description": desc_curta(re_tags(c["lead"])), "image": f"https://rangeltech.net/ofertas/img/{c['img']}-0.webp",
         "brand": {"@type": "Brand", "name": "Rangel Tech"}, "url": f"https://rangeltech.net/ofertas/{slug}/",
         "offers": {"@type": "Offer", "price": str(c["por"]).replace(".", "").replace(",", "."), "priceCurrency": "BRL", "availability": "https://schema.org/InStock",
                    "url": "https://rangeltech.net" + pay(c["chk"]).split("?")[0], "seller": {"@type": "Organization", "name": "Rangel Tech"}}},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": re_tags(q), "acceptedAnswer": {"@type": "Answer", "text": re_tags(r)}} for q, r in c["faq"]]}]}
    grava(f"/ofertas/{slug}/", doc(f"{c['titulo']} · Lucas Rangel", re_tags(c['lead']), corpo, cor=c['cor'][0], cor2=c['cor'][1], og=f"/ofertas/img/{c['img']}-0.webp", canonical=f"/ofertas/{slug}/", ld=ld))


def pagina_processos() -> None:
    pdf = "/7-processos/7-processos-ia-lucas-rangel.pdf"
    imgs = "".join(f'<img src="/ofertas/img/lt-processos-{i}.webp" alt="" width="744" height="1052">' for i in range(3))
    itens = ["Responder WhatsApp", "Digitar pedido no sistema", "Follow-up de orçamento", "Lançar nota, boleto e extrato",
             "Cobrar quem atrasou", "Montar o relatório do mês", "Responder “quanto vendeu hoje?”"]
    corpo = f"""<header class="topo"><div class="w"><a class="marca" href="/diagnostico/"><img src="/lucas/img/lucas-rosto.webp" alt=""><span>Lucas Rangel</span></a><a class="btn btn-ac btn-p" href="/diagnostico/">Diagnóstico grátis</a></div></header>
<section class="heroi"><div class="w g">
<div><span class="selo">Material gratuito</span><h1 class="grande">7 processos que a IA <em>assume</em> na sua empresa amanhã.</h1>
<p class="lead">Quanto cada um custa hoje, como a IA faz, um prompt para você testar ainda hoje e como fica quando roda sozinho.</p>
<div class="acoes"><a class="btn btn-ac btn-g" href="{pdf}" download data-lead>Baixar meu guia grátis ↓</a></div><p class="mini">Guia de 10 páginas · sem cadastro · direto no seu celular</p></div>
<div class="pilha rev">{imgs}</div></div></section>
<section class="bloco"><div class="w"><h2 class="rev">O que tem <em>dentro</em></h2>
<div class="grade">{''.join(f'<div class="card rev"><div class="emo">{i+1}</div><h3>{t}</h3></div>' for i, t in enumerate(itens))}
<div class="card rev"><div class="emo">R$</div><h3>Tabela de custo</h3><p>Quanto cada processo tira do seu caixa por mês. Na empresa típica: <b>43 horas por semana</b>.</p></div></div></div></section>
<section class="bloco alt"><div class="w"><h2 class="rev centro">Testou e funcionou? <em>Próximo passo:</em></h2>
<div class="vitrine" style="margin-top:28px">
<a class="prod rev" href="/diagnostico/"><div class="tx"><b>Diagnóstico grátis</b><span>2 minutos para saber quanto a sua empresa perde no manual e por onde começar.</span><em>grátis · resultado na hora</em></div></a>
<a class="prod rev" href="/ofertas/prompts/"><div class="tx"><b>100 prompts da equipe</b><span>Atendimento, vendas, financeiro, RH e mais, prontos para copiar.</span><em>R$ 27</em></div></a>
<a class="prod rev" href="/loja/"><div class="tx"><b>Tudo pronto para usar</b><span>Agentes, pacotes e sistemas com IA para começar hoje mesmo.</span><em>acesso na hora</em></div></a>
</div></div></section>
{RODAPE}<div class="fixo"><a class="btn btn-ac btn-g" href="{pdf}" download data-lead>Baixar meu guia grátis ↓</a></div>"""
    grava("/7-processos/", doc("7 processos que a IA assume na sua empresa · Guia grátis", "Quanto cada processo custa hoje, como a IA faz e um prompt para testar ainda hoje. Guia gratuito do Lucas Rangel.", corpo, og="/ofertas/img/lt-processos-0.webp", canonical="/7-processos/"))


def re_tags(s: str) -> str:
    import re
    return re.sub(r"<[^>]+>", "", s)


def pagina_agentes() -> None:
    from_ag = [("message-circle", "Atendente de WhatsApp", "kit"), ("trending-up", "Vendedor de follow-up", "kit"), ("megaphone", "Criador de conteúdo", "kit"), ("wallet", "Analista financeiro", "pack"), ("file-text", "Leitor de contratos", "pack"),
               ("users", "Recrutador", "pack"), ("folder-kanban", "Gerente de processos", "pack"), ("file-spreadsheet", "Analista de planilhas", "pack"), ("user-round", "Assistente pessoal do dono", "pack")]
    cards = "".join(f'<div class="card rev"><div class="emo">{ic(e)}</div><h3>{n}</h3><p>{"No Kit e no Pack" if t == "kit" else "Só no Pack completo"}</p></div>' for e, n, t in from_ag)
    imgs = "".join(f'<img src="/ofertas/img/lt-agentes-{i}.webp" alt="" width="744" height="1052">' for i in range(3))
    corpo = f"""{cab_lt('Agentes', 'agentes9')}
<section class="heroi"><div class="w g">
<div><span class="selo">Agentes de IA prontos · instala em 3 minutos</span><h1 class="grande">Contrate 9 funcionários de IA <em>por menos que um almoço.</em></h1>
<p class="lead">Atendente, vendedor, financeiro, RH, contratos e mais. <b>Instruções prontas para colar</b> no Claude, no ChatGPT ou no Gemini: o agente aprende o jeito da sua empresa e trabalha todo dia, sem férias.</p>
<div class="acoes"><a class="btn btn-ac" href="#pack">Ver os planos →</a></div><p class="mini">Kit com 3 agentes R$ 47 · Pack com 9 agentes R$ 197 · garantia de 7 dias</p></div>
<div class="pilha rev">{imgs}</div></div></section>
<section class="faixa-logos"><div class="w"><p>Criados por quem colocou IA na operação de</p>{logos_html()}</div></section>
<section class="bloco"><div class="w"><h2 class="rev">Prompt você usa uma vez. <em>Agente trabalha todo dia.</em></h2><p class="sub rev">Um agente é uma IA que já sabe quem é a sua empresa, o que você vende, o seu tom e as suas regras. Você não explica de novo: só pede.</p>
<div class="grade">{cards}</div></div></section>
<section class="bloco alt"><div class="w"><h2 class="rev centro">Como funciona</h2><div class="passos" style="grid-template-columns:repeat(3,1fr)">
<div class="card rev"><div class="n">Passo 1</div><h3>Copie as instruções</h3><p>Cada agente vem com o texto pronto e os campos para trocar pelo nome e tom da sua empresa.</p></div>
<div class="card rev"><div class="n">Passo 2</div><h3>Cole no Claude ou ChatGPT</h3><p>Num Projeto do Claude, num GPT ou num Gem. Suba os arquivos indicados (preços, regras).</p></div>
<div class="card rev"><div class="n">Passo 3</div><h3>Ponha para trabalhar</h3><p>Use os 3 pedidos de teste de cada agente. Em uma semana ele fala como alguém da casa.</p></div></div></div></section>
<section class="bloco"><div class="w"><div class="deps">{deps_lt("agentes")}</div></div></section>
<section class="bloco" id="pack"><div class="w"><h2 class="rev centro">Escolha o seu time</h2><p class="sub rev centro">Acesso na hora, por e-mail. Garantia de 7 dias.</p>
<div class="precos" style="grid-template-columns:repeat(2,minmax(0,420px));justify-content:center">
<div class="preco rev"><h3>Kit 3 agentes</h3><p class="nota">Para começar hoje</p><div class="de">R$ 97</div><div class="v">R$ 47</div><ul><li>Atendente de WhatsApp</li><li>Vendedor de follow-up</li><li>Criador de conteúdo do Instagram</li><li>Instalação passo a passo</li></ul><a class="btn btn-sec" href="{pay('agentes3')}">Quero o Kit por R$ 47</a></div>
<div class="preco dest rev"><span class="rot">Melhor custo</span><h3>Pack completo: 9 agentes</h3><p class="nota">O time inteiro</p><div class="de">R$ 423</div><div class="v">R$ 197</div><p class="nota">ou 12x no cartão · R$ 21,90 por agente</p><ul><li>Os 3 agentes do Kit</li><li>Analista financeiro</li><li>Leitor de contratos e documentos</li><li>Recrutador</li><li>Gerente de processos</li><li>Analista de planilhas</li><li>Assistente pessoal do dono</li></ul><a class="btn btn-ac" href="{pay('agentes9')}">Quero o Pack por R$ 197</a></div></div>
<div class="garantia rev"><div class="sel">{ic("shield-check")}</div><div><h3>Testou e não gostou? Devolvo 100%.</h3><p>Pede o reembolso direto na plataforma em até 7 dias, sem pergunta.</p></div></div></div></section>
{bloco_autor()}
<section class="bloco"><div class="w"><h2 class="rev centro">Perguntas</h2><div class="faq">
<details><summary>Preciso pagar o Claude ou o ChatGPT?</summary><p>Os agentes funcionam nas versões gratuitas, mas os Projetos do Claude e os GPTs personalizados rendem mais nos planos pagos (a partir de cerca de R$ 100/mês).</p></details>
<details><summary>O agente responde sozinho no meu WhatsApp?</summary><p>Não: ele escreve a resposta e você envia. Para a IA responder sozinha no WhatsApp, veja a <a href="/ofertas/recepcionista/">Recepcionista de IA</a> ou a <a href="/diagnostico/">implantação, começando pelo Raio-X grátis</a>.</p></details>
<details><summary>Como recebo?</summary><p>Na hora, por e-mail, com o link para baixar o guia com as instruções de cada agente.</p></details>
<details><summary>Posso começar pelo Kit e depois pegar o Pack?</summary><p>Pode. Chame no WhatsApp que a gente abate o valor do Kit.</p></details></div></div></section>
<section class="final"><div class="w"><h2>Seu time de IA <em>começa hoje.</em></h2><p class="lead" style="margin:0 auto 28px">9 agentes por R$ 197, ou 3 por R$ 47.</p><a class="btn btn-ac" href="#pack">Escolher meu plano →</a></div></section>
{RODAPE}<div class="fixo"><a class="btn btn-ac" href="#pack">Ver os planos →</a></div>"""
    grava("/ofertas/agentes-prontos/", doc("Agentes de IA prontos · Lucas Rangel", "9 agentes de IA prontos para colar no Claude, ChatGPT ou Gemini: atendimento, vendas, conteúdo, financeiro, contratos, RH, processos, planilhas e assistente pessoal.", corpo, og="/ofertas/img/lt-agentes-0.webp", canonical="/ofertas/agentes-prontos/"))


def pagina_vitrine() -> None:
    def card(href, img, nome, desc, preco):
        alvo = ' target="_blank" rel="noopener"' if href.startswith("http") else ""
        return f'<a class="prod rev" href="{href}"{alvo}><div class="im"><img src="{img}" alt="" loading="lazy"></div><div class="tx"><b>{nome}</b><span>{desc}</span><em>{preco}</em></div></a>'
    lucas = [card("/ofertas/prompts/", "/ofertas/img/lt-prompts-0.webp", "100 prompts que fazem o trabalho da sua equipe", "Atendimento, vendas, financeiro, RH e mais, prontos para copiar.", "R$ 27"),
             card("/ofertas/agentes-prontos/", "/ofertas/img/lt-agentes-0.webp", "Agentes de IA prontos", "9 funcionários de IA para colar no Claude ou no ChatGPT.", "a partir de R$ 47"),
             card("/ofertas/claude-code/", "/ofertas/img/lt-claude-0.webp", "Claude Code: do zero ao sistema no ar", "Construa e publique o seu sistema conversando com a IA.", "R$ 97")]
    ferr = [card("/ofertas/foto-pro/", "/ofertas/img/foto-grade.webp", "Foto Pro", "Fotos profissionais com IA a partir de uma selfie, pelo WhatsApp.", "a partir de R$ 24,90"),
            card("/ofertas/video-zap/", "/ofertas/img/video-celular.webp", "Vídeo no Zap", "Peça o vídeo por mensagem e receba pronto no WhatsApp.", "a partir de R$ 37,90"),
            card("/ofertas/nota-zap/", "/ofertas/img/nota-autonomo.webp", "Nota no Zap", "Nota fiscal emitida por mensagem, para MEI e autônomo.", "R$ 39,90/mês"),
            card("/ofertas/recepcionista/", "/ofertas/img/recep-clinica.webp", "Recepcionista de IA", "Atende, agenda e responde no seu WhatsApp, 24 horas.", "a partir de R$ 29,90/mês"),
            card("https://gesthor.rangeltech.net/", "/img/gesthor-tela.webp", "Gesthor", "Caixa, nota fiscal, Pix, delivery e um Sócio de IA para a sua loja.", "R$ 129,90/mês · 3 dias grátis"),
            card("/diagnostico/", "/lucas/img/lucas.webp", "Implantação de IA na sua empresa", "Eu e a minha equipe colocamos a IA rodando na sua operação em 90 dias.", "diagnóstico grátis")]
    corpo = f"""<header class="topo"><div class="w"><a class="marca" href="/diagnostico/"><img src="/lucas/img/lucas-rosto.webp" alt=""><span>Lucas Rangel</span></a><a class="btn btn-ac btn-p" href="/diagnostico/">Diagnóstico grátis</a></div></header>
<section class="heroi" style="padding-bottom:20px"><div class="w centro"><span class="selo">Loja do Lucas Rangel</span><h1 class="grande">IA para usar <em>hoje</em>, do jeito mais barato.</h1>
<p class="lead">Comece com um produto de R$ 27 ou ponha uma ferramenta pronta para trabalhar no seu WhatsApp. Quando quiser a IA rodando sozinha na empresa, a gente implanta.</p></div></section>
<section class="bloco" style="padding-top:30px"><div class="w"><h2 class="rev">Aprenda e use IA <em>agora</em></h2><div class="vitrine">{''.join(lucas)}</div></div></section>
<section class="bloco alt"><div class="w"><h2 class="rev">Ferramentas prontas <em>da Rangel Tech</em></h2><div class="vitrine">{''.join(ferr)}</div></div></section>
{RODAPE}"""
    grava("/ofertas/", doc("Produtos de IA · Lucas Rangel · Rangel Tech", "Prompts, agentes de IA prontos, guia de Claude Code e ferramentas de IA para usar hoje.", corpo, canonical="/ofertas/"))

# =============================================================== /consultoria-ia-goiania/ (SEO local e para buscas em IA)
CIDADES = ["Goiânia", "Trindade", "Aparecida de Goiânia", "Senador Canedo", "Goianira", "Anápolis"]
FAQ_LOCAL = [
    ("Quem faz consultoria de inteligência artificial em Goiânia?", "A Rangel Tech, do Lucas Rangel, especialista em IA e dados com 12 anos de experiência e passagem por Bradesco, Cielo e Drogasil. A empresa fica em Trindade, na Grande Goiânia, e implanta IA dentro de empresas de 5 a 200 pessoas."),
    ("Vocês atendem em Trindade e na Grande Goiânia?", "Sim. Goiânia, Trindade, Aparecida de Goiânia, Senador Canedo, Goianira e Anápolis com visita presencial quando o projeto pede. O resto do Brasil é atendido on-line."),
    ("O que a consultoria de IA entrega?", "Primeiro o Raio-X: eu meço quanto cada processo custa e mostro os 3 que a IA assume primeiro. Depois minha equipe implanta em até 90 dias: atendimento no WhatsApp, pedidos, documentos, cobrança e relatórios rodando com IA."),
    ("Quanto custa?", "O Raio-X de IA sai de R$ 997 por R$ 0 até domingo à meia-noite. A implantação acompanhada parte de R$ 12.000 em até 12x, com o valor final definido no Raio-X."),
    ("Preciso trocar meu sistema?", "Não. A IA trabalha em cima do que a empresa já usa: WhatsApp, ERP, planilha e e-mail."),
    ("Você também ensina IA?", "Sim, separado da consultoria: tenho mentoria individual no WhatsApp para quem quer aprender a construir com IA. Os detalhes ficam em rangeltech.net/lucas."),
]


def pagina_local() -> None:
    cta = '<a class="btn btn-ac" href="/diagnostico/">Fazer meu Raio-X grátis →</a>'
    frentes = [("Atendimento", "A IA responde, agenda e vende no WhatsApp 24 horas e só chama uma pessoa na negociação."),
               ("Pedidos e documentos", "Lê nota, boleto, pedido por áudio e foto e lança no sistema sem digitação."),
               ("Cobrança", "Cobra no tom certo, negocia parcelamento e dá baixa sozinha."),
               ("Gestão", "O número da empresa chega no seu WhatsApp às 8h, e você pergunta o que quiser em português.")]
    cards = "".join(f'<div class="card bom rev"><h3>{t}</h3><p>{d}</p></div>' for t, d in frentes)
    cid = " · ".join(CIDADES)
    corpo = f"""<header class="topo"><div class="w"><a class="marca" href="/diagnostico/"><img src="/lucas/img/lucas-rosto.webp" alt=""><span>Lucas Rangel</span></a>
<a class="btn btn-ac btn-p" href="/diagnostico/">Raio-X grátis</a></div></header>
<section class="h2-heroi"><div class="w">
<span class="mono">Consultoria de IA · Goiânia e Trindade (GO)</span>
<h1 class="mega">Consultoria de inteligência artificial em Goiânia e Trindade.</h1>
<div class="h2-g"><p class="lead">Eu sou o Lucas Rangel, da Rangel Tech. Entro na sua empresa, acho onde o dinheiro está vazando e deixo a IA rodando dentro da operação em até 90 dias. Atendo presencialmente na Grande Goiânia e on-line no Brasil todo.</p>
<div><div class="acoes">{cta}<a class="btn btn-sec" data-zap data-msg="Oi Lucas! Vi a consultoria de IA em Goiânia e quero conversar." href="#">Falar no WhatsApp</a></div><p class="mini">Raio-X de 30 min · de R$ 997 por R$ 0 até domingo à meia-noite</p></div></div>
</div></section>
<section class="faixa-logos"><div class="w"><p>IA que eu já coloquei na operação de</p>{logos_html()}</div></section>
<section class="bloco"><div class="w"><span class="mono">O que a consultoria entrega</span><h2>IA trabalhando, não mais uma ferramenta parada.</h2>
<p class="sub">Começo pelo Raio-X: meço quanto cada processo custa e escolho os que pagam a implantação primeiro.</p><div class="dor">{cards}</div></div></section>
<section class="bloco alt"><div class="w"><div class="split">
<div><span class="mono">Onde eu atendo</span><h2>Grande Goiânia presencial. Brasil inteiro on-line.</h2><p class="sub">{cid}</p>
<p class="sub">Rangel Tech · CNPJ 65.505.647/0001-10 · Trindade/GO · WhatsApp (62) 99967-1998</p>{cta}</div>
<div class="numeros"><div class="rev"><b>12 anos</b><span>com dados e IA</span></div><div class="rev"><b>21</b><span>empresas atendidas</span></div><div class="rev"><b>90 dias</b><span>para a IA rodar</span></div><div class="rev"><b>27 UFs</b><span>nota fiscal com o Gesthor</span></div></div></div></div></section>
<section class="bloco"><div class="w"><div class="split"><div><span class="mono">Perguntas</span><h2>O que perguntam antes de contratar.</h2></div>
<div class="faq">{''.join(f'<details><summary>{q}</summary><p>{r}</p></details>' for q, r in FAQ_LOCAL)}</div></div></div></section>
<section class="final"><div class="w"><h2>Sua empresa em Goiânia já pode ter IA.<br><em>Antes ou depois do concorrente?</em></h2><p class="lead" style="margin:0 auto 32px">2 minutos no Raio-X para ver quanto você perde. 30 minutos comigo para ver o caminho.</p>{cta}</div></section>
{RODAPE}
<div class="fixo"><a class="btn btn-ac" href="/diagnostico/">Raio-X grátis →</a></div>"""
    negocio = {"@type": "ProfessionalService", "@id": "https://rangeltech.net/#rangeltech", "name": "Rangel Tech · Consultoria de IA com Lucas Rangel",
               "url": "https://rangeltech.net/consultoria-ia-goiania/", "image": "https://rangeltech.net/lucas/img/lucas.webp", "logo": "https://rangeltech.net/img/simbolo.svg",
               "telephone": "+55-62-99967-1998", "priceRange": "R$ 0 a R$ 18.000", "founder": {"@type": "Person", "name": "Lucas Rangel", "url": "https://rangeltech.net/diagnostico/"},
               "address": {"@type": "PostalAddress", "streetAddress": "Rua Jezuíno Francisco dos Santos, Qd. 05, Lt. 35, Setor Morada do Lago", "addressLocality": "Trindade",
                           "addressRegion": "GO", "postalCode": "75393-348", "addressCountry": "BR"},
               "areaServed": [{"@type": "City", "name": c} for c in CIDADES] + [{"@type": "State", "name": "Goiás"}, {"@type": "Country", "name": "Brasil"}],
               "knowsAbout": ["Consultoria de inteligência artificial", "Implantação de IA em empresas", "Agentes de IA no WhatsApp", "Automação de processos", "Engenharia de dados", "Machine learning"],
               "openingHours": "Mo-Fr 08:00-18:00", "sameAs": ["https://www.instagram.com/lucasranngels/", "https://lucas.rangeltech.net"]}
    faq = {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in FAQ_LOCAL]}
    grava("/consultoria-ia-goiania/", doc("Consultoria de IA em Goiânia e Trindade · Lucas Rangel · Rangel Tech",
        "Consultoria e implantação de inteligência artificial em Goiânia, Trindade e Aparecida: IA no WhatsApp, pedidos, cobrança e gestão em até 90 dias. Raio-X grátis.",
        corpo, og="/lucas/img/lucas.webp", canonical="/consultoria-ia-goiania/", classe="pg-impl", ld={"@context": "https://schema.org", "@graph": [negocio, faq]}))


if __name__ == "__main__":
    pagina_lt("prompts", "prompts")
    pagina_lt("claude-code", "claude")
    pagina_agentes()
    pagina_vitrine()
    pagina_processos()
    pagina_diagnostico()
    pagina_gesthor()
    pagina_local()
