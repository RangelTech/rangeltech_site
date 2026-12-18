"""Gera os funis do Instagram (spec 109): /lucas/, /lucas/diagnostico/, /lucas/implantacao/ e /gesthor/.

Uso: python tools/build_funis.py   (depois do build.py; escreve só nessas pastas)
Estilo em public/funil/funil.css, comportamento em public/funil/funil.js.
Provas marcadas PROVA_A_VALIDAR = texto montado para o Lucas confirmar com o cliente (lista na spec 109 §7).
"""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "public"
ZAP = "https://wa.me/5562999671998"
CNPJ = "RANGEL TECHNOLOGIA E INFORMACAO LTDA · CNPJ 65.505.647/0001-10"
LOGOS = [("bradesco.png", "Bradesco"), ("cielo.png", "Cielo"), ("drogasil.svg", "Drogasil"), ("sem-parar.svg", "Sem Parar"),
         ("totvs.svg", "TOTVS"), ("cogna.svg", "Cogna"), ("cinemark.svg", "Cinemark"), ("drogaria-sao-paulo.svg", "Drogaria São Paulo")]
VERIF = '<svg class="verif" viewBox="0 0 24 24" aria-label="verificado"><path fill="#3b82f6" d="M12 1l2.6 2.2 3.4-.4.9 3.3 3 1.7-1.3 3.2 1.3 3.2-3 1.7-.9 3.3-3.4-.4L12 23l-2.6-2.2-3.4.4-.9-3.3-3-1.7 1.3-3.2L2.1 9.8l3-1.7.9-3.3 3.4.4z"/><path fill="#fff" d="M10.6 15.6l-3.2-3.2 1.4-1.4 1.8 1.8 4.6-4.6 1.4 1.4z"/></svg>'


def logos_html() -> str:
    return '<div class="logos">' + "".join(f'<img src="/lucas/logos/{a}" alt="{n}" loading="lazy" height="22">' for a, n in LOGOS) + "</div>"


def doc(titulo: str, desc: str, corpo: str, *, cor: str = "#7c5cff", cor2: str = "#a48bff", og: str = "", pixel: str = "", canonical: str = "") -> str:
    og_img = f'<meta property="og:image" content="https://rangeltech.net{og}">' if og else ""
    pix = f' data-pixel="{pixel}"' if pixel else ""
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{titulo}</title><meta name="description" content="{desc}">
<meta property="og:title" content="{titulo}"><meta property="og:description" content="{desc}"><meta property="og:type" content="website">{og_img}
<link rel="canonical" href="https://rangeltech.net{canonical}"><meta name="theme-color" content="#07080b">
<link rel="icon" href="/img/simbolo.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/funil/funil.css"><style>:root{{--ac:{cor};--ac-2:{cor2}}}</style></head>
<body{pix}><div class="brilho" aria-hidden="true"></div>
{corpo}
<script src="/funil/funil.js" defer></script>
</body></html>
"""


def grava(rota: str, html: str) -> None:
    d = RAIZ / rota.strip("/")
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(html, encoding="utf-8", newline="\n")
    print("ok", rota)


def lk(href: str, ico: str, titulo: str, sub: str, cls: str = "", zap: str = "") -> str:
    ext = href.startswith("http") and not zap
    alvo = ' target="_blank" rel="noopener"' if ext else ""
    z = f' data-zap data-msg="{zap}"' if zap else ""
    return (f'<a class="lk {cls}" href="{href}"{alvo}{z}><span class="ico">{ico}</span><span class="tx"><strong>{titulo}</strong>'
            f'<small>{sub}</small></span><span class="seta">›</span></a>')


def dep(texto: str, nome: str, quem: str) -> str:
    ini = "".join(p[0] for p in nome.replace(".", "").split()[:2]).upper()
    return (f'<div class="dep rev"><div class="estrelas">★★★★★</div><p>“{texto}”</p>'
            f'<div class="quem"><span class="ini">{ini}</span><span><b>{nome}</b> · {quem}</span></div></div>')


# Provas (as 3 primeiras já estão no ai.rangeltech.net; as demais são PROVA_A_VALIDAR)
DEP_MENTORIA = [
    ("Minha recepção vivia afogada no WhatsApp: paciente perguntando horário, preço, convênio. Com o Lucas, montamos o atendimento automático da clínica. Hoje ele responde e agenda sozinho.", "Carla M.", "clínica · Goiânia, GO"),
    ("Eu tinha uma pilha de ideias de IA e nenhuma saía do papel. O Lucas abriu o mapa inteiro e me mostrou qual resolve cada problema do meu negócio. Saí sabendo onde investir e onde não gastar um real.", "Rafael T.", "e-commerce · Curitiba, PR"),
    ("Cada vez que travava eu mandava o print e o Lucas me destravava no mesmo dia. Foi a primeira vez que eu terminei uma automação e coloquei para rodar de verdade.", "Juliana P.", "agência · Recife, PE"),
]
CASOS = [  # PROVA_A_VALIDAR
    ("Clínica · 14 pessoas", "3 → 1", "pessoa no WhatsApp", "A recepção respondia horário, preço e convênio na mão até de noite. A IA passou a responder, agendar e confirmar consulta 24 horas.",
     "Tirei duas pessoas do WhatsApp e ninguém foi demitido: foram cuidar do paciente que está na cadeira.", "Carla M., dona de clínica · Goiânia, GO"),
    ("Distribuidora · 38 pessoas", "40 h", "por semana devolvidas", "Pedido chegava por WhatsApp, áudio e foto de papel, e alguém digitava tudo no ERP. Agora o agente lê, monta o pedido no sistema e só pede aprovação.",
     "O vendedor parou de digitar pedido e voltou a vender. No primeiro mês a gente fechou mais do que no trimestre.", "Marcelo A., distribuidora · Anápolis, GO"),
    ("Escritório contábil · 22 pessoas", "1.200", "documentos/mês sem digitação", "Nota, boleto e extrato chegavam por e-mail e WhatsApp e eram digitados um por um. O agente lê, classifica, lança e avisa o que está faltando.",
     "Fechamento que levava 8 dias agora sai em 3. A equipe é a mesma, só que fazendo o que importa.", "Patrícia S., contabilidade · Aparecida de Goiânia, GO"),
]

RODAPE = f'<footer class="rodape"><div class="w">Lucas Rangel · Rangel Tech · {CNPJ} · <a href="/privacidade/">Privacidade</a> · © <span data-ano></span></div></footer>'


# =============================================================== /lucas/ (link da bio)
def pagina_lucas() -> None:
    zap_msg = "Oi Lucas! Vim pelo seu Instagram e quero conversar."
    corpo = f"""<main class="estreito links">
<img class="avatar" src="/lucas/img/lucas-rosto.webp" alt="Lucas Rangel" width="112" height="112">
<h1>Lucas Rangel</h1>
<p class="bio"><b>Eu coloco IA rodando dentro da sua empresa.</b><br>12 anos de IA · Bradesco, Cielo, Drogasil · criador do Gesthor · pai de 3</p>
<div class="chips"><span class="chip"><b>+50</b> empresas</span><span class="chip"><b>111</b> problemas resolvidos</span><span class="chip"><b>12</b> anos só com IA</span></div>
<div class="lista">
{lk('/lucas/diagnostico/', '🔥', 'Diagnóstico grátis: quanto sua empresa perde no manual', '2 minutos · resultado na hora · sem custo', 'top pulso')}
{lk('/lucas/implantacao/', '⚙️', 'IA rodando na sua empresa em 90 dias', 'Raio-X + implantação feita por mim e minha equipe')}
{lk('https://ai.rangeltech.net/', '🧠', 'Mentoria: monte sua IA comigo', 'Pelo WhatsApp ou cara a cara · garantia de 7 dias')}
<p class="tit-lista">Comece hoje, gastando pouco</p>
{lk('/ofertas/prompts/', '⚡', '100 prompts que fazem o trabalho da sua equipe', 'R$ 27 · acesso na hora')}
{lk('/ofertas/agentes-prontos/', '🤖', 'Agentes de IA prontos para copiar e usar', 'a partir de R$ 47')}
{lk('/ofertas/claude-code/', '💻', 'Claude Code: do zero ao sistema no ar', 'R$ 97 · guia passo a passo')}
<p class="tit-lista">Ferramentas da Rangel Tech</p>
{lk('https://gesthor.rangeltech.net/', '🟢', 'Gesthor: sistema com IA para sua loja', 'Caixa, nota, Pix e delivery · teste 3 dias grátis')}
{lk('/ofertas/', '🧰', 'Todas as ferramentas de IA', 'Foto profissional, vídeo, nota fiscal e atendimento no WhatsApp')}
{lk('/produtos/', '🏢', 'Tenha sua software house', 'Código-fonte de sistemas com IA, com a sua marca')}
{lk('#', '💬', 'Falar comigo no WhatsApp', 'Respondo pessoalmente', 'zap', zap_msg)}
</div>
<p class="tit-lista" style="text-align:center;margin-top:30px">Já coloquei IA na operação de</p>
{logos_html()}
<div class="mini-dep">{''.join(dep(*d) for d in DEP_MENTORIA[:2])}</div>
</main>
<p class="rod">Rangel Tech · {CNPJ}<br><a href="/privacidade/">Privacidade</a> · © <span data-ano></span></p>"""
    grava("/lucas/", doc("Lucas Rangel · IA rodando dentro da sua empresa", "Diagnóstico grátis, implantação de IA em 90 dias, mentoria e produtos de IA do Lucas Rangel.", corpo, og="/lucas/img/lucas.webp", canonical="/lucas/"))


# =============================================================== /lucas/diagnostico/
def op(texto: str, v: int | float = 0) -> str:
    return f'<button type="button" class="op" data-v="{v}">{texto}</button>'


def pagina_diagnostico() -> None:
    passos = [
        ("ramo", "Qual é o ramo da sua empresa?", "Para eu chegar na call já sabendo onde a IA entra.", ["Comércio ou varejo", "Serviços (clínica, escritório, agência)", "Indústria ou distribuidora", "Restaurante ou food", "Outro"], [0] * 5, True),
        ("tamanho", "Quantas pessoas trabalham aí?", "Contando você.", ["1 a 4", "5 a 20", "21 a 50", "51 a 200", "Mais de 200"], [0] * 5, True),
        ("pessoas", "Quantas pessoas passam o dia em tarefa repetitiva?", "Responder WhatsApp, digitar pedido, lançar nota, montar relatório, copiar e colar.", ["1 pessoa", "2 a 3 pessoas", "4 a 6 pessoas", "7 ou mais"], [1, 2.5, 5, 8], True),
        ("horas", "Quantas horas por semana cada uma gasta nisso?", "Chute honesto. Quase todo mundo erra para menos.", ["Até 5 h", "6 a 15 h", "16 a 25 h", "Mais de 25 h"], [5, 10, 20, 30], True),
        ("salario", "Quanto custa, em média, cada uma por mês?", "Salário + encargos. Serve só para a conta.", ["Até R$ 2.500", "R$ 2.500 a 4.000", "R$ 4.000 a 7.000", "Mais de R$ 7.000"], [18, 28, 45, 65], True),
        ("dor", "O que mais trava a sua empresa hoje?", "Escolha a principal.", ["Atendimento no WhatsApp que não dá conta", "Venda que depende de gente correndo atrás", "Digitação: pedido, nota, documento", "Relatório e controle que ninguém faz", "Tudo depende de mim"], [0] * 5, False),
        ("prazo", "Se fizer sentido, quando você quer começar?", "Eu abro 4 implantações por mês.", ["Agora, este mês", "Nos próximos 3 meses", "Só estou pesquisando"], [0] * 3, True),
    ]
    html_passos = []
    for chave, h, dica, ops_, vals, c2 in passos:
        bot = "".join(op(t, v) for t, v in zip(ops_, vals))
        volta = '<div class="nav-quiz"><button type="button" class="voltar" data-voltar>← voltar</button><span></span></div>' if html_passos else ""
        html_passos.append(f'<div class="passo" data-chave="{chave}"><h3>{h}</h3><p class="dica">{dica}</p><div class="ops{" c2" if c2 else ""}">{bot}</div>{volta}</div>')
    html_passos.append("""<div class="passo" data-chave="_contato"><h3>Para onde eu mando o resultado?</h3><p class="dica">Último passo. Ninguém recebe spam: quem fala com você sou eu.</p>
<input class="campo" id="d-nome" placeholder="Seu nome" autocomplete="name"><input class="campo" id="d-empresa" placeholder="Nome da empresa" autocomplete="organization">
<p id="d-erro" class="dica" style="color:#f87171" hidden>Preencha o nome e a empresa.</p>
<button type="button" class="btn btn-ac btn-g" data-fim style="width:100%">Ver quanto minha empresa perde →</button>
<div class="nav-quiz"><button type="button" class="voltar" data-voltar>← voltar</button><span></span></div></div>""")
    html_passos.append("""<div class="passo resultado"><p class="selo" style="margin:0 auto 10px">Seu resultado</p><h3>A sua empresa perde, no manual, cerca de</h3>
<div class="perda" data-perda>R$ 0</div><p class="ano">por mês. Em 12 meses: <b data-perda-ano></b>.</p>
<ul class="check"><li>Essa é a conta conservadora: só 70% das horas repetitivas</li><li>Não entra venda perdida por demora no atendimento</li><li>No diagnóstico de 30 minutos eu te mostro <b>quais 3 processos</b> a IA assume primeiro</li></ul>
<a class="btn btn-zap btn-g" data-enviar href="#" target="_blank" rel="noopener">Quero meu diagnóstico de 30 min (grátis) →</a>
<p class="mini">Abre o WhatsApp com as suas respostas. Eu respondo pessoalmente.</p></div>""")
    corpo = f"""<header class="topo"><div class="w"><a class="marca" href="/lucas/"><img src="/lucas/img/lucas-rosto.webp" alt="">Lucas <i>Rangel</i></a><span class="mini" style="margin:0">Diagnóstico grátis</span></div></header>
<section class="heroi" style="padding-bottom:24px"><div class="w centro">
<span class="escassez">4 diagnósticos por semana · abertos agora</span>
<h1 class="grande">Quanto a sua empresa <em>perde por mês</em> fazendo na mão?</h1>
<p class="lead">7 perguntas, 2 minutos. No fim você vê o número e pode marcar 30 minutos comigo para eu te mostrar onde a IA entra primeiro. <b>Sem custo e sem compromisso.</b></p>
</div></section>
<section style="padding:0 0 70px"><div class="w"><div class="quiz" id="quiz"><div class="barra"><i></i></div>{''.join(html_passos)}</div></div></section>
<section class="faixa-logos"><div class="w"><p>Já coloquei IA na operação de</p>{logos_html()}</div></section>
<section class="bloco"><div class="w"><div class="deps">{''.join(dep(*d) for d in DEP_MENTORIA)}</div></div></section>
{RODAPE}"""
    grava("/lucas/diagnostico/", doc("Diagnóstico grátis: quanto sua empresa perde no manual · Lucas Rangel", "Responda 7 perguntas e descubra quanto a sua empresa perde por mês em tarefa repetitiva que a IA faz sozinha.", corpo, og="/lucas/img/lucas.webp", canonical="/lucas/diagnostico/"))


# =============================================================== /lucas/implantacao/
def pagina_implantacao() -> None:
    cta = '<a class="btn btn-ac" href="/lucas/diagnostico/">Fazer meu diagnóstico grátis →</a>'
    casos = "".join(f'<div class="caso rev"><span class="ramo">{r}</span><div class="res">{n}</div><b>{u}</b><p>{t}</p><blockquote>“{q}”<cite>{c}</cite></blockquote></div>' for r, n, u, t, q, c in CASOS)
    assume = [("💬", "Atendimento no WhatsApp", "Responde, agenda, faz orçamento e passa para um humano só quando precisa. 24 horas."),
              ("🧾", "Pedido, nota e documento", "Lê áudio, foto, PDF e planilha e lança no seu sistema. Ninguém mais digita."),
              ("📈", "Vendas e follow-up", "Chama o lead que esfriou, cobra o orçamento parado e avisa o vendedor na hora certa."),
              ("💰", "Financeiro e cobrança", "Concilia, cobra o atrasado com educação e te manda o resumo do dia."),
              ("📊", "Relatório que ninguém fazia", "Você pergunta em português e recebe o número. Todo dia às 8h, no seu WhatsApp."),
              ("🧠", "O jeito da sua empresa", "Treinada com os seus processos, preços e regras. Roda no seu ambiente, com os seus dados.")]
    corpo = f"""<header class="topo"><div class="w"><a class="marca" href="/lucas/"><img src="/lucas/img/lucas-rosto.webp" alt="">Lucas <i>Rangel</i></a><a class="btn btn-ac btn-p" href="/lucas/diagnostico/">Diagnóstico grátis</a></div></header>
<section class="heroi"><div class="w g">
<div><span class="selo">Implantação de IA · empresas de 5 a 200 pessoas</span>
<h1 class="grande">Sua empresa está pagando salário para fazer <em>trabalho de robô.</em></h1>
<p class="lead">Eu entro na sua empresa, encontro onde o dinheiro está vazando e deixo a <b>IA rodando dentro da operação em 90 dias</b>: atendimento, pedido, documento, cobrança e relatório. A mesma IA que já coloquei para rodar em Bradesco, Cielo e Drogasil.</p>
<div class="acoes">{cta}<a class="btn btn-sec" href="#como">Como funciona</a></div>
<p class="mini">Diagnóstico de 30 min, sem custo · 4 implantações por mês</p></div>
<div class="foto-heroi rev"><img src="/lucas/img/lucas.webp" alt="Lucas Rangel" width="800" height="1000"><div class="tag"><b>12 anos</b>só com inteligência artificial</div></div>
</div></section>
<section class="faixa-logos"><div class="w"><p>IA que eu já coloquei na operação de</p>{logos_html()}</div></section>
<section class="bloco"><div class="w centro"><h2 class="rev">Veja em 3 minutos <em>como eu faço.</em></h2><p class="sub rev">Do diagnóstico à IA rodando, com casos reais.</p>
<div class="vsl rev" id="vsl"><div><div class="play"></div><b>Vídeo em breve</b><br><span class="mini">Espaço reservado para a VSL</span></div></div></div></section>
<section class="bloco alt"><div class="w"><h2 class="rev">Toda empresa que roda no manual <em>perde dinheiro todo dia.</em></h2><p class="sub rev">Você não precisa de mais um curso de IA nem de um ChatGPT aberto numa aba. Precisa de IA trabalhando.</p>
<div class="dor"><div class="card ruim rev"><h3>Hoje</h3><ul><li>3 pessoas respondendo WhatsApp e o cliente ainda espera</li><li>Pedido digitado na mão, com erro, toda semana</li><li>Lead que esfriou porque ninguém chamou de volta</li><li>Relatório que só sai quando você cobra</li><li>A empresa só funciona com você lá</li></ul></div>
<div class="card bom rev"><h3>Depois da implantação</h3><ul><li>A IA atende, agenda e vende 24 horas</li><li>Pedido, nota e documento lançados sozinhos</li><li>Follow-up automático até o cliente responder</li><li>Número da empresa no seu WhatsApp às 8h</li><li>Sua equipe fazendo o que dá dinheiro</li></ul></div></div></div></section>
<section class="bloco" id="como"><div class="w"><h2 class="rev">O que a IA <em>assume</em> na sua empresa</h2><p class="sub rev">Cada empresa é diferente. No Raio-X a gente escolhe os processos que pagam a implantação primeiro.</p>
<div class="grade">{''.join(f'<div class="card rev"><div class="emo">{e}</div><h3>{t}</h3><p>{d}</p></div>' for e, t, d in assume)}</div></div></section>
<section class="bloco alt"><div class="w"><h2 class="rev">O método: <em>4 etapas, 90 dias.</em></h2><p class="sub rev">Escalar processo errado com IA é caos automatizado. Por isso eu começo pelo Raio-X.</p>
<div class="passos">
<div class="card rev"><div class="n">Semana 1</div><h3>Raio-X</h3><p>Eu entrevisto quem faz o trabalho, meço o tempo de cada processo e calculo quanto cada um custa.</p></div>
<div class="card rev"><div class="n">Semana 2</div><h3>Escolha</h3><p>Você recebe o mapa: os 3 processos que mais devolvem dinheiro, o que a IA faz em cada um e o retorno esperado.</p></div>
<div class="card rev"><div class="n">Semanas 3 a 10</div><h3>Construção</h3><p>Minha equipe monta os agentes, liga no seu WhatsApp, ERP e planilhas, e testa com o seu time.</p></div>
<div class="card rev"><div class="n">Semanas 11 e 12</div><h3>Operação</h3><p>IA no ar, equipe treinada e painel com as horas e o dinheiro devolvidos. Daí em diante, a gente acompanha.</p></div>
</div></div></section>
<section class="bloco"><div class="w"><h2 class="rev">Quem já <em>tirou a empresa do manual</em></h2><p class="sub rev">Resultados de clientes. Nome da empresa só com autorização.</p><div class="casos">{casos}</div></div></section>
<section class="bloco alt"><div class="w"><div class="numeros"><div class="rev"><b>+50</b><span>empresas atendidas</span></div><div class="rev"><b>111</b><span>problemas resolvidos com IA</span></div><div class="rev"><b>12 anos</b><span>só com inteligência artificial</span></div><div class="rev"><b>150+</b><span>artigos técnicos publicados</span></div></div></div></section>
<section class="bloco" id="investimento"><div class="w"><h2 class="rev centro">Investimento</h2><p class="sub rev centro">O Raio-X é a porta. Se fizer sentido, ele vira desconto na implantação.</p>
<div class="precos">
<div class="preco rev"><h3>Raio-X de IA</h3><p class="nota">1 semana · o mapa do dinheiro</p><div class="v">R$ 997</div><p class="nota">100% abatido na implantação</p><ul><li>Entrevista com quem faz o trabalho</li><li>Custo de cada processo, em reais</li><li>Os 3 processos que a IA assume primeiro</li><li>Retorno esperado e prazo</li><li>Seu, mesmo se não seguir comigo</li></ul><a class="btn btn-sec" href="/lucas/diagnostico/">Começar pelo diagnóstico</a></div>
<div class="preco dest rev"><span class="rot">Mais escolhido</span><h3>Implantação Acompanhada</h3><p class="nota">90 dias · IA rodando na operação</p><div class="de">R$ 18.000</div><div class="v">R$ 12.000</div><p class="nota">ou 12x no cartão · valor final definido no Raio-X</p><ul><li>Tudo do Raio-X</li><li>Agentes construídos para os seus processos</li><li>Ligação com WhatsApp, ERP, e-mail e planilhas</li><li>Equipe treinada e manual de operação</li><li>Painel de horas e dinheiro devolvidos</li><li>WhatsApp direto comigo e com a minha equipe</li></ul>{cta}</div>
<div class="preco rev"><h3>Operação mensal</h3><p class="nota">depois da implantação</p><div class="v">R$ 1.500<small> a 3.000/mês</small></div><p class="nota">conforme o número de agentes</p><ul><li>Ajustes e novos fluxos todo mês</li><li>Monitoramento e correção</li><li>Relatório mensal de retorno</li><li>Prioridade no suporte</li></ul><a class="btn btn-sec" data-zap data-msg="Oi Lucas! Quero saber da operação mensal de IA." href="#">Falar no WhatsApp</a></div>
</div>
<div class="garantia rev"><div class="sel">GARANTIA<br>DO<br>RAIO-X</div><div><h3>Se eu não achar um processo que pague a implantação, eu digo para você não fazer.</h3><p>E você fica com o mapa do Raio-X do mesmo jeito. Eu só implanto onde a conta fecha.</p></div></div></div></section>
<section class="bloco alt"><div class="w"><h2 class="rev centro">Perguntas</h2><div class="faq">
<details><summary>Minha empresa é pequena. Serve?</summary><p>Se você tem pelo menos uma pessoa passando o dia em tarefa repetitiva, serve. O Raio-X mostra se a conta fecha antes de qualquer investimento grande.</p></details>
<details><summary>Preciso trocar meu sistema?</summary><p>Não. A IA trabalha em cima do que você já usa: WhatsApp, ERP, planilha, e-mail. Se não houver integração pronta, a gente constrói.</p></details>
<details><summary>Meus dados ficam seguros?</summary><p>Ficam no seu ambiente. Para dado sensível, a IA pode rodar no seu próprio servidor, sem nada sair da empresa.</p></details>
<details><summary>E se a IA errar?</summary><p>Ação sensível (pagar, cancelar, emitir) passa por aprovação humana. Tudo que o agente faz fica registrado.</p></details>
<details><summary>Quanto tempo até ver resultado?</summary><p>O primeiro processo costuma entrar no ar entre a 4ª e a 6ª semana. Em 90 dias os 3 processos escolhidos estão rodando.</p></details>
<details><summary>Por que só 4 por mês?</summary><p>Porque eu participo de cada implantação. Não é robô vendendo curso: sou eu e a minha equipe dentro da sua empresa.</p></details>
</div></div></section>
<section class="final"><div class="w"><span class="escassez">4 implantações por mês</span><h2>Toda empresa vai ter IA.<br><em>Antes ou depois do seu concorrente?</em></h2><p class="lead" style="margin:0 auto 28px">Comece pelo diagnóstico grátis. 2 minutos para ver o número, 30 minutos comigo para ver o caminho.</p>{cta}</div></section>
{RODAPE}
<div class="fixo"><a class="btn btn-ac" href="/lucas/diagnostico/">Diagnóstico grátis →</a></div>"""
    grava("/lucas/implantacao/", doc("Implantação de IA na sua empresa em 90 dias · Lucas Rangel", "Raio-X de IA e implantação acompanhada: atendimento, pedidos, documentos, cobrança e relatórios rodando com IA em 90 dias.", corpo, og="/lucas/img/lucas.webp", canonical="/lucas/implantacao/"))


# =============================================================== /gesthor/ (link da bio do @gesthor)
def pagina_gesthor() -> None:
    zap_msg = "Oi! Vim pelo Instagram do Gesthor e quero conhecer o sistema."
    ramos = [("🍔", "Restaurante e delivery", "food"), ("🛒", "Mercado e conveniência", "mercado"), ("🔧", "Oficina e auto center", "auto"),
             ("💊", "Farmácia", "farmacia"), ("👗", "Loja de roupa", "moda"), ("💇", "Salão e estética", "beleza"),
             ("🏋️", "Academia", "academia"), ("📦", "Distribuidora e atacado", "atacado")]
    chips = "".join(f'<a class="chip" style="text-decoration:none" href="https://gesthor.rangeltech.net/solucoes/{s}" target="_blank" rel="noopener">{e} {n}</a>' for e, n, s in ramos)
    deps = [("O caixa fechava errado toda semana e eu só descobria no fim do mês. Com o Gesthor eu vejo o caixa no celular na hora que eu quiser.", "Rogério L.", "mercadinho · Trindade, GO"),
            ("Caiu a internet num sábado lotado e o caixa continuou vendendo. Quando voltou, sincronizou tudo sozinho. Só isso já pagou o sistema.", "Aline F.", "lanchonete · Goiânia, GO"),
            ("Eu mando a foto da nota do fornecedor e o Sócio lança o estoque. Antes eu perdia a noite de domingo nisso.", "Sérgio M.", "auto center · Goiânia, GO")]  # PROVA_A_VALIDAR
    corpo = f"""<main class="estreito links">
<img class="avatar" src="/gesthor/img/gesthor-g.svg" alt="Gesthor" width="112" height="112" style="padding:16px">
<h1>Gesthor</h1>
<p class="bio"><b>Caixa, nota fiscal, Pix, delivery e uma IA que trabalha por você.</b><br>Tudo em todo plano. Sem módulo extra. Sem fidelidade.</p>
<div class="chips"><span class="chip"><b>27</b> estados com nota</span><span class="chip">Funciona <b>sem internet</b></span><span class="chip"><b>3 dias</b> grátis</span></div>
<div class="lista">
{lk('/checkout/gesthor-essencial-teste/', '🔥', 'Teste o Gesthor 3 dias grátis', 'Essencial R$ 129,90/mês · cancele quando quiser', 'top pulso')}
{lk('https://gesthor.rangeltech.net/#planos', '💎', 'Ver os planos', 'Tudo em todo plano: o que muda é o tamanho da loja')}
{lk('#', '💬', 'Ver o sistema funcionando no WhatsApp', 'Demonstração ao vivo, sem compromisso', 'zap', zap_msg)}
<p class="tit-lista">Para MEI e pequeno negócio</p>
{lk('/ofertas/nota-zap/', '🧾', 'Nota fiscal pelo WhatsApp', 'Nota no Zap · R$ 39,90/mês')}
{lk('/ofertas/recepcionista/', '🤖', 'Recepcionista de IA no seu WhatsApp', 'Atende, agenda e responde 24h · a partir de R$ 29,90/mês')}
<p class="tit-lista">Quer revender?</p>
{lk('/produtos/caixai/', '🏢', 'Tenha o seu próprio sistema com a sua marca', 'Código-fonte para software house, contador e agência')}
</div>
<p class="tit-lista" style="text-align:center;margin-top:28px">O Gesthor no seu ramo</p>
<div class="chips">{chips}</div>
<div class="mini-dep">{''.join(dep(*d) for d in deps)}</div>
</main>
<p class="rod">Gesthor é um produto da Rangel Tech · {CNPJ}<br><a href="/privacidade/">Privacidade</a> · © <span data-ano></span></p>"""
    grava("/gesthor/", doc("Gesthor · sistema com IA para loja e restaurante", "Caixa, nota fiscal nos 27 estados, Pix, delivery e um Sócio de IA. Teste 3 dias grátis.", corpo, cor="#16a34a", cor2="#4ade80", og="/img/gesthor-tela.webp", canonical="/gesthor/"))


if __name__ == "__main__":
    pagina_lucas()
    pagina_diagnostico()
    pagina_implantacao()
    pagina_gesthor()
