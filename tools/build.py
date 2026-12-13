"""Gera as páginas estáticas de public/ a partir de um cabeçalho e rodapé únicos.

Uso: python tools/build.py   (rodar antes de commitar; o resultado em public/ é o que vai para a imagem)
"""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "public"
WA = "https://wa.me/5562999671998"
WA_PROJETO = WA + "?text=Ol%C3%A1%2C%20quero%20falar%20com%20um%20especialista%20da%20Rangel%20Tech"
WA_SUPORTE = WA + "?text=Ol%C3%A1%2C%20preciso%20de%20suporte"
EMAIL = "comercial@rangeltech.net"

ICONES = {
    "seta": '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    "externo": '<path d="M7 7h10v10"/><path d="M7 17 17 7"/>',
    "baixo": '<path d="m6 9 6 6 6-6"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "menu": '<line x1="4" x2="20" y1="7" y2="7"/><line x1="4" x2="20" y1="12" y2="12"/><line x1="4" x2="20" y1="17" y2="17"/>',
    "fechar": '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    "codigo": '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
    "dados": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5"/><path d="M3 12a9 3 0 0 0 18 0"/>',
    "plug": '<path d="M12 22v-5"/><path d="M9 8V2"/><path d="M15 8V2"/><path d="M18 8v5a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8Z"/>',
    "headset": '<path d="M3 11h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-5Zm0 0a9 9 0 1 1 18 0m0 0v5a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3Z"/><path d="M21 16v2a4 4 0 0 1-4 4h-5"/>',
    "nuvem": '<path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/>',
    "escudo": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "pulso": '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
    "brilho": '<path d="M9.94 14.06 8.5 20l-1.44-5.94L1 12.5l6.06-1.44L8.5 5l1.44 6.06L16 12.5z"/><path d="M19 2v5"/><path d="M21.5 4.5h-5"/>',
    "loja": '<path d="M2 7h20l-2-5H4Z"/><path d="M4 7v13a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7"/><path d="M9 22v-6h6v6"/>',
    "talher": '<path d="M3 2v7c0 1.1.9 2 2 2h4a2 2 0 0 0 2-2V2"/><path d="M7 2v20"/><path d="M21 15V2a5 5 0 0 0-5 5v6c0 1.1.9 2 2 2h3Zm0 0v7"/>',
    "chave": '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>',
    "caminhao": '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.62l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>',
    "educacao": '<path d="M22 10v6M2 10l10-5 10 5-10 5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/>',
    "saude": '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/><path d="M3.22 12H9.5l.5-1 2 4.5 2-7 1.5 3.5h5.27"/>',
    "predio": '<path d="M6 22V4a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v18Z"/><path d="M6 12H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2"/><path d="M18 9h2a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-2"/><path d="M10 6h4"/><path d="M10 10h4"/><path d="M10 14h4"/><path d="M10 18h4"/>',
    "alvo": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "olho": '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
    "pessoas": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "cadeado": '<rect width="18" height="11" x="3" y="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "telefone": '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>',
    "email": '<rect width="20" height="16" x="2" y="4" rx="2"/><path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>',
    "local": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
    "whats": '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
    "camadas": '<path d="m12 2 10 5-10 5L2 7Z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
}


def ic(nome: str, cls: str = "icone") -> str:
    return f'<svg class="{cls}" aria-hidden="true"><use href="#i-{nome}"/></svg>'


SIMBOLOS = "".join(f'<symbol id="i-{k}" viewBox="0 0 24 24">{v}</symbol>' for k, v in ICONES.items())

MENU_SOLUCOES = [
    ("Gesthor", "Gestão completa para pequenas e médias empresas, com IA", "/solucoes/#gesthor"),
    ("LUAR", "Atendimento multicanal e operação com agentes de IA", "/solucoes/#luar"),
    ("Soluções sob medida", "Plataformas desenhadas para o seu processo", "/servicos/#desenvolvimento"),
]
MENU_SERVICOS = [
    ("Desenvolvimento de software", "Sistemas web, aplicativos e plataformas", "/servicos/#desenvolvimento"),
    ("Dados e inteligência artificial", "Engenharia de dados, BI e IA aplicada", "/servicos/#dados"),
    ("Integrações e APIs", "ERPs, bancos, marketplaces e meios de pagamento", "/servicos/#integracoes"),
    ("Sustentação e suporte", "Operação contínua com acordo de nível de serviço", "/servicos/#suporte"),
    ("Infraestrutura e cloud", "Ambientes seguros, monitorados e com backup", "/servicos/#infra"),
]


def menu_drop(titulo, itens, rota):
    links = "".join(
        f'<a href="{h}"><strong>{t}</strong><span>{d}</span></a>' for t, d, h in itens
    )
    return (
        f'<div class="item-menu"><a class="gatilho" href="{rota}">{titulo} {ic("baixo", "icone icone-p")}</a>'
        f'<div class="painel">{links}</div></div>'
    )


def cabecalho(ativo: str) -> str:
    def a(rota, texto):
        cur = ' aria-current="page"' if ativo == rota else ""
        return f'<a href="{rota}"{cur}>{texto}</a>'

    return f"""
<div class="barra-topo">
  <div class="caixa">
    <span>Rangel Tech · Software, dados e inteligência artificial</span>
    <nav aria-label="Atendimento">
      <a href="tel:+5562999671998">{ic("telefone", "icone icone-p")}+55 62 99967-1998</a>
      <a href="mailto:{EMAIL}">{ic("email", "icone icone-p")}{EMAIL}</a>
      <a href="{WA_SUPORTE}" target="_blank" rel="noopener">{ic("headset", "icone icone-p")}Suporte ao cliente</a>
    </nav>
  </div>
</div>
<header class="topo">
  <div class="caixa">
    <a class="marca" href="/" aria-label="Rangel Tech, início"><img src="/img/simbolo-escuro.svg" alt="" width="32" height="34"><span>Rangel <b>Tech</b></span></a>
    <nav class="menu" id="menu" aria-label="Principal">
      {menu_drop("Soluções", MENU_SOLUCOES, "/solucoes/")}
      {menu_drop("Serviços", MENU_SERVICOS, "/servicos/")}
      {a("/segmentos/", "Segmentos")}
      {a("/empresa/", "A empresa")}
      {a("/contato/", "Contato")}
      <a class="botao botao-primario menu-cta" href="/contato/">Fale com um especialista</a>
    </nav>
    <button class="abrir-menu" type="button" aria-label="Abrir menu" aria-controls="menu" aria-expanded="false">{ic("menu")}</button>
  </div>
</header>"""


RODAPE = f"""
<footer class="rodape">
  <div class="caixa">
    <div class="rodape-grade">
      <div class="rodape-marca">
        <a class="marca marca-clara" href="/"><img src="/img/simbolo.svg" alt="" width="32" height="34"><span>Rangel <b>Tech</b></span></a>
        <p>Software, dados e inteligência artificial para empresas que querem crescer com segurança.</p>
        <a class="botao botao-primario" href="/contato/">Fale com um especialista</a>
      </div>
      <div><h4>Soluções</h4><a href="/solucoes/#gesthor">Gesthor</a><a href="/solucoes/#luar">LUAR</a><a href="/servicos/#desenvolvimento">Sob medida</a></div>
      <div><h4>Serviços</h4><a href="/servicos/#desenvolvimento">Desenvolvimento</a><a href="/servicos/#dados">Dados e IA</a><a href="/servicos/#integracoes">Integrações</a><a href="/servicos/#suporte">Sustentação</a><a href="/servicos/#infra">Infraestrutura</a></div>
      <div><h4>Empresa</h4><a href="/empresa/">Quem somos</a><a href="/empresa/#lideranca">Liderança</a><a href="/segmentos/">Segmentos</a><a href="/privacidade/">Privacidade e LGPD</a></div>
      <div><h4>Atendimento</h4><a href="tel:+5562999671998">+55 62 99967-1998</a><a href="mailto:{EMAIL}">{EMAIL}</a><a href="{WA_SUPORTE}" target="_blank" rel="noopener">Suporte ao cliente</a><span>Seg. a sex., 8h às 18h</span></div>
    </div>
    <div class="rodape-legal">
      <span>© 2026 RANGEL TECHNOLOGIA E INFORMACAO LTDA · CNPJ 65.505.647/0001-10</span>
      <span>Rua Jezuíno Francisco dos Santos, Qd. 05, Lt. 35, Setor Morada do Lago, Trindade/GO, CEP 75.393-348</span>
    </div>
  </div>
</footer>"""


def pagina(rota: str, titulo: str, descricao: str, corpo: str, arquivo: str | None = None) -> None:
    canon = f"https://rangeltech.net{rota}"
    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<meta name="description" content="{descricao}">
<meta name="theme-color" content="#ffffff">
<link rel="icon" type="image/png" href="/img/simbolo.png">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Rangel Tech">
<meta property="og:title" content="{titulo}">
<meta property="og:description" content="{descricao}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="https://rangeltech.net/img/simbolo.png">
<link rel="stylesheet" href="/assets/estilo.css?v=3">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"ProfessionalService","@id":"https://rangeltech.net/#empresa","name":"Rangel Tech","legalName":"RANGEL TECHNOLOGIA E INFORMACAO LTDA","taxID":"65.505.647/0001-10","url":"https://rangeltech.net","logo":"https://rangeltech.net/img/simbolo.png","image":"https://rangeltech.net/img/simbolo.png","description":"Software house, consultoria e suporte em tecnologia: plataformas de gestão e atendimento com IA, desenvolvimento sob medida, dados e sustentação.","email":"{EMAIL}","telephone":"+55 62 99967-1998","address":{{"@type":"PostalAddress","streetAddress":"Rua Jezuíno Francisco dos Santos, Qd. 05, Lt. 35, Setor Morada do Lago","addressLocality":"Trindade","addressRegion":"GO","postalCode":"75393-348","addressCountry":"BR"}},"areaServed":{{"@type":"Country","name":"Brasil"}},"openingHoursSpecification":[{{"@type":"OpeningHoursSpecification","dayOfWeek":["Monday","Tuesday","Wednesday","Thursday","Friday"],"opens":"08:00","closes":"18:00"}}],"priceRange":"$$","founder":{{"@type":"Person","name":"Lucas Rangel","url":"https://ai.rangeltech.net"}}}}</script>
</head>
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true">{SIMBOLOS}</svg>
{cabecalho(rota)}
<main>
{corpo}
</main>
{RODAPE}
<script src="/assets/site.js?v=3" defer></script>
</body>
</html>
"""
    destino = RAIZ / (arquivo or (rota.strip("/") + "/index.html" if rota != "/" else "index.html"))
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(html, encoding="utf-8", newline="\n")
    print("gerado", destino.relative_to(RAIZ))


def cabeca_pagina(selo, titulo, texto, acoes=""):
    return f"""
<section class="faixa-titulo">
  <div class="caixa">
    <span class="sobretitulo">{selo}</span>
    <h1>{titulo}</h1>
    <p class="lead">{texto}</p>
    {acoes}
  </div>
</section>"""


def chamada_final(titulo="Vamos conversar sobre o próximo passo da sua empresa?", texto="Nossos especialistas avaliam o cenário e indicam o caminho, seja um produto pronto, um projeto sob medida ou a sustentação do que já existe."):
    return f"""
<section class="secao secao-escura">
  <div class="caixa chamada">
    <div>
      <h2>{titulo}</h2>
      <p class="sub">{texto}</p>
    </div>
    <div class="acoes">
      <a class="botao botao-primario" href="/contato/">Fale com um especialista {ic("seta")}</a>
      <a class="botao botao-contorno-claro" href="{WA_PROJETO}" target="_blank" rel="noopener">{ic("whats")}WhatsApp comercial</a>
    </div>
  </div>
</section>"""


def tela_luar() -> str:
    conversas = [
        ("Mariana Costa", "WhatsApp", "Quero remarcar para sexta", "ativa"),
        ("@loja.bella", "Instagram", "Vocês entregam em Anápolis?", ""),
        ("Ricardo Alves", "Site", "Preciso da segunda via", ""),
        ("Distribuidora Sol", "WhatsApp", "Pedido 4471 confirmado", ""),
    ]
    itens = "".join(
        f'<li class="{c}"><span class="avatar">{n[0] if n[0] != "@" else n[1]}</span><span><strong>{n}</strong><small>{m}</small></span><em>{canal}</em></li>'
        for n, canal, m, c in conversas
    )
    return f"""
<div class="mock-luar" role="img" aria-label="Tela de atendimento do LUAR com conversas de vários canais e o agente de IA respondendo">
  <div class="mock-barra"><span></span><span></span><span></span><b>LUAR · Atendimento</b></div>
  <div class="mock-corpo">
    <ul class="mock-lista">{itens}</ul>
    <div class="mock-chat">
      <div class="msg cliente">Oi, quero remarcar meu horário de quarta para sexta, pode ser?</div>
      <div class="msg agente"><span class="quem">{ic("brilho", "icone icone-p")} Agente LUAR</span>Claro, Mariana. Sexta tenho 9h, 14h e 16h30. Qual fica melhor para você?</div>
      <div class="msg cliente">14h</div>
      <div class="msg agente"><span class="quem">{ic("brilho", "icone icone-p")} Agente LUAR</span>Pronto: sexta às 14h confirmado. Te mando um lembrete na véspera.</div>
      <div class="mock-acao">{ic("check", "icone icone-p")} Agenda atualizada · lembrete programado</div>
    </div>
  </div>
</div>"""


def navegador(img, alt, url):
    return f"""
<div class="navegador">
  <div class="navegador-barra"><span></span><span></span><span></span><em>{url}</em></div>
  <img src="{img}" alt="{alt}" loading="lazy" width="1200" height="758">
</div>"""


# --------------------------------------------------------------- HOME
NUMEROS = [
    ("20+", "anos de experiência da liderança em tecnologia"),
    ("50+", "empresas atendidas em projetos e consultoria"),
    ("2", "plataformas próprias de gestão e atendimento"),
    ("24/7", "monitoramento dos ambientes em produção"),
]

SERVICOS = [
    ("codigo", "Desenvolvimento de software", "Sistemas web, aplicativos e plataformas construídos sobre o processo da sua empresa, com arquitetura pensada para crescer.", "/servicos/#desenvolvimento"),
    ("dados", "Dados e inteligência artificial", "Engenharia de dados, data lakes, BI e agentes de IA que trabalham sobre a informação do seu negócio.", "/servicos/#dados"),
    ("plug", "Integrações e APIs", "Conectamos ERPs, bancos, marketplaces, meios de pagamento e órgãos fiscais em fluxos confiáveis.", "/servicos/#integracoes"),
    ("headset", "Sustentação e suporte", "Operação contínua, correções, evolução e atendimento com acordo de nível de serviço.", "/servicos/#suporte"),
]

SEGMENTOS = [
    ("loja", "Varejo e supermercados"),
    ("talher", "Alimentação e food service"),
    ("chave", "Serviços e oficinas"),
    ("caminhao", "Distribuição e atacado"),
    ("educacao", "Educação e setor público"),
    ("saude", "Saúde e bem-estar"),
]

DIFERENCIAIS = [
    ("escudo", "Segurança e LGPD", "Dados criptografados, acesso por perfil, trilha de auditoria e tratamento de dados pessoais conforme a LGPD."),
    ("pulso", "Operação monitorada", "Ambientes com monitoramento contínuo, alertas e backups diários verificados por restauração."),
    ("brilho", "IA aplicada ao negócio", "Agentes de IA que executam tarefas reais: cadastram, conciliam, atendem e geram relatórios."),
    ("camadas", "Produto e projeto no mesmo time", "O que aprendemos operando nossas plataformas chega aos projetos dos clientes, e vice-versa."),
]

home = f"""
<section class="heroi">
  <div class="caixa heroi-grade">
    <div>
      <span class="sobretitulo sobretitulo-claro">Software house · Consultoria · Suporte</span>
      <h1>Tecnologia que coloca a sua empresa <em>um passo à frente.</em></h1>
      <p class="lead">A Rangel Tech desenvolve plataformas de gestão e atendimento com inteligência artificial, entrega projetos de software sob medida e sustenta a operação de empresas em todo o Brasil.</p>
      <div class="acoes">
        <a class="botao botao-primario" href="/contato/">Fale com um especialista {ic("seta")}</a>
        <a class="botao botao-contorno-claro" href="/solucoes/">Conheça as soluções</a>
      </div>
    </div>
    <div class="heroi-visual">
      {navegador("/img/gesthor-tela.webp", "Página do Gesthor, sistema de gestão com IA da Rangel Tech", "gesthor.rangeltech.net")}
    </div>
  </div>
</section>

<section class="faixa-numeros">
  <div class="caixa numeros">
    {"".join(f'<div><strong>{n}</strong><span>{t}</span></div>' for n, t in NUMEROS)}
  </div>
</section>

<section class="secao">
  <div class="caixa">
    <div class="cabeca-secao">
      <span class="sobretitulo">Soluções</span>
      <h2>Plataformas próprias, prontas para operar.</h2>
      <p class="sub">Produtos desenvolvidos e mantidos pela Rangel Tech, com inteligência artificial integrada e suporte próprio.</p>
    </div>
    <div class="produtos">
      <article class="produto surge">
        <div class="produto-texto">
          <span class="etiqueta">Gestão empresarial com IA</span>
          <h3>Gesthor</h3>
          <p class="frase">Você não precisa de mais um sistema. Precisa de um sócio.</p>
          <ul class="lista-check">
            <li>{ic("check", "icone icone-p")}Vendas, caixa e nota fiscal</li>
            <li>{ic("check", "icone icone-p")}Estoque, compras e financeiro</li>
            <li>{ic("check", "icone icone-p")}Conciliação bancária e Pix</li>
            <li>{ic("check", "icone icone-p")}Sócio de IA que executa tarefas</li>
          </ul>
          <div class="acoes"><a class="botao botao-escuro" href="/solucoes/#gesthor">Conheça o Gesthor {ic("seta")}</a><a class="link" href="https://gesthor.rangeltech.net" target="_blank" rel="noopener">Site do produto {ic("externo", "icone icone-p")}</a></div>
        </div>
        <div class="produto-visual"><img src="/img/gesthor-socio.webp" alt="O Sócio, a IA do Gesthor, cadastrando uma planilha de clientes" loading="lazy" width="646" height="512"></div>
      </article>
      <article class="produto produto-invertido surge">
        <div class="produto-texto">
          <span class="etiqueta">Atendimento e operação com IA</span> <span class="etiqueta etiqueta-escura">Lançamento em breve</span>
          <h3>LUAR</h3>
          <p class="frase">Atendimento multicanal e um agente de IA que trabalha pela sua equipe.</p>
          <ul class="lista-check">
            <li>{ic("check", "icone icone-p")}WhatsApp, Instagram e site numa só caixa</li>
            <li>{ic("check", "icone icone-p")}Agente que responde, agenda e registra</li>
            <li>{ic("check", "icone icone-p")}Sites, sistemas e relatórios sob pedido</li>
            <li>{ic("check", "icone icone-p")}Espaço de trabalho isolado por empresa</li>
          </ul>
          <div class="acoes"><a class="botao botao-escuro" href="/solucoes/#luar">Conheça o LUAR {ic("seta")}</a><a class="link" href="https://luar.rangeltech.net" target="_blank" rel="noopener">Site do produto {ic("externo", "icone icone-p")}</a></div>
        </div>
        <div class="produto-visual">{tela_luar()}</div>
      </article>
    </div>
  </div>
</section>

<section class="secao secao-cinza">
  <div class="caixa">
    <div class="cabeca-secao">
      <span class="sobretitulo">Serviços</span>
      <h2>Do diagnóstico à operação contínua.</h2>
      <p class="sub">Times de engenharia, dados e suporte que assumem o ciclo completo do seu software.</p>
    </div>
    <div class="grade grade-4">
      {"".join(f'<a class="cartao cartao-link surge" href="{h}"><span class="icone-caixa">{ic(i)}</span><h3>{t}</h3><p>{d}</p><span class="link">Saiba mais {ic("seta", "icone icone-p")}</span></a>' for i, t, d, h in SERVICOS)}
    </div>
  </div>
</section>

<section class="secao">
  <div class="caixa">
    <div class="cabeca-secao cabeca-linha">
      <div>
        <span class="sobretitulo">Segmentos</span>
        <h2>Experiência em quem move a economia.</h2>
      </div>
      <a class="link" href="/segmentos/">Ver todos os segmentos {ic("seta", "icone icone-p")}</a>
    </div>
    <div class="grade grade-3 segmentos">
      {"".join(f'<a class="segmento surge" href="/segmentos/">{ic(i)}<span>{t}</span>{ic("seta", "icone icone-p seta-seg")}</a>' for i, t in SEGMENTOS)}
    </div>
  </div>
</section>

<section class="secao secao-cinza">
  <div class="caixa">
    <div class="cabeca-secao">
      <span class="sobretitulo">Por que a Rangel Tech</span>
      <h2>Tecnologia de ponta com a solidez que a sua operação exige.</h2>
    </div>
    <div class="grade grade-4">
      {"".join(f'<div class="diferencial surge"><span class="icone-caixa">{ic(i)}</span><h3>{t}</h3><p>{d}</p></div>' for i, t, d in DIFERENCIAIS)}
    </div>
  </div>
</section>

<section class="secao">
  <div class="caixa">
    <div class="cabeca-secao">
      <span class="sobretitulo">Metodologia</span>
      <h2>Previsibilidade em cada etapa do projeto.</h2>
    </div>
    <ol class="etapas">
      <li class="surge"><span>01</span><h3>Diagnóstico</h3><p>Levantamento de processos, sistemas e dados existentes, com mapa de riscos e oportunidades.</p></li>
      <li class="surge"><span>02</span><h3>Proposta técnica</h3><p>Escopo, arquitetura, cronograma e investimento formalizados antes do início.</p></li>
      <li class="surge"><span>03</span><h3>Entrega iterativa</h3><p>Ciclos curtos com validação do cliente, homologação e implantação assistida.</p></li>
      <li class="surge"><span>04</span><h3>Sustentação</h3><p>Monitoramento, suporte e evolução contínua com indicadores de serviço.</p></li>
    </ol>
  </div>
</section>
{chamada_final()}
"""

# --------------------------------------------------------------- SOLUÇÕES
solucoes = cabeca_pagina(
    "Soluções",
    "Plataformas Rangel Tech",
    "Produtos completos, em nuvem, com inteligência artificial integrada e suporte da própria Rangel Tech.",
) + f"""
<section class="secao" id="gesthor">
  <div class="caixa solucao">
    <div>
      <span class="etiqueta">Gestão empresarial com IA</span>
      <h2>Gesthor</h2>
      <p class="sub">Sistema de gestão completo para pequenas e médias empresas, com um sócio de inteligência artificial que executa o trabalho do dia a dia: cadastra a partir de planilhas e fotos, lança notas, cobra clientes e sugere compras.</p>
      <div class="grade grade-2 recursos">
        <div>{ic("check", "icone icone-p")}<span><b>Vendas e caixa</b> PDV, comandas, delivery e autoatendimento</span></div>
        <div>{ic("check", "icone icone-p")}<span><b>Fiscal</b> NF-e, NFC-e e NFS-e</span></div>
        <div>{ic("check", "icone icone-p")}<span><b>Estoque e compras</b> entrada por XML e foto da nota</span></div>
        <div>{ic("check", "icone icone-p")}<span><b>Financeiro</b> contas, Pix, boleto e conciliação bancária</span></div>
        <div>{ic("check", "icone icone-p")}<span><b>Canais</b> iFood, WhatsApp e loja on-line</span></div>
        <div>{ic("check", "icone icone-p")}<span><b>Operação offline</b> continua vendendo sem internet</span></div>
      </div>
      <div class="acoes"><a class="botao botao-primario" href="https://gesthor.rangeltech.net" target="_blank" rel="noopener">Acessar o site do Gesthor {ic("externo")}</a><a class="botao botao-contorno" href="/contato/">Falar com um consultor</a></div>
    </div>
    <div>{navegador("/img/gesthor-tela.webp", "Página do Gesthor", "gesthor.rangeltech.net")}</div>
  </div>
</section>
<section class="secao secao-cinza" id="luar">
  <div class="caixa solucao solucao-invertida">
    <div>
      <span class="etiqueta">Atendimento e operação com IA</span> <span class="etiqueta etiqueta-escura">Lançamento em breve</span>
      <h2>LUAR</h2>
      <p class="sub">Plataforma de atendimento multicanal com agentes de IA. Sua equipe atende WhatsApp, Instagram e site num só lugar, e o agente responde, agenda, registra e ainda cria sites, sistemas e relatórios sob pedido, num espaço de trabalho exclusivo da empresa.</p>
      <div class="grade grade-2 recursos">
        <div>{ic("check", "icone icone-p")}<span><b>Caixa unificada</b> todos os canais e atendentes</span></div>
        <div>{ic("check", "icone icone-p")}<span><b>Agente de IA</b> com a base de conhecimento da empresa</span></div>
        <div>{ic("check", "icone icone-p")}<span><b>Automação</b> agendas, pedidos e cobranças</span></div>
        <div>{ic("check", "icone icone-p")}<span><b>Espaço de trabalho</b> isolado e seguro por empresa</span></div>
      </div>
      <div class="acoes"><a class="botao botao-primario" href="https://luar.rangeltech.net" target="_blank" rel="noopener">Acessar o site do LUAR {ic("externo")}</a><a class="botao botao-contorno" href="/contato/">Entrar na lista de espera</a></div>
    </div>
    <div>{tela_luar()}</div>
  </div>
</section>
<section class="secao">
  <div class="caixa faixa-sob-medida">
    <div>
      <span class="sobretitulo">Sob medida</span>
      <h2>Precisa de algo que não existe no mercado?</h2>
      <p class="sub">Desenvolvemos plataformas exclusivas sobre a mesma base tecnológica dos nossos produtos: segura, monitorada e pronta para IA.</p>
    </div>
    <a class="botao botao-escuro" href="/servicos/#desenvolvimento">Conheça os serviços {ic("seta")}</a>
  </div>
</section>
{chamada_final()}
"""

# --------------------------------------------------------------- SERVIÇOS
SERV_DET = [
    ("desenvolvimento", "codigo", "Desenvolvimento de software", "Sistemas web, aplicativos Android e desktop, portais e plataformas SaaS. Arquitetura moderna, código versionado, testes automatizados e implantação contínua.",
     ["Levantamento de requisitos e prototipação", "Aplicações web, mobile e desktop", "Plataformas multiempresa (SaaS)", "Testes automatizados e esteira de entrega"]),
    ("dados", "dados", "Dados e inteligência artificial", "Da coleta ao indicador na tela do gestor. Estruturamos data lakes, pipelines, painéis de BI e agentes de IA que trabalham sobre os dados do negócio.",
     ["Engenharia de dados e data lakes", "Painéis e indicadores (BI)", "Agentes de IA e automação de processos", "Modelos de score, previsão e classificação"]),
    ("integracoes", "plug", "Integrações e APIs", "Fazemos sistemas diferentes conversarem com segurança: ERPs, bancos, marketplaces, plataformas de pagamento, Receita e Sefaz.",
     ["APIs REST e webhooks", "Bancos, Pix e boletos", "Marketplaces e delivery", "Documentos fiscais eletrônicos"]),
    ("suporte", "headset", "Sustentação e suporte", "Assumimos a operação do software, nosso ou de terceiros, com atendimento, correções, atualizações e evolução planejada.",
     ["Atendimento por WhatsApp e e-mail", "Acordo de nível de serviço (SLA)", "Correções e atualizações de segurança", "Roadmap de evolução"]),
    ("infra", "nuvem", "Infraestrutura e cloud", "Ambientes em nuvem e servidores dedicados com observabilidade, backups verificados e recuperação de desastres.",
     ["Provisionamento como código", "Monitoramento, logs e alertas", "Backups diários com teste de restauração", "Segurança, certificados e controle de acesso"]),
]
servicos = cabeca_pagina(
    "Serviços",
    "Engenharia, dados e operação em um único parceiro.",
    "Projetos conduzidos por especialistas da Rangel Tech, do diagnóstico à sustentação, com escopo, prazo e investimento definidos.",
) + "".join(
    f"""
<section class="secao{' secao-cinza' if k % 2 else ''}" id="{ancora}">
  <div class="caixa servico">
    <div><span class="icone-caixa icone-grande">{ic(i)}</span></div>
    <div>
      <h2>{t}</h2>
      <p class="sub">{d}</p>
      <ul class="lista-check lista-2">{''.join(f'<li>{ic("check", "icone icone-p")}{x}</li>' for x in itens)}</ul>
    </div>
  </div>
</section>"""
    for k, (ancora, i, t, d, itens) in enumerate(SERV_DET)
) + chamada_final()

# --------------------------------------------------------------- SEGMENTOS
SEG_DET = [
    ("loja", "Varejo e supermercados", "Frente de caixa, emissão fiscal, estoque com giro e validade, compras e financeiro integrados."),
    ("talher", "Alimentação e food service", "Comandas, mesas com QR, cozinha, delivery próprio e iFood na mesma operação."),
    ("chave", "Serviços e oficinas", "Ordens de serviço, agenda, orçamentos, peças e emissão de NFS-e."),
    ("caminhao", "Distribuição e atacado", "Pedidos de representantes, tabela de preços, crédito do cliente e roteirização."),
    ("educacao", "Educação e setor público", "Engenharia de dados educacionais, indicadores, painéis e dados abertos."),
    ("saude", "Saúde e bem-estar", "Agendamento, atendimento multicanal, lembretes e acompanhamento de pacientes."),
]
segmentos = cabeca_pagina(
    "Segmentos",
    "Soluções desenhadas para a realidade de cada setor.",
    "Nossos produtos e projetos atendem diferentes segmentos. Cada um tem processos, obrigações e indicadores próprios, e nós partimos deles.",
) + f"""
<section class="secao">
  <div class="caixa grade grade-3">
    {"".join(f'<div class="cartao surge"><span class="icone-caixa">{ic(i)}</span><h3>{t}</h3><p>{d}</p></div>' for i, t, d in SEG_DET)}
  </div>
</section>
{chamada_final("Seu segmento não está na lista?", "Converse com um especialista. Avaliamos o processo e indicamos se um produto atende ou se o caminho é sob medida.")}
"""

# --------------------------------------------------------------- EMPRESA
empresa = cabeca_pagina(
    "A empresa",
    "Rangel Tech: software, dados e inteligência artificial.",
    "Com sede em Trindade, na região metropolitana de Goiânia, e atuação nacional, a Rangel Tech une produtos próprios, consultoria e sustentação para entregar tecnologia que funciona na rotina das empresas.",
) + f"""
<section class="secao">
  <div class="caixa grade grade-3">
    <div class="cartao surge"><span class="icone-caixa">{ic("alvo")}</span><h3>Missão</h3><p>Levar às empresas brasileiras tecnologia de nível corporativo, com inteligência artificial aplicada e custo compatível com a sua realidade.</p></div>
    <div class="cartao surge"><span class="icone-caixa">{ic("olho")}</span><h3>Visão</h3><p>Ser referência nacional em plataformas de gestão e atendimento com IA para pequenas e médias empresas.</p></div>
    <div class="cartao surge"><span class="icone-caixa">{ic("pessoas")}</span><h3>Valores</h3><p>Transparência, segurança da informação, compromisso com o resultado do cliente e melhoria contínua.</p></div>
  </div>
</section>

<section class="faixa-numeros faixa-numeros-clara">
  <div class="caixa numeros">
    {"".join(f'<div><strong>{n}</strong><span>{t}</span></div>' for n, t in NUMEROS)}
  </div>
</section>

<section class="secao" id="lideranca">
  <div class="caixa">
    <div class="cabeca-secao">
      <span class="sobretitulo">Liderança</span>
      <h2>Quem conduz a Rangel Tech.</h2>
    </div>
    <div class="lider surge">
      <img src="/img/lucas.webp" alt="Lucas Rangel, fundador e CEO da Rangel Tech" width="900" height="1350" loading="lazy">
      <div>
        <span class="etiqueta">Fundador e CEO</span>
        <h3>Lucas Rangel</h3>
        <p>Com 20 anos de carreira em tecnologia, 12 deles dedicados à inteligência artificial, Lucas liderou projetos de engenharia de dados, plataformas de IA e sistemas de gestão para empresas de diferentes portes e setores.</p>
        <p>Na Rangel Tech, responde pela estratégia, pela arquitetura das plataformas e pelo relacionamento com os clientes. Também conduz um programa de mentoria individual em inteligência artificial para profissionais e empresários.</p>
        <div class="acoes"><a class="botao botao-escuro" href="https://ai.rangeltech.net" target="_blank" rel="noopener">Mentoria com Lucas Rangel {ic("externo")}</a></div>
      </div>
    </div>
  </div>
</section>

<section class="secao secao-cinza">
  <div class="caixa grade grade-2">
    <div class="cartao">
      <span class="icone-caixa">{ic("predio")}</span>
      <h3>Dados institucionais</h3>
      <dl class="dados">
        <dt>Razão social</dt><dd>RANGEL TECHNOLOGIA E INFORMACAO LTDA</dd>
        <dt>CNPJ</dt><dd>65.505.647/0001-10</dd>
        <dt>Atividade principal</dt><dd>Desenvolvimento e licenciamento de programas de computador</dd>
      </dl>
    </div>
    <div class="cartao">
      <span class="icone-caixa">{ic("local")}</span>
      <h3>Sede</h3>
      <dl class="dados">
        <dt>Endereço</dt><dd>Rua Jezuíno Francisco dos Santos, Qd. 05, Lt. 35, Setor Morada do Lago</dd>
        <dt>Cidade</dt><dd>Trindade/GO, CEP 75.393-348</dd>
        <dt>Atendimento</dt><dd>Segunda a sexta, das 8h às 18h</dd>
      </dl>
    </div>
  </div>
</section>
{chamada_final()}
"""

# --------------------------------------------------------------- CONTATO
contato = cabeca_pagina(
    "Contato",
    "Fale com um especialista.",
    "Conte o desafio da sua empresa. Um especialista da Rangel Tech retorna em até um dia útil.",
) + f"""
<section class="secao">
  <div class="caixa contato-grade">
    <form class="formulario" id="form-contato" novalidate>
      <div class="campos">
        <label>Nome<input name="nome" required autocomplete="name"></label>
        <label>Empresa<input name="empresa" autocomplete="organization"></label>
        <label>E-mail corporativo<input name="email" type="email" required autocomplete="email"></label>
        <label>Telefone<input name="telefone" type="tel" autocomplete="tel"></label>
        <label class="largo">Interesse
          <select name="interesse">
            <option>Gesthor (gestão com IA)</option>
            <option>LUAR (atendimento com IA)</option>
            <option>Projeto de software sob medida</option>
            <option>Dados e inteligência artificial</option>
            <option>Integrações e APIs</option>
            <option>Sustentação e suporte</option>
            <option>Outro assunto</option>
          </select>
        </label>
        <label class="largo">Mensagem<textarea name="mensagem" rows="5" required></textarea></label>
      </div>
      <p class="ajuda">Ao enviar, abrimos o WhatsApp comercial com a sua mensagem pronta. Tratamos seus dados conforme a nossa <a href="/privacidade/">política de privacidade</a>.</p>
      <p class="erro" id="erro-form" hidden>Preencha nome, e-mail e mensagem.</p>
      <button class="botao botao-primario" type="submit">Enviar mensagem {ic("seta")}</button>
    </form>
    <aside class="canais">
      <a class="canal" href="{WA_PROJETO}" target="_blank" rel="noopener"><span class="icone-caixa">{ic("whats")}</span><span><b>Comercial</b>+55 62 99967-1998</span></a>
      <a class="canal" href="mailto:{EMAIL}"><span class="icone-caixa">{ic("email")}</span><span><b>E-mail</b>{EMAIL}</span></a>
      <a class="canal" href="{WA_SUPORTE}" target="_blank" rel="noopener"><span class="icone-caixa">{ic("headset")}</span><span><b>Suporte ao cliente</b>Segunda a sexta, 8h às 18h</span></a>
      <div class="canal"><span class="icone-caixa">{ic("local")}</span><span><b>Sede</b>Rua Jezuíno Francisco dos Santos, Qd. 05, Lt. 35, Setor Morada do Lago, Trindade/GO</span></div>
    </aside>
  </div>
</section>
"""

# --------------------------------------------------------------- PRIVACIDADE
privacidade = cabeca_pagina(
    "Privacidade e LGPD",
    "Política de privacidade",
    "Como a Rangel Tech trata dados pessoais, em conformidade com a Lei Geral de Proteção de Dados (Lei 13.709/2018).",
) + f"""
<section class="secao">
  <div class="caixa texto-legal">
    <h2>1. Controladora</h2>
    <p>RANGEL TECHNOLOGIA E INFORMACAO LTDA, CNPJ 65.505.647/0001-10, com sede na Rua Jezuíno Francisco dos Santos, Qd. 05, Lt. 35, Setor Morada do Lago, Trindade/GO, CEP 75.393-348.</p>
    <h2>2. Dados coletados neste site</h2>
    <p>Este site não usa cookies de rastreamento nem ferramentas de publicidade. Os dados informados no formulário de contato (nome, empresa, e-mail, telefone e mensagem) são enviados por você ao nosso WhatsApp comercial e usados somente para responder ao seu contato.</p>
    <h2>3. Dados tratados nas plataformas</h2>
    <p>Nas plataformas Gesthor e LUAR, a Rangel Tech atua como operadora dos dados que os clientes inserem. O tratamento segue o contrato e os termos de uso de cada produto, com criptografia, controle de acesso por perfil e backups protegidos.</p>
    <h2>4. Compartilhamento</h2>
    <p>Não vendemos nem cedemos dados pessoais. O compartilhamento ocorre apenas com fornecedores necessários à prestação do serviço (hospedagem, e-mail, meios de pagamento) ou por obrigação legal.</p>
    <h2>5. Direitos do titular</h2>
    <p>Você pode pedir confirmação, acesso, correção, anonimização, portabilidade ou exclusão dos seus dados pelo e-mail <a href="mailto:{EMAIL}">{EMAIL}</a>. Respondemos em até 15 dias.</p>
    <h2>6. Atualizações</h2>
    <p>Esta política pode ser atualizada. A versão vigente é sempre a publicada nesta página. Última atualização: dezembro de 2026.</p>
  </div>
</section>
"""

erro404 = cabeca_pagina(
    "Erro 404",
    "Página não encontrada.",
    "O endereço pode ter mudado ou não existe mais.",
    f'<div class="acoes"><a class="botao botao-primario" href="/">Voltar ao início</a><a class="botao botao-contorno" href="/contato/">Fale conosco</a></div>',
)

if __name__ == "__main__":
    D = "Rangel Tech: software house, consultoria e suporte. Plataformas de gestão e atendimento com IA (Gesthor e LUAR), desenvolvimento sob medida, dados e sustentação."
    pagina("/", "Rangel Tech | Software, dados e inteligência artificial", D, home)
    pagina("/solucoes/", "Soluções | Rangel Tech", "Gesthor, gestão empresarial com IA, e LUAR, atendimento multicanal com agentes de IA.", solucoes)
    pagina("/servicos/", "Serviços | Rangel Tech", "Desenvolvimento de software, dados e IA, integrações, sustentação e infraestrutura.", servicos)
    pagina("/segmentos/", "Segmentos | Rangel Tech", "Soluções para varejo, alimentação, serviços, distribuição, educação e saúde.", segmentos)
    pagina("/empresa/", "A empresa | Rangel Tech", "Missão, valores, liderança e dados institucionais da Rangel Tech.", empresa)
    pagina("/contato/", "Contato | Rangel Tech", "Fale com um especialista da Rangel Tech.", contato)
    pagina("/privacidade/", "Privacidade e LGPD | Rangel Tech", "Política de privacidade da Rangel Tech.", privacidade)
    (RAIZ / "sobre").mkdir(exist_ok=True)
    (RAIZ / "sobre" / "index.html").write_text('<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>Rangel Tech</title><link rel="canonical" href="https://rangeltech.net/empresa/"><meta http-equiv="refresh" content="0; url=/empresa/"></head><body><a href="/empresa/">A empresa</a></body></html>', encoding="utf-8")
    pagina("/404", "Página não encontrada | Rangel Tech", "Página não encontrada.", erro404, arquivo="404.html")
    ROTAS = ["/", "/solucoes/", "/servicos/", "/segmentos/", "/empresa/", "/contato/", "/privacidade/"]
    hoje = __import__("datetime").date.today().isoformat()
    itens = "".join(f"<url><loc>https://rangeltech.net{r}</loc><lastmod>{hoje}</lastmod><priority>{'1.0' if r == '/' else '0.8'}</priority></url>" for r in ROTAS)
    (RAIZ / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + itens + '</urlset>\n', encoding="utf-8", newline="\n")
    (RAIZ / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: https://rangeltech.net/sitemap.xml\n", encoding="utf-8", newline="\n")
    print("gerado sitemap.xml e robots.txt")
