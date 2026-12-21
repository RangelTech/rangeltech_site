"""PDFs grátis do Raio-X (spec 111 §18.10): até 5 páginas, visual do chat (escuro + dourado).

Mostram o que já existe, sem o passo a passo. Gera HTML e imprime em PDF com o Chrome headless
(perfil temporário, sem tocar no Chrome do dia a dia).
    python tools/build_materiais.py
"""
from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "public"
SAIDA = RAIZ / "lucas" / "materiais"
CHROME = os.environ.get("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
HERO = (RAIZ / "lucas" / "img" / "hero.webp").as_uri()
LINK = "rangeltech.net/diagnostico"
ZAP = "(62) 99967-1998"

CSS = """
@page{size:A4;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-family:Geist,Inter,Arial,sans-serif;color:#F3F1EC;background:#0B0B0E}
.pg{width:210mm;height:297mm;padding:20mm 18mm 16mm;position:relative;overflow:hidden;page-break-after:always;
  background:radial-gradient(120% 60% at 90% 0%,rgba(224,168,74,.13),transparent 60%),#0B0B0E}
.pg:last-child{page-break-after:auto}
.rod{position:absolute;left:18mm;right:18mm;bottom:10mm;display:flex;justify-content:space-between;font-size:9pt;color:#6E6C75}
.selo{display:inline-block;font-size:9.5pt;font-weight:600;color:#F2D27A;border:1px solid rgba(224,168,74,.4);background:rgba(224,168,74,.08);padding:4px 10px;border-radius:99px}
h1{font-size:40pt;line-height:1.05;font-weight:800;letter-spacing:-.02em;margin:14px 0 12px}
h1 em,h2 em{font-style:normal;color:#E0A84A}
h2{font-size:27pt;line-height:1.12;font-weight:750;letter-spacing:-.015em;margin:10px 0 8px}
.lead{font-size:14.5pt;line-height:1.5;color:#A7A4AC;max-width:150mm}
.lead b{color:#F3F1EC}
.capa-foto{position:absolute;left:0;right:0;bottom:0;height:150mm;background:url(HERO) center 20%/cover}
.capa-foto:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,#0B0B0E 0%,rgba(11,11,14,.2) 35%,rgba(11,11,14,.1) 70%,#0B0B0E 100%)}
.capa-ass{position:absolute;left:18mm;bottom:18mm;z-index:2;font-size:11pt;color:#A7A4AC}
.capa-ass b{display:block;color:#F3F1EC;font-size:14pt}
.card{background:#141418;border:1px solid #26262E;border-radius:16px;padding:18px 20px;margin-top:14px;break-inside:avoid}
.card h3{font-size:16pt;font-weight:700;margin-bottom:5px}
.card p{font-size:12.5pt;line-height:1.5;color:#A7A4AC}
.card p b{color:#F3F1EC}
.grade{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.grade .card{margin-top:0}
.valor{display:inline-block;margin-top:10px;font-size:11pt;font-weight:700;color:#1A1205;background:#F2D27A;padding:3px 8px;border-radius:6px}
.tag{font-size:10.5pt;font-weight:700;color:#E0A84A;text-transform:uppercase;letter-spacing:.08em}
.big{font-size:52pt;font-weight:800;color:#F2D27A;letter-spacing:-.03em;line-height:1}
.check{counter-reset:c;display:grid;grid-template-columns:1fr 1fr;gap:12px 18px;margin-top:14px}
.check div{font-size:12.5pt;line-height:1.4;color:#A7A4AC;display:flex;gap:8px}
.check div:before{counter-increment:c;content:counter(c);flex:none;width:20px;height:20px;border-radius:50%;border:1.5px solid #E0A84A;color:#F2D27A;font-size:9pt;font-weight:700;display:grid;place-items:center}
.cta{margin-top:22px;border:1.5px solid rgba(224,168,74,.6);border-radius:20px;padding:22px 24px;background:linear-gradient(180deg,rgba(224,168,74,.12),rgba(20,20,24,.9))}
.cta .preco{font-size:13pt;color:#A7A4AC;margin:6px 0}.cta .preco s{color:#6E6C75}.cta .preco b{color:#3FBF9B;font-size:18pt}
.botao{display:inline-block;margin-top:10px;background:linear-gradient(180deg,#EDB75A,#D89A37);color:#1A1205;font-weight:700;font-size:15pt;padding:14px 24px;border-radius:12px}
.escuro{color:#7c7a83;font-size:11.5pt;margin-top:10px;line-height:1.5}
table{width:100%;border-collapse:collapse;margin-top:14px;font-size:12pt}
th{text-align:left;color:#7c7a83;font-weight:600;font-size:10pt;text-transform:uppercase;letter-spacing:.06em;padding:6px 6px;border-bottom:1px solid #33333d}
td{padding:14px 8px;border-bottom:1px solid #26262E;color:#A7A4AC;vertical-align:top}
td b{color:#F3F1EC}
""".replace("HERO", HERO)


def pagina(corpo: str, n: int, titulo: str) -> str:
    return f'<section class="pg">{corpo}<div class="rod"><span>Lucas Rangel · Rangel Tech</span><span>{titulo} · {n}/5</span></div></section>'


def capa(selo: str, h1: str, lead: str) -> str:
    return (f'<span class="selo">{selo}</span><h1>{h1}</h1><p class="lead">{lead}</p>'
            '<div class="capa-foto"></div><div class="capa-ass"><b>Lucas Rangel</b>12 anos com dados e IA · Bradesco, Cielo, Drogasil · criador do Gesthor</div>')


def cta(tit: str, txt: str, preco: bool = True) -> str:
    p = '<div class="preco"><s>R$ 997</s> &nbsp;<b>R$ 0</b> · no máximo 6 calls por dia</div>' if preco else ""
    return (f'<div class="cta"><div class="tag">Próximo passo</div><h2>{tit}</h2><p class="lead">{txt}</p>{p}'
            f'<span class="botao">{LINK}</span><p class="escuro">Ou me chama no WhatsApp: {ZAP}. Quem responde sou eu.</p></div>')


def card(t: str, txt: str, valor: str = "") -> str:
    return f'<div class="card"><h3>{t}</h3><p>{txt}</p>{f"<span class=valor>{valor}</span>" if valor else ""}</div>'


# ------------------------------------------------------------------ A · dono
def dono() -> list[str]:
    t = "A IA no seu ramo"
    p = [capa("Guia prático do Raio-X de IA", "O que a IA <em>já faz</em> nas empresas do seu ramo",
              "Enquanto você lê isto, o seu concorrente já tem IA respondendo cliente, comprando certo e avisando onde o dinheiro escapa. "
              "<b>Este material mostra o que já existe.</b> A pergunta é uma só: a sua empresa está no escuro ou orientada por dados?")]
    p.append('<span class="tag">Vendas e atendimento</span><h2>Quem responde primeiro <em>leva a venda</em></h2>'
             '<p class="lead">No comércio, na clínica, no escritório e na indústria, a venda se perde no intervalo entre a pergunta e a resposta.</p>'
             '<div class="grade" style="margin-top:12px">'
             + card("WhatsApp respondido em 1 minuto", "A IA responde preço, horário, estoque e prazo <b>24 horas</b>, no jeito da empresa, e só chama a pessoa quando vale dinheiro.", "até 4x mais fechamento")
             + card("Orçamento que volta sozinho", "Cada orçamento sem resposta ganha um retorno no dia certo. <b>Ninguém esquece ninguém.</b>", "R$ 8 a 40 mil/mês recuperados")
             + card("Cliente sumido de volta", "A IA acha quem comprava e parou, e manda a oferta certa para cada um.", "15% a 25% de recompra")
             + card("Vendedor com cola", "Antes da ligação, o vendedor recebe o resumo do cliente: o que comprou, quando, quanto.", "+30% de ticket")
             + '</div><div class="card" style="margin-top:12px"><p><b>Comércio:</b> catálogo e pedido pelo WhatsApp. <b>Clínica:</b> agenda e confirmação. '
             '<b>Serviço:</b> proposta no mesmo dia. <b>Indústria:</b> pedido do representante lido de áudio e foto, direto no sistema.</p></div>')
    p.append('<span class="tag">Compras, estoque e financeiro</span><h2>O dinheiro que <em>some sem barulho</em></h2>'
             '<p class="lead">É o prejuízo que não aparece no extrato: compra errada, estoque parado, imposto pago a mais e furo no caixa.</p>'
             '<div class="grade" style="margin-top:12px">'
             + card("Previsão dos próximos 90 dias", "Todo dia de manhã a IA mostra quanto você vai faturar e onde vai faltar caixa, <b>antes de faltar</b>.", "decisão com número, não no feeling")
             + card("Compra pelo menor preço", "A IA cota com os fornecedores e mostra o que comprar, quanto e quando.", "3% a 8% a menos nas compras")
             + card("Estoque que fala", "Produto parado, produto acabando, produto que vende junto. A IA avisa sozinha.", "até 20% menos capital parado")
             + card("Caixa conferido, imposto certo", "Cada venda, nota e Pix batidos sozinhos. Imposto revisado por regra, não por chute.", "furo descoberto no mesmo dia")
             + "</div>")
    p.append('<span class="tag">Operação</span><h2>As pessoas erram. <em>A IA não cansa.</em></h2>'
             '<div class="grade" style="margin-top:12px">'
             + card("Digitação zero", "Nota, boleto, pedido e documento lidos e lançados sem ninguém digitar.", "1.200 documentos/mês num escritório de 22 pessoas")
             + card("Relatório que se escreve", "O resumo do dia chega no seu WhatsApp: vendas, caixa, problemas e o que fazer.", "")
             + "</div>"
             '<h2 style="font-size:16pt;margin-top:18px">Checklist: você está no escuro?</h2><p class="lead" style="font-size:10.5pt">Cada "não sei" é dinheiro escapando.</p>'
             '<div class="check">' + "".join(f"<div>{x}</div>" for x in [
                 "Sei quanto vou faturar no mês que vem?", "Sei quanto tempo o cliente espera resposta no WhatsApp?",
                 "Sei quantos orçamentos não tiveram retorno?", "Sei qual produto está parado no estoque?",
                 "Sei se pago imposto a mais?", "Sei quanto perco em compra errada?", "Sei quanto custa cada processo manual?",
                 "Os dados estão num lugar só?", "Sei qual cliente parou de comprar?", "Consigo tirar uma semana sem a empresa travar?"]) + "</div>")
    p.append('<span class="tag">Raio-X de IA</span><h2>Agora imagina isso <em>na sua empresa</em></h2>'
             '<p class="lead">Tudo o que está aqui já roda em empresa de verdade. O que muda de uma para outra é <b>por onde começar</b>: '
             'o processo que mais perde dinheiro, ligado aos seus sistemas, com o retorno medido.</p>'
             '<div class="card" style="margin-top:14px"><div class="big">+R$ 2,1 mi</div><p style="margin-top:6px">analisados em empresas como a sua, com o mesmo Raio-X.</p></div>'
             + cta("Raio-X de IA da sua empresa, comigo", "30 minutos por vídeo. Eu olho a sua operação ao vivo e te mostro onde a IA entra primeiro, quanto volta e em quanto tempo."))
    return [pagina(c, i + 1, t) for i, c in enumerate(p)]


# ------------------------------------------------------------------ B · funcionário
CARGOS = [
    ("Analista de IA em vendas", "Monta os agentes que respondem cliente, fazem retorno de orçamento e dão a cola ao vendedor.", "+R$ 2 a 5 mil/mês", "Mais venda com o mesmo time."),
    ("Operador de agentes", "Cuida dos agentes de IA da empresa no dia a dia: ajusta, mede e corrige quando erram.", "+R$ 1,5 a 4 mil/mês", "Que a IA trabalhe sem dar vexame."),
    ("Analista de dados com IA", "Transforma planilha espalhada em painel e previsão que o dono entende.", "+R$ 3 a 6 mil/mês", "Decisão com número, não no feeling."),
    ("Automatizador de processos", "Acha o processo repetitivo e coloca a IA para fazer: nota, pedido, documento, conciliação.", "+R$ 2 a 5 mil/mês", "Horas devolvidas para a equipe."),
    ("Curador de conhecimento", "Organiza o que a empresa sabe para a IA responder certo: preço, regra, política, produto.", "+R$ 1,5 a 3 mil/mês", "Resposta igual, certa, em todo canal."),
    ("Líder de produtividade com IA", "Treina o time, escolhe as ferramentas e mede quanto cada área ganhou.", "+R$ 4 a 8 mil/mês", "A empresa inteira mais rápida."),
    ("Engenheiro de IA aplicada", "Constrói o sistema com IA da empresa e coloca no ar, ligado ao que já existe.", "+R$ 6 a 15 mil/mês", "IA que sai do PowerPoint e dá resultado."),
]


def funcionario() -> list[str]:
    t = "Os 7 cargos da IA"
    p = [capa("Guia prático do Raio-X de IA", "Os <em>7 cargos</em> que a IA está criando dentro das empresas",
              "Toda empresa vai precisar de alguém que entende de IA. <b>Quem ocupa essa cadeira primeiro vira insubstituível</b>, sobe de cargo e passa a ser chamado quando o assunto é importante.")]
    blocos = [CARGOS[0:3], CARGOS[3:5], CARGOS[5:7]]
    titulos = ["Os cargos que <em>já existem</em>", "Os cargos que <em>todo time</em> vai ter", "Os cargos que <em>pagam mais</em>"]
    n = 0
    for bloco, tit in zip(blocos, titulos):
        corpo = f'<span class="tag">Cargos com IA</span><h2>{tit}</h2>'
        for nome, faz, ganha, chefe in bloco:
            n += 1
            corpo += (f'<div class="card"><span class="tag">Cargo {n}</span><h3 style="margin-top:4px">{nome}</h3><p><b>No dia a dia:</b> {faz}</p>'
                      f'<p><b>O que o chefe espera:</b> {chefe}</p><span class="valor">{ganha} acima do cargo de hoje</span></div>')
        if bloco is blocos[1]:
            corpo += ('<div class="card" style="margin-top:14px"><div class="big">1 em 10</div><p style="margin-top:6px">profissionais já domina IA dentro da empresa. '
                      'Os outros 9 vão depender dele.</p></div>')
        p.append(corpo)
    p.append('<span class="tag">O próximo passo</span><h2>Qual desses cargos <em>é o seu</em>?</h2>'
             '<p class="lead">O caminho muda de pessoa para pessoa: a sua área, a empresa onde você está e o quanto você quer subir. '
             '<b>Isso se resolve numa conversa</b>, não num curso genérico.</p>'
             + card("Mentoria individual comigo", "Vaga com atenção individual: eu converso com você antes para ver se faz sentido. Na call eu já monto o seu plano e, se quiser, o Raio-X da empresa onde você trabalha.")
             + cta("Marque a sua conversa", "30 minutos por vídeo. Você sai sabendo qual cargo mirar, o que aprender primeiro e como mostrar resultado para o chefe."))
    return [pagina(c, i + 1, t) for i, c in enumerate(p)]


# ------------------------------------------------------------------ C · quer ganhar
JEITOS = [
    ("Serviço de IA", "Monta agentes e automações para empresas da sua cidade.", "R$ 3 a 15 mil/mês", "menos de R$ 100", "30 a 60 dias"),
    ("Software house com IA", "Vende sistema com recorrência mensal, com a sua marca.", "R$ 10 a 80 mil/mês", "R$ 2 a 10 mil", "60 a 90 dias"),
    ("Produto pronto", "Revende um sistema que já roda em empresa de verdade.", "R$ 5 a 40 mil/mês", "R$ 2,5 a 6 mil", "15 a 45 dias"),
    ("Conteúdo e infoproduto", "Ensina o que sabe de IA para um nicho que paga.", "R$ 2 a 50 mil/mês", "menos de R$ 500", "30 a 120 dias"),
    ("Consultoria de IA", "Faz diagnóstico e projeto de IA para empresa média e grande.", "R$ 15 a 100 mil/projeto", "experiência + método", "30 a 90 dias"),
]


def ganhar() -> list[str]:
    t = "5 jeitos de ganhar com IA"
    p = [capa("Guia prático do Raio-X de IA", "Mapa dos <em>5 jeitos</em> de ganhar dinheiro com IA em 2027",
              "Nunca foi tão barato começar e nunca teve tanta empresa precisando. <b>Este mapa mostra quanto cada caminho fatura, quanto custa começar e quanto tempo leva</b> até o primeiro cliente.")]
    linhas = "".join(f"<tr><td><b>{a}</b><br>{b}</td><td><b>{c}</b></td><td>{d}</td><td>{e}</td></tr>" for a, b, c, d, e in JEITOS)
    p.append('<span class="tag">O mapa</span><h2>Os 5 caminhos <em>lado a lado</em></h2>'
             f'<table><tr><th>Caminho</th><th>Quanto fatura</th><th>Para começar</th><th>1º cliente</th></tr>{linhas}</table>'
             '<p class="escuro">Faixas do que vemos no mercado e com os nossos alunos. Resultado depende de execução.</p>')
    p.append('<span class="tag">Quem começa com pouco</span><h2>Serviço e conteúdo: <em>o caixa entra rápido</em></h2>'
             + card("Serviço de IA", "Atendimento no WhatsApp, retorno de orçamento, leitura de nota. <b>Toda empresa da sua cidade tem um desses problemas</b> e paga para resolver.", "1º cliente em 30 a 60 dias")
             + card("Conteúdo e infoproduto", "Quem mostra resultado com IA vira referência e vende curso, mentoria e material. Funciona melhor com um nicho bem escolhido.", "custo de começo quase zero")
             + '<div class="card" style="margin-top:14px"><div class="big">30 dias</div><p style="margin-top:6px">até o primeiro cliente, na média de quem segue um método do começo ao fim.</p></div>')
    p.append('<span class="tag">Quem quer escala</span><h2>Software house e produto: <em>receita todo mês</em></h2>'
             + card("Software house com IA", "Você deixa de vender hora e passa a vender assinatura. <b>Cada cliente novo soma no mês seguinte.</b>", "recorrência, não hora")
             + card("Produto pronto", "Pula a parte de construir: pega um sistema que já roda em loja de verdade, coloca a sua marca e vai direto para a venda.", "o atalho mais rápido")
             + card("Consultoria", "O degrau mais alto: diagnóstico e projeto para empresa grande. Pede experiência e método, e paga por projeto.", "R$ 15 mil ou mais por projeto"))
    p.append('<span class="tag">O próximo passo</span><h2>Qual caminho <em>é o seu</em>?</h2>'
             '<p class="lead">Depende de quanto tempo você tem, quanto quer investir e se já programa. <b>Escolher errado custa meses.</b></p>'
             '<div class="grade" style="margin-top:12px">'
             + card("Mentoria comigo", "Você monta o seu caminho comigo, no WhatsApp ou cara a cara.")
             + card("Código pronto ou software house", "Sistema com IA, com a sua marca, para começar vendendo.")
             + "</div>"
             + cta("Descubra o seu caminho", "Faça o Raio-X de IA: em 2 minutos eu te mostro qual dos 5 caminhos combina com você e o que eu faria no seu lugar.", preco=False))
    return [pagina(c, i + 1, t) for i, c in enumerate(p)]


def html(titulo: str, paginas: list[str]) -> str:
    return (f'<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><title>{titulo}</title>'
            '<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700;800&display=swap" rel="stylesheet">'
            f'<style>{CSS}</style></head><body>{"".join(paginas)}</body></html>')


def imprime(nome: str, titulo: str, paginas: list[str]) -> None:
    assert len(paginas) <= 5, nome
    SAIDA.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        fonte = Path(tmp) / "m.html"
        fonte.write_text(html(titulo, paginas), encoding="utf-8")
        destino = SAIDA / nome
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={tmp}/perfil", "--no-pdf-header-footer",
                        "--virtual-time-budget=6000", "--run-all-compositor-stages-before-draw", f"--print-to-pdf={destino}", fonte.as_uri()],
                       check=True, capture_output=True, timeout=120)
        print("ok", destino.relative_to(RAIZ), destino.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    imprime("ia-no-seu-ramo.pdf", "O que a IA já faz nas empresas do seu ramo · Lucas Rangel", dono())
    imprime("7-cargos-da-ia.pdf", "Os 7 cargos que a IA está criando nas empresas · Lucas Rangel", funcionario())
    imprime("5-jeitos-de-ganhar-com-ia.pdf", "Mapa dos 5 jeitos de ganhar dinheiro com IA em 2027 · Lucas Rangel", ganhar())
