"""Gera os funis do Instagram (spec 109): /lucas/, /diagnostico/, /lucas/implantacao/ e /gesthor/.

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
    "@type": "Person", "name": "Lucas Rangel", "url": "https://rangeltech.net/lucas/", "image": "https://rangeltech.net/lucas/img/lucas.webp",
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
              "author": {"@type": "Person", "name": "Lucas Rangel", "url": "https://rangeltech.net/lucas/"},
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


# Provas (as 3 primeiras já estão no ai.rangeltech.net; prints em /funil/provas/)
DEP_MENTORIA = [
    ("Minha recepção vivia afogada no WhatsApp: paciente perguntando horário, preço, convênio. Com o Lucas, montamos o atendimento automático da clínica. Hoje ele responde e agenda sozinho.", "Carla M.", "clínica · Goiânia, GO", ("01_clinica_carla.webp", 1040, 1108)),
    ("Eu tinha uma pilha de ideias de IA e nenhuma saía do papel. O Lucas abriu o mapa inteiro e me mostrou qual resolve cada problema do meu negócio. Saí sabendo onde investir e onde não gastar um real.", "Rafael T.", "e-commerce · Curitiba, PR", None),
    ("Cada vez que travava eu mandava o print e o Lucas me destravava no mesmo dia. Foi a primeira vez que eu terminei uma automação e coloquei para rodar de verdade.", "Juliana P.", "agência · Recife, PE", None),
]
CASOS = [
    ("Clínica · 14 pessoas", "3 → 1", "pessoa no WhatsApp", "A recepção respondia horário, preço e convênio na mão até de noite. A IA passou a responder, agendar e confirmar consulta 24 horas.",
     "Tirei duas pessoas do WhatsApp e ninguém foi demitido: foram cuidar do paciente que está na cadeira.", "Carla M., dona de clínica · Goiânia, GO", ("01_clinica_carla.webp", 1040, 1108)),
    ("Distribuidora · 38 pessoas", "40 h", "por semana devolvidas", "Pedido chegava por WhatsApp, áudio e foto de papel, e alguém digitava tudo no ERP. Agora o agente lê, monta o pedido no sistema e só pede aprovação.",
     "O vendedor parou de digitar pedido e voltou a vender. No primeiro mês a gente fechou mais do que no trimestre.", "Marcelo A., distribuidora · Anápolis, GO", ("02_distribuidora_marcelo.webp", 1040, 1146)),
    ("Escritório contábil · 22 pessoas", "1.200", "documentos/mês sem digitação", "Nota, boleto e extrato chegavam por e-mail e WhatsApp e eram digitados um por um. O agente lê, classifica, lança e avisa o que está faltando.",
     "Fechamento que levava 8 dias agora sai em 3. A equipe é a mesma, só que fazendo o que importa.", "Patrícia S., contabilidade · Aparecida de Goiânia, GO", ("03_contabilidade_patricia.webp", 1040, 1056)),
]

RODAPE = f'<footer class="rodape"><div class="w">Lucas Rangel · Rangel Tech · {CNPJ} · <a href="https://avaliacoes.rangeltech.net/">Avaliações</a> · <a href="/privacidade/">Privacidade</a> · <a href="/loja/">Loja</a> · © <span data-ano></span></div></footer>'


# =============================================================== /lucas/ (link da bio)
def pagina_lucas() -> None:
    zap_msg = "Oi Lucas! Vim pelo seu Instagram e quero conversar."
    corpo = f"""<main class="estreito links">
<img class="avatar" src="/lucas/img/lucas-rosto.webp" alt="Lucas Rangel" width="112" height="112">
<h1>Lucas Rangel</h1>
<p class="bio"><b>Eu coloco IA rodando dentro da sua empresa.</b><br>12 anos de IA · Bradesco, Cielo, Drogasil · criador do Gesthor · pai de 3</p>
<div class="chips"><span class="chip"><b>+50</b> empresas</span><span class="chip"><b>111</b> problemas resolvidos</span><span class="chip"><b>12</b> anos só com IA</span></div>
<div class="lista">
{lk('/diagnostico/', 'search', 'Descubra quanto dinheiro você está perdendo', 'Raio-X grátis · 2 minutos · resultado na hora', 'top pulso')}
{lk('/lucas/implantacao/', 'workflow', 'IA rodando na sua empresa em 90 dias', 'Raio-X + implantação feita por mim e minha equipe')}
{lk('/checkout/mentoria-whatsapp/', 'compass', 'Mentoria: monte sua IA comigo', 'Pelo WhatsApp ou cara a cara · garantia de 7 dias')}
{lk('/lucas/7-processos/', 'file-down', 'Guia grátis: 7 processos que a IA assume amanhã', 'com quanto cada um custa e o prompt para testar hoje')}
<p class="tit-lista">Comece hoje, gastando pouco</p>
{lk('/ofertas/prompts/', 'file-text', '100 prompts que fazem o trabalho da sua equipe', 'R$ 27 · acesso na hora')}
{lk('/ofertas/agentes-prontos/', 'bot', 'Agentes de IA prontos para copiar e usar', 'a partir de R$ 47')}
{lk('/ofertas/claude-code/', 'terminal', 'Claude Code: do zero ao sistema no ar', 'R$ 97 · guia passo a passo')}
<p class="tit-lista">Ferramentas da Rangel Tech</p>
{lk('https://gesthor.rangeltech.net/', 'store', 'Gesthor: sistema com IA para sua loja', 'Caixa, nota, Pix e delivery · teste 3 dias grátis')}
{lk('/ofertas/', 'layout-grid', 'Todas as ferramentas de IA', 'Foto profissional, vídeo, nota fiscal e atendimento no WhatsApp')}
{lk('/produtos/', 'building-2', 'Tenha sua software house', 'Código-fonte de sistemas com IA, com a sua marca')}
{lk('#', 'message-circle', 'Falar comigo no WhatsApp', 'Respondo pessoalmente', 'zap', zap_msg)}
</div>
<p class="tit-lista" style="text-align:center;margin-top:40px">Já coloquei IA na operação de</p>
{logos_html()}
<div class="mini-dep">{''.join(dep(*d) for d in DEP_MENTORIA[:2])}</div>
</main>
<p class="rod">Rangel Tech · {CNPJ}<br><a href="/privacidade/">Privacidade</a> · <a href="/loja/">Todos os produtos</a> · © <span data-ano></span></p>"""
    grava("/lucas/", doc("Lucas Rangel · IA rodando dentro da sua empresa", "Diagnóstico grátis, implantação de IA em 90 dias, mentoria e produtos de IA do Lucas Rangel.", corpo, og="/lucas/img/lucas.webp", canonical="/lucas/", classe="pg-links", ld=LUCAS_LD))


# =============================================================== /diagnostico/
# Chat Raio-X de IA (spec 111 §18). A lógica fica em public/diagnostico/raiox.js; aqui só a casca.
def bumps_json() -> str:
    """Bumps de cada produto e os combos que existem na Cakto (mesma fonte do checkout, tools/build.py)."""
    import build as corp
    d = {m: [{"k": b["k"], "nome": b["nome"], "preco": b["preco"], "de": b["de"], "texto": b["texto"]} for b in corp.CHECKOUTS[m].get("bumps", [])]
         for m in corp.BUMPS_DE if corp.CHECKOUTS[m].get("combos")}
    return json.dumps(d, ensure_ascii=False).replace("</", "<\\/")


def pagina_diagnostico() -> None:
    st_dados = stories.gera(CNPJ)
    rx_bumps = bumps_json()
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
<link rel="stylesheet" href="/diagnostico/raiox.css?v=13">
<link rel="stylesheet" href="/diagnostico/stories.css?v=10">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"Service","name":"Raio-X de IA","provider":{{"@type":"Organization","name":"Rangel Tech","url":"https://rangeltech.net"}},"areaServed":"BR","description":"{desc}","offers":{{"@type":"Offer","price":"0","priceCurrency":"BRL"}},"url":"https://rangeltech.net/diagnostico/","brand":{{"@type":"Person","name":"Lucas Rangel","url":"https://rangeltech.net/lucas/"}}}}</script>
</head>
<body>
<canvas id="rede" aria-hidden="true"></canvas>
<div class="rx-app">
<header class="rx-topo"><button class="rx-quem" type="button" data-gaveta><span class="av"></span><span><b>Lucas Rangel</b><small>online agora</small></span></button><button class="rx-chip" type="button" data-gaveta>Quem é o Lucas?</button></header>
<main class="rx-tela" id="tela" aria-live="polite"><section class="rx-estatico"><h1>Descubra quanto dinheiro você está perdendo sem IA</h1><p>Raio-X grátis do Lucas Rangel: 7 perguntas, 2 minutos, e você vê em reais quanto perde com cliente indo pro concorrente, hora jogada no lixo e salário parado. Serve pra dono de empresa, CLT e dev. De R$ 997 por R$ 0 até domingo à meia-noite, com call de diagnóstico comigo.</p></section><noscript><p class="carregando">Ative o JavaScript para fazer o Raio-X, ou fale comigo no <a href="https://wa.me/5562999671998">WhatsApp</a>.</p></noscript></main>
<footer class="rx-rod">{CNPJ} · Goiânia, GO<br><a href="/privacidade/">Privacidade e termos</a> · <a href="/loja/">Loja</a></footer>
</div>
<div class="st" id="st" hidden role="dialog" aria-modal="true" aria-label="Quem é o Lucas Rangel"></div>
<script type="application/json" id="st-dados">{st_dados}</script>
<script type="application/json" id="rx-bumps">{rx_bumps}</script>
<script src="/assets/rastro.js?v=1" defer></script>
<script src="/diagnostico/stories.js?v=8" defer></script>
<script src="/diagnostico/raiox.js?v=16" defer></script>
<script src="/assets/saida.js?v=6" defer></script>
</body>
</html>
"""
    grava("/diagnostico/", html)


# =============================================================== /lucas/implantacao/
def painel_operacao() -> str:
    """Painel de exemplo da operação com IA (HTML puro): mostra o produto funcionando, não um ícone."""
    semanas = [22, 31, 38, 44, 52, 61, 66, 74, 79, 85, 91, 96]
    barras = "".join(f'<i style="height:{v}%"></i>' for v in semanas)
    feed = [("09:42", "Atendimento", "Agendou consulta para Mariana S. às 15h e confirmou no WhatsApp"),
            ("09:38", "Pedidos", "Leu o áudio do cliente Mercado Bom Preço e lançou pedido #4821 no ERP"),
            ("09:31", "Financeiro", "Conciliou 37 lançamentos do extrato do Itaú. 2 aguardam revisão"),
            ("09:20", "Vendas", "Retomou 6 orçamentos parados há mais de 3 dias"),
            ("08:00", "Relatório", "Enviou o resumo de ontem ao dono: R$ 18.420 em vendas, +12%")]
    itens = "".join(f'<li><time>{h}</time><span class="tag-ag">{a}</span><p>{t}</p></li>' for h, a, t in feed)
    menu = "".join(f'<span class="{"on" if i == 0 else ""}">{ic(n, "i-s")}{t}</span>' for i, (n, t) in enumerate(
        [("layout-grid", "Visão geral"), ("message-circle", "Atendimento"), ("package", "Pedidos"), ("wallet", "Financeiro"), ("chart-column", "Relatórios")]))
    return f"""<div class="app rev" aria-label="Exemplo do painel da operação com IA">
<div class="app-bar"><span class="pts"><i></i><i></i><i></i></span><span class="app-tit">Operação com IA · Clínica Vida</span><span class="vivo">Ao vivo</span></div>
<div class="app-corpo"><nav class="app-menu">{menu}</nav>
<div class="app-main">
<div class="kpis"><div><span>Mensagens respondidas hoje</span><b>1.284</b><em>+18% vs. ontem</em></div><div><span>Horas devolvidas no mês</span><b>312 h</b><em>≈ 2 pessoas</em></div>
<div><span>Pedidos lançados</span><b>486</b><em>0 digitados à mão</em></div><div><span>Tempo de resposta</span><b>14 s</b><em>era 2 h 40 min</em></div></div>
<div class="app-g"><div class="app-card"><div class="app-card-t">Horas devolvidas por semana</div><div class="graf">{barras}</div><div class="graf-x"><span>Sem. 1</span><span>Sem. 12</span></div></div>
<div class="app-card"><div class="app-card-t">Atividade dos agentes</div><ul class="feed">{itens}</ul></div></div>
</div></div></div>"""


def pagina_implantacao() -> None:
    cta = '<a class="btn btn-ac" href="/diagnostico/">Fazer meu diagnóstico grátis →</a>'
    casos = "".join(
        f'<div class="caso rev"><span class="ramo">{r}</span><div class="res">{n}</div><b>{u}</b><p>{t}</p><blockquote>“{q}”<cite>{c}</cite></blockquote>{prova_zap(p, c)}</div>'
        for r, n, u, t, q, c, p in CASOS
    )
    bento = f"""<div class="bento">
<div class="tile t-lg rev"><div class="tile-tx"><span class="mono">01 · Atendimento</span><h3>Responde, agenda e vende no WhatsApp. 24 horas.</h3><p>Passa para uma pessoa só quando é negociação, reclamação ou exceção.</p></div>
<div class="chat"><div class="msg cli">Oi, vocês têm horário amanhã à tarde?</div><div class="msg ia">Temos sim: 15h com a Dra. Ana ou 16h30 com o Dr. Paulo. Qual prefere?</div><div class="msg cli">15h</div><div class="msg ia">Confirmado: amanhã, 15h, com a Dra. Ana. Te lembro 2 horas antes.</div></div></div>
<div class="tile t-lg rev"><div class="tile-tx"><span class="mono">02 · Documentos</span><h3>Lê nota, boleto e extrato e lança sozinha.</h3></div>
<div class="doc"><div class="doc-arq">{ic("file-text", "i-s")}nota_fornecedor_4821.pdf</div><dl><div><dt>Fornecedor</dt><dd>Distribuidora Centro-Oeste</dd></div><div><dt>Valor</dt><dd>R$ 4.280,00</dd></div><div><dt>Vencimento</dt><dd>22/12</dd></div><div><dt>Categoria</dt><dd>Mercadoria</dd></div></dl><div class="doc-ok">{ic("check", "i-s")}Lançado no contas a pagar</div></div></div>
<div class="tile rev"><div class="tile-tx"><span class="mono">03 · Vendas</span><h3>Follow-up até o cliente responder.</h3></div>
<div class="seq"><span><b>Dia 1</b>Lembrete do orçamento</span><span><b>Dia 3</b>Condição nova</span><span><b>Dia 7</b>Última chamada</span><span class="ok"><b>Respondeu</b>Vendedor avisado</span></div></div>
<div class="tile rev"><div class="tile-tx"><span class="mono">04 · Financeiro</span><h3>Cobra no tom certo e dá baixa sozinha.</h3></div>
<div class="cob"><div><span>João P.</span><em class="pago">Pago</em></div><div><span>Ana R.</span><em class="lemb">Lembrete enviado</em></div><div><span>Mercado Sol</span><em class="acordo">Acordo em 3x</em></div></div></div>
<div class="tile rev"><div class="tile-tx"><span class="mono">05 · Gestão</span><h3>O número da empresa chega no seu WhatsApp às 8h.</h3><p>E você pergunta o que quiser, em português, a qualquer hora.</p></div>
<div class="chat"><div class="msg ia">Bom dia! Ontem: <b>R$ 18.420</b> em vendas (+12%). Estoque de embalagem acaba em 4 dias.</div><div class="msg cli">Quem está atrás da meta?</div><div class="msg ia">O Carlos, com 61%. Os outros passam de 80%.</div></div></div>
</div>"""
    passos = [("Semana 1", "Raio-X", "Entrevisto quem faz o trabalho, meço o tempo de cada processo e calculo quanto cada um custa."),
              ("Semana 2", "Escolha", "Você recebe o mapa: os 3 processos que mais devolvem dinheiro e o retorno esperado de cada um."),
              ("Semanas 3 a 10", "Construção", "Minha equipe monta os agentes, liga no seu WhatsApp, ERP e planilhas e testa com o seu time."),
              ("Semanas 11 e 12", "Operação", "IA no ar, equipe treinada e painel com as horas e o dinheiro devolvidos.")]
    linha = "".join(f'<li class="rev"><span class="mono">{i+1:02d}</span><div><small>{s}</small><h3>{t}</h3><p>{d}</p></div></li>' for i, (s, t, d) in enumerate(passos))
    faq = [("Minha empresa é pequena. Serve?", "Se você tem pelo menos uma pessoa passando o dia em tarefa repetitiva, serve. O Raio-X mostra se a conta fecha antes de qualquer investimento grande."),
           ("Preciso trocar meu sistema?", "Não. A IA trabalha em cima do que você já usa: WhatsApp, ERP, planilha, e-mail. Se não houver integração pronta, a gente constrói."),
           ("Meus dados ficam seguros?", "Ficam no seu ambiente. Para dado sensível, a IA pode rodar no seu próprio servidor, sem nada sair da empresa."),
           ("E se a IA errar?", "Ação sensível (pagar, cancelar, emitir) passa por aprovação humana. Tudo que o agente faz fica registrado."),
           ("Quanto tempo até ver resultado?", "O primeiro processo costuma entrar no ar entre a 4ª e a 6ª semana. Em 90 dias os 3 processos escolhidos estão rodando."),
           ("Por que só 4 por mês?", "Porque eu participo de cada implantação. Sou eu e a minha equipe dentro da sua empresa.")]
    corpo = f"""<header class="topo"><div class="w"><a class="marca" href="/lucas/"><img src="/lucas/img/lucas-rosto.webp" alt=""><span>Lucas Rangel</span></a>
<nav class="nav-links"><a href="#como">O que a IA faz</a><a href="#metodo">Método</a><a href="#casos">Casos</a><a href="#investimento">Investimento</a></nav>
<a class="btn btn-ac btn-p" href="/diagnostico/">Diagnóstico grátis</a></div></header>
<section class="h2-heroi"><div class="w">
<span class="mono">Implantação de IA · empresas de 5 a 200 pessoas</span>
<h1 class="mega">Sua equipe para de fazer trabalho de robô. A IA assume.</h1>
<div class="h2-g"><p class="lead">Eu entro na sua empresa, acho onde o dinheiro está vazando e deixo a IA rodando dentro da operação em 90 dias: atendimento, pedido, documento, cobrança e relatório.</p>
<div><div class="acoes">{cta}<a class="btn btn-sec" href="#metodo">Ver o método</a></div><p class="mini">Diagnóstico de 30 min, sem custo · 4 implantações por mês</p></div></div>
{painel_operacao()}
<p class="nota-painel">Exemplo de painel de uma clínica depois da implantação.</p>
</div></section>
<section class="faixa-logos"><div class="w"><p>A mesma IA que eu já coloquei na operação de</p>{logos_html()}</div></section>
<section class="bloco"><div class="w"><div class="split">
<div><span class="mono">O problema</span><h2>Toda empresa que roda no manual perde dinheiro todo dia.</h2><p class="sub">Você não precisa de mais um curso de IA nem de um ChatGPT aberto numa aba. Precisa de IA trabalhando.</p></div>
<div class="dor"><div class="card ruim rev"><h3>Hoje</h3><ul><li>3 pessoas respondendo WhatsApp e o cliente ainda espera</li><li>Pedido digitado na mão, com erro, toda semana</li><li>Lead que esfriou porque ninguém chamou de volta</li><li>Relatório que só sai quando você cobra</li><li>A empresa só funciona com você lá</li></ul></div>
<div class="card bom rev"><h3>Depois da implantação</h3><ul><li>A IA atende, agenda e vende 24 horas</li><li>Pedido, nota e documento lançados sozinhos</li><li>Follow-up automático até o cliente responder</li><li>Número da empresa no seu WhatsApp às 8h</li><li>Sua equipe fazendo o que dá dinheiro</li></ul></div></div></div></div></section>
<section class="bloco alt" id="como"><div class="w"><span class="mono">O que a IA assume</span><h2>Cinco frentes. Você escolhe por onde começar.</h2><p class="sub">No Raio-X a gente escolhe os processos que pagam a implantação primeiro.</p>{bento}</div></section>
<section class="bloco" id="metodo"><div class="w"><div class="split">
<div><span class="mono">Método</span><h2>4 etapas, 90 dias.</h2><p class="sub">Escalar processo errado com IA é caos automatizado. Por isso eu começo pelo Raio-X.</p>{cta}</div>
<ol class="linha">{linha}</ol></div></div></section>
<section class="bloco alt" id="casos"><div class="w"><span class="mono">Casos</span><h2>Quem já tirou a empresa do manual.</h2><p class="sub">Resultados de clientes. Nome da empresa só com autorização.</p><div class="casos">{casos}</div>
<div class="numeros" style="margin-top:40px"><div class="rev"><b>+50</b><span>empresas atendidas</span></div><div class="rev"><b>111</b><span>problemas resolvidos com IA</span></div><div class="rev"><b>12 anos</b><span>só com inteligência artificial</span></div><div class="rev"><b>150+</b><span>artigos técnicos publicados</span></div></div></div></section>
<section class="bloco"><div class="w"><div class="fundador">
<div class="foto rev"><img src="/lucas/img/lucas.webp" alt="Lucas Rangel" width="800" height="1000" loading="lazy"></div>
<div class="rev"><span class="mono">Quem implanta</span><h2>Lucas Rangel</h2>
<p class="citacao">“Eu não vendo curso nem ferramenta. Eu entro na sua empresa com a minha equipe e só saio quando a IA está rodando e a conta fecha.”</p>
<ul class="cred"><li><b>12 anos</b> só com inteligência artificial</li><li><b>Bradesco, Cielo e Drogasil</b> com IA na operação</li><li><b>Criador do Gesthor</b>, sistema com IA que emite nota nos 27 estados</li><li><b>+50 empresas</b> atendidas, de clínica a distribuidora</li></ul>
<div class="vsl" id="vsl"><div><div class="play">{ic("play")}</div><b>Vídeo em breve</b></div></div></div></div></div></section>
<section class="bloco alt" id="investimento"><div class="w"><span class="mono">Investimento</span><h2>O Raio-X é a porta.</h2><p class="sub">Se fizer sentido, ele vira desconto na implantação.</p>
<div class="precos">
<div class="preco rev"><h3>Raio-X de IA</h3><p class="nota">1 semana · o mapa do dinheiro</p><div class="v">R$ 997</div><p class="nota">100% abatido na implantação</p><ul><li>Entrevista com quem faz o trabalho</li><li>Custo de cada processo, em reais</li><li>Os 3 processos que a IA assume primeiro</li><li>Retorno esperado e prazo</li><li>Seu, mesmo se não seguir comigo</li></ul><a class="btn btn-sec" href="/diagnostico/">Começar pelo diagnóstico</a></div>
<div class="preco dest rev"><span class="rot">Mais escolhido</span><h3>Implantação Acompanhada</h3><p class="nota">90 dias · IA rodando na operação</p><div class="de">R$ 18.000</div><div class="v">R$ 12.000</div><p class="nota">ou 12x no cartão · valor final definido no Raio-X</p><ul><li>Tudo do Raio-X</li><li>Agentes construídos para os seus processos</li><li>Ligação com WhatsApp, ERP, e-mail e planilhas</li><li>Equipe treinada e manual de operação</li><li>Painel de horas e dinheiro devolvidos</li><li>WhatsApp direto comigo e com a minha equipe</li></ul>{cta}</div>
<div class="preco rev"><h3>Operação mensal</h3><p class="nota">depois da implantação</p><div class="v">R$ 1.500<small> a 3.000/mês</small></div><p class="nota">conforme o número de agentes</p><ul><li>Ajustes e novos fluxos todo mês</li><li>Monitoramento e correção</li><li>Relatório mensal de retorno</li><li>Prioridade no suporte</li></ul><a class="btn btn-sec" data-zap data-msg="Oi Lucas! Quero saber da operação mensal de IA." href="#">Falar no WhatsApp</a></div>
</div>
<div class="garantia rev"><div class="sel">{ic("shield-check")}</div><div><h3>Se eu não achar um processo que pague a implantação, eu digo para você não fazer.</h3><p>E você fica com o mapa do Raio-X do mesmo jeito. Eu só implanto onde a conta fecha.</p></div></div></div></section>
<section class="bloco"><div class="w"><div class="split"><div><span class="mono">Perguntas</span><h2>O que todo dono pergunta antes.</h2><p class="sub">Ficou outra dúvida? <a href="#" data-zap data-msg="Oi Lucas! Tenho uma dúvida sobre a implantação de IA.">Fala comigo no WhatsApp</a>.</p></div>
<div class="faq">{''.join(f'<details><summary>{q}</summary><p>{r}</p></details>' for q, r in faq)}</div></div></div></section>
<section class="final"><div class="w"><span class="escassez">4 implantações por mês</span><h2>Toda empresa vai ter IA.<br><em>Antes ou depois do seu concorrente?</em></h2><p class="lead" style="margin:0 auto 32px">Comece pelo diagnóstico grátis. 2 minutos para ver o número, 30 minutos comigo para ver o caminho.</p>{cta}</div></section>
{RODAPE}
<div class="fixo"><a class="btn btn-ac" href="/diagnostico/">Diagnóstico grátis →</a></div>"""
    grava("/lucas/implantacao/", doc("Implantação de IA na sua empresa em 90 dias · Lucas Rangel", "Raio-X de IA e implantação acompanhada: atendimento, pedidos, documentos, cobrança e relatórios rodando com IA em 90 dias.", corpo, og="/lucas/img/lucas.webp", canonical="/lucas/implantacao/", classe="pg-impl",
        ld={"@context": "https://schema.org", "@type": "Service", "name": "Implantação de IA na empresa em 90 dias", "serviceType": "Consultoria e implantação de inteligência artificial",
            "provider": RT_ORG, "areaServed": "BR", "url": "https://rangeltech.net/lucas/implantacao/"}))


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
    return (f'<header class="topo"><div class="w"><a class="marca" href="/lucas/"><img src="/lucas/img/lucas-rosto.webp" alt=""><span>Lucas Rangel</span></a>'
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
    pdf = "/lucas/7-processos/7-processos-ia-lucas-rangel.pdf"
    imgs = "".join(f'<img src="/ofertas/img/lt-processos-{i}.webp" alt="" width="744" height="1052">' for i in range(3))
    itens = ["Responder WhatsApp", "Digitar pedido no sistema", "Follow-up de orçamento", "Lançar nota, boleto e extrato",
             "Cobrar quem atrasou", "Montar o relatório do mês", "Responder “quanto vendeu hoje?”"]
    corpo = f"""<header class="topo"><div class="w"><a class="marca" href="/lucas/"><img src="/lucas/img/lucas-rosto.webp" alt=""><span>Lucas Rangel</span></a><a class="btn btn-ac btn-p" href="/diagnostico/">Diagnóstico grátis</a></div></header>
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
<a class="prod rev" href="/lucas/implantacao/"><div class="tx"><b>IA rodando em 90 dias</b><span>Eu e a minha equipe colocamos os 7 processos rodando sozinhos.</span><em>a partir do Raio-X</em></div></a>
</div></div></section>
{RODAPE}<div class="fixo"><a class="btn btn-ac btn-g" href="{pdf}" download data-lead>Baixar meu guia grátis ↓</a></div>"""
    grava("/lucas/7-processos/", doc("7 processos que a IA assume na sua empresa · Guia grátis", "Quanto cada processo custa hoje, como a IA faz e um prompt para testar ainda hoje. Guia gratuito do Lucas Rangel.", corpo, og="/ofertas/img/lt-processos-0.webp", canonical="/lucas/7-processos/"))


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
<details><summary>O agente responde sozinho no meu WhatsApp?</summary><p>Não: ele escreve a resposta e você envia. Para a IA responder sozinha no WhatsApp, veja a <a href="/ofertas/recepcionista/">Recepcionista de IA</a> ou a <a href="/lucas/implantacao/">implantação</a>.</p></details>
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
            card("/lucas/implantacao/", "/lucas/img/lucas.webp", "Implantação de IA na sua empresa", "Eu e a minha equipe colocamos a IA rodando na sua operação em 90 dias.", "diagnóstico grátis")]
    corpo = f"""<header class="topo"><div class="w"><a class="marca" href="/lucas/"><img src="/lucas/img/lucas-rosto.webp" alt=""><span>Lucas Rangel</span></a><a class="btn btn-ac btn-p" href="/diagnostico/">Diagnóstico grátis</a></div></header>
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
    corpo = f"""<header class="topo"><div class="w"><a class="marca" href="/lucas/"><img src="/lucas/img/lucas-rosto.webp" alt=""><span>Lucas Rangel</span></a>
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
<div class="numeros"><div class="rev"><b>12 anos</b><span>com dados e IA</span></div><div class="rev"><b>+50</b><span>empresas atendidas</span></div><div class="rev"><b>90 dias</b><span>para a IA rodar</span></div><div class="rev"><b>27 UFs</b><span>nota fiscal com o Gesthor</span></div></div></div></div></section>
<section class="bloco"><div class="w"><div class="split"><div><span class="mono">Perguntas</span><h2>O que perguntam antes de contratar.</h2></div>
<div class="faq">{''.join(f'<details><summary>{q}</summary><p>{r}</p></details>' for q, r in FAQ_LOCAL)}</div></div></div></section>
<section class="final"><div class="w"><h2>Sua empresa em Goiânia já pode ter IA.<br><em>Antes ou depois do concorrente?</em></h2><p class="lead" style="margin:0 auto 32px">2 minutos no Raio-X para ver quanto você perde. 30 minutos comigo para ver o caminho.</p>{cta}</div></section>
{RODAPE}
<div class="fixo"><a class="btn btn-ac" href="/diagnostico/">Raio-X grátis →</a></div>"""
    negocio = {"@type": "ProfessionalService", "@id": "https://rangeltech.net/#rangeltech", "name": "Rangel Tech · Consultoria de IA com Lucas Rangel",
               "url": "https://rangeltech.net/consultoria-ia-goiania/", "image": "https://rangeltech.net/lucas/img/lucas.webp", "logo": "https://rangeltech.net/img/simbolo.svg",
               "telephone": "+55-62-99967-1998", "priceRange": "R$ 0 a R$ 18.000", "founder": {"@type": "Person", "name": "Lucas Rangel", "url": "https://rangeltech.net/lucas/"},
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
    pagina_lucas()
    pagina_diagnostico()
    pagina_implantacao()
    pagina_gesthor()
    pagina_local()
