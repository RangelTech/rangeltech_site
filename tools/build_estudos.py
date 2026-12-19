"""PDFs-anúncio das telas de impacto do Raio-X (spec 111 §19.7): um por estudo citado, 5 páginas.

Estrutura: capa → o estudo (fonte, data, número) → o que isso significa → dicas gerais (sem resolver o problema inteiro)
→ "isso significa que..." em texto corrido e o produto certo, com link de compra (UTM pdf-<estudo>).
Só dado publicado, com fonte. Reaproveita o visual de build_materiais.py.
    python tools/build_estudos.py
"""
from __future__ import annotations

import build_materiais as bm

bm.SAIDA = bm.RAIZ / "lucas" / "estudos"
SITE = "https://rangeltech.net"
EXTRA = """
a{color:inherit;text-decoration:none}
.fonte{margin-top:16px;font-size:10.5pt;color:#7c7a83;line-height:1.5}.fonte b{color:#A7A4AC}.fonte a{color:#E0A84A;text-decoration:underline}
.barras{margin-top:18px;display:grid;gap:14px}
.barras div{display:grid;grid-template-columns:44mm 1fr 22mm;align-items:center;gap:10px;font-size:12.5pt;color:#A7A4AC}
.barras i{display:block;height:16px;border-radius:9px;background:#26262E;position:relative;overflow:hidden}
.barras i:after{content:"";position:absolute;inset:0 auto 0 0;width:var(--w);border-radius:9px;background:linear-gradient(90deg,#8A5A1C,#F2D27A)}
.barras b{color:#F3F1EC;font-size:15pt;text-align:right}
.dica{display:grid;grid-template-columns:12mm 1fr;gap:10px;margin-top:14px;break-inside:avoid}
.dica span{width:11mm;height:11mm;border-radius:50%;border:1.5px solid #E0A84A;color:#F2D27A;font-weight:800;font-size:14pt;display:grid;place-items:center}
.dica h3{font-size:14.5pt;margin-bottom:3px}.dica p{font-size:12pt;line-height:1.5;color:#A7A4AC}.dica p b{color:#F3F1EC}
.corrido{font-size:13pt;line-height:1.62;color:#C9C6CE;margin-top:12px}.corrido b{color:#F3F1EC}
.prod{display:grid;grid-template-columns:1fr auto;gap:12px;align-items:center;background:#141418;border:1px solid #26262E;border-radius:14px;padding:14px 16px;margin-top:10px}
.prod b{display:block;font-size:13pt}.prod small{font-size:10.5pt;color:#7c7a83}
.prod a{background:#1d1c23;border:1px solid rgba(224,168,74,.5);color:#F2D27A;font-weight:700;font-size:11pt;padding:9px 12px;border-radius:10px;white-space:nowrap}
"""
EXTRA += """
.pg .big{font-size:64pt;margin:14px 0 18px}
.e2 .lead{font-size:15pt;max-width:none}
.barras div{grid-template-columns:50mm 1fr 24mm;font-size:14pt}.barras i{height:22px;border-radius:11px}.barras i:after{border-radius:11px}.barras b{font-size:18pt}
.e3 .card{padding:24px 24px;margin-top:18px}.e3 .card h3{font-size:19pt;margin-bottom:8px}.e3 .card p{font-size:14pt;line-height:1.55}
.dica{margin-top:20px}.dica h3{font-size:17pt}.dica p{font-size:13.5pt;line-height:1.55}
.corrido{font-size:15pt}
.pg .big{font-size:72pt;margin:22px 0 26px}.e2 .barras{gap:24px;margin-top:30px}.e2 .tag[style]{margin-top:40px!important}
.e2 .fonte{position:absolute;left:18mm;right:18mm;bottom:22mm;font-size:11pt}
.e3 .card{padding:30px 28px;margin-top:24px}.e3 .card p{font-size:15pt}
.dica{margin-top:32px}.dica h3{font-size:18.5pt}.dica p{font-size:14.5pt}
.calc{margin-top:34px!important}
.calc{margin-top:26px;border:1px dashed rgba(224,168,74,.55);border-radius:16px;padding:20px 22px;display:grid;grid-template-columns:1fr auto;gap:14px;align-items:center}
.calc b{display:block;font-size:15pt;margin-bottom:4px}.calc span{font-size:12pt;color:#A7A4AC}
.calc a{background:linear-gradient(180deg,#EDB75A,#D89A37);color:#1A1205;font-weight:700;font-size:12.5pt;padding:11px 16px;border-radius:10px;white-space:nowrap}
"""
bm.CSS = bm.CSS + EXTRA


def link(caminho: str, estudo: str) -> str:
    sep = "&" if "?" in caminho else "?"
    return f"{SITE}{caminho}{sep}utm_source=pdf&utm_medium=estudo&utm_content=pdf-{estudo}"


PRODUTOS = {
    "raiox": ("Raio-X de IA da sua empresa, comigo", "Call de 30 min · de R$ 997 por R$ 0 até o fim do mês", "/diagnostico/"),
    "recep": ("Recepcionista de IA no seu WhatsApp", "Responde e agenda 24 h · a partir de R$ 29,90/mês", "/ofertas/recepcionista/"),
    "gesthor": ("Gesthor: caixa, estoque e nota com IA", "R$ 129,90/mês · teste 3 dias grátis", "/checkout/gesthor-essencial-teste/"),
    "impl": ("Implantação de IA na empresa em 90 dias", "Feita por mim e pela minha equipe", "/lucas/implantacao/"),
    "mentoria": ("Mentoria comigo no WhatsApp", "R$ 997 em até 12x · garantia de 7 dias", "/checkout/mentoria-whatsapp/"),
    "claude": ("Claude Code: do zero ao sistema no ar", "R$ 97 · acesso na hora", "/checkout/claude-code/"),
    "prompts": ("100 prompts que fazem o trabalho da sua equipe", "R$ 27 · acesso na hora", "/checkout/prompts/"),
    "agentes": ("Pack 9 agentes de IA prontos", "R$ 197 · acesso na hora", "/checkout/pack-agentes/"),
}

ESTUDOS = [
    {"id": "sebrae", "arq": "estudo-sebrae-ia-pequenos-negocios.pdf",
     "titulo": "Pequeno negócio brasileiro usa mais IA que o americano", "h1": "O pequeno negócio brasileiro <em>já usa mais IA</em> que o americano",
     "lead": "O Sebrae ouviu donos de pequenos negócios e o resultado surpreende: o Brasil está na frente. <b>A questão não é mais se você vai usar IA. É se você vai usar antes do seu concorrente.</b>",
     "fonte": ("Sebrae, Transformação Digital nos Pequenos Negócios", "17/08/2026", "https://agenciasebrae.com.br/dados/pequenos-negocios-do-brasil-usam-mais-ia-que-os-norte-americanos-aponta-sebrae/"),
     "estudo_h": "52% contra 21%", "barras": [("Brasil", 52, "52%"), ("Estados Unidos", 21, "21%")], "barras_tit": "Pequenos negócios que usaram IA nas 2 semanas antes da pesquisa",
     "estudo_p": "Mais da metade dos donos de pequenos negócios no Brasil usou IA nas duas semanas anteriores à pesquisa. Nos Estados Unidos, só 21%. E <b>6 em cada 10</b> donos brasileiros dizem que vão adotar ou ampliar o uso de IA no próximo semestre.",
     "signif": [("O seu concorrente já está testando", "Se mais da metade já mexe com IA, a chance de o concorrente do lado não usar é pequena. Ele está respondendo mais rápido e cobrando melhor."),
                ("Usar não é o mesmo que lucrar", "A maioria usa IA para escrever texto e tirar dúvida. Pouca gente liga a IA no atendimento, no estoque e no caixa, que é onde o dinheiro está."),
                ("A janela é agora", "Quando 6 em 10 vão investir no próximo semestre, quem organiza primeiro fica com o cliente de quem demorar.")],
     "dicas": [("Comece pelo WhatsApp", "É onde o cliente pergunta preço e some. Responder em minutos, e não em horas, já muda o mês."),
               ("Escolha um processo, não dez", "Pegue o que mais dói (orçamento parado, estoque, cobrança) e coloque a IA só nele primeiro."),
               ("Meça antes de ligar", "Anote quanto tempo leva e quanto custa hoje. Sem esse número você não sabe se a IA pagou a conta."),
               ("Não pague ferramenta que ninguém usa", "Assinatura de IA parada é o erro mais comum. Ferramenta sem processo vira custo."),
               ("Tenha alguém olhando", "A IA erra quando ninguém revisa. Quem dá certo coloca uma pessoa conferindo nas primeiras semanas.")],
     "corrido": "Isso significa que a vantagem de ter IA está passando rápido. Daqui a pouco ela vira o mínimo, como ter maquininha de cartão. Quem ganha dinheiro com ela é quem coloca a IA <b>no processo que mais perde dinheiro na empresa</b>, ligada ao WhatsApp e ao sistema, com o ganho medido toda semana. É exatamente isso que eu faço no Raio-X: em 30 minutos eu olho a sua operação, te mostro onde a IA entra primeiro e quanto volta. Se fizer sentido, eu e a minha equipe colocamos para rodar.",
     "produtos": ["raiox", "gesthor", "recep"]},
    {"id": "hbr", "arq": "estudo-harvard-tempo-de-resposta.pdf",
     "titulo": "Quem responde em 1 hora vende 7 vezes mais", "h1": "Quem responde em até 1 hora tem <em>quase 7 vezes</em> mais chance de vender",
     "lead": "A Harvard Business Review analisou como as empresas respondem quem pede orçamento. <b>A maioria demora demais, e o cliente não espera.</b>",
     "fonte": ("Harvard Business Review, The Short Life of Online Sales Leads", "março de 2011", "https://hbr.org/2011/03/the-short-life-of-online-sales-leads"),
     "estudo_h": "7× e 60×", "barras": [("Em até 1 hora", 100, "7×"), ("1 hora depois", 14, "1×")], "barras_tit": "Chance de qualificar o cliente, comparando o tempo de resposta",
     "estudo_p": "O estudo cruzou <b>1,25 milhão de contatos</b> de clientes em 42 empresas. Quem respondeu em até uma hora teve quase 7 vezes mais chance de qualificar o cliente do que quem respondeu uma hora depois, e <b>mais de 60 vezes</b> mais do que quem demorou um dia ou mais. Na mesma pesquisa, a resposta média das empresas americanas levava 42 horas.",
     "signif": [("O cliente esfria em minutos", "Quem pede orçamento está pedindo para mais duas ou três empresas ao mesmo tempo. Quem responde primeiro leva."),
                ("WhatsApp parado é venda perdida", "Mensagem respondida no dia seguinte já é, na prática, cliente do concorrente."),
                ("Ninguém consegue responder 24 horas", "Nem o melhor atendente responde de madrugada, no almoço e no fim de semana. A IA responde.")],
     "dicas": [("Meça o seu tempo de resposta", "Pegue as últimas 20 conversas e veja quanto tempo o cliente esperou. A maioria dos donos se assusta."),
               ("Tenha respostas prontas", "Preço, horário, prazo, endereço: as 10 perguntas que mais chegam devem ter resposta pronta."),
               ("Retorne orçamento no mesmo dia", "Orçamento enviado e não cobrado é o dinheiro mais fácil que a empresa joga fora."),
               ("Separe curioso de comprador", "Quem pergunta prazo e forma de pagamento está pronto para comprar. Esse é atendido primeiro."),
               ("Não deixe ninguém no vácuo", "Até um 'já te respondo' em 1 minuto segura o cliente melhor do que uma resposta perfeita em 3 horas.")],
     "corrido": "Isso significa que a sua empresa pode estar perdendo venda <b>não por preço, mas por demora</b>. E demora não se resolve contratando mais gente: gente dorme, almoça e tira folga. A IA responde em segundos, no jeito da sua empresa, agenda, manda orçamento e só te chama quando o cliente está pronto para fechar. Para começar já, a Recepcionista de IA entra no seu WhatsApp. Se o atendimento for só uma parte do problema, o Raio-X mostra o resto.",
     "produtos": ["recep", "raiox", "impl"]},
    {"id": "ibge", "arq": "estudo-ibge-ia-na-industria.pdf",
     "titulo": "O uso de IA mais que dobrou na indústria", "h1": "O uso de IA <em>mais que dobrou</em> na indústria brasileira em 2 anos",
     "lead": "A pesquisa do IBGE mostra a tecnologia que mais cresceu nas empresas industriais. <b>E o ganho maior não está só na máquina: está em decidir com número.</b>",
     "fonte": ("IBGE, PINTEC Semestral", "24/09/2025", "https://agenciadenoticias.ibge.gov.br/agencia-noticias/2012-agencia-noticias/noticias/44551-de-2022-a-2024-percentual-de-empresas-industriais-utilizando-inteligencia-artificial-subiu-de-16-9-para-41-9"),
     "estudo_h": "16,9% → 41,9%", "barras": [("2022", 40, "16,9%"), ("2024", 100, "41,9%")], "barras_tit": "Empresas industriais que usam inteligência artificial",
     "estudo_p": "De 2022 para 2024, a parcela de empresas industriais usando inteligência artificial subiu de <b>16,9% para 41,9%</b>. Em dois anos, a parcela de indústrias com IA <b>mais que dobrou</b>. Quem fornece, distribui ou compete com essas empresas passa a disputar com quem já decide com dados.",
     "signif": [("Indústria grande já começou", "Quem fornece para indústria e distribuidora vai ser cobrado por prazo, preço e previsão cada vez mais afinados."),
                ("O ganho grande está no escritório", "Compra, pedido e previsão de demanda: é onde a IA paga a conta mais rápido."),
                ("Quem não mede, chuta", "Comprar no chute é capital parado. A IA olha o histórico e mostra o que comprar e quando.")],
     "dicas": [("Junte os dados num lugar", "Pedido no WhatsApp, estoque na planilha e financeiro no sistema: enquanto estiver espalhado, ninguém decide com número."),
               ("Comece pela previsão de demanda", "Saber o que vai vender nos próximos 90 dias muda a compra, o estoque e o caixa."),
               ("Pare de digitar pedido", "Pedido que chega por áudio e foto pode ser lido e lançado direto no sistema."),
               ("Acompanhe o capital parado", "Produto sem giro é dinheiro preso. Olhe toda semana, não no fim do ano."),
               ("Comece pequeno e prove", "Um processo, um mês, ganho medido. Depois amplie com o que já se pagou.")],
     "corrido": "Isso significa que a indústria e a distribuição estão entrando numa fase em que <b>decidir no feeling custa caro</b>. Quem usa IA para comprar certo, prever demanda e parar de digitar pedido ganha margem que o concorrente não vê. Esse é o tipo de projeto que eu faço: no Raio-X eu olho a sua operação, mostro onde a IA entra primeiro e quanto volta. Se fizer sentido, a minha equipe coloca para rodar em até 90 dias, ligado aos seus sistemas.",
     "produtos": ["raiox", "impl", "gesthor"]},
    {"id": "ibgeDemo", "arq": "estudo-ibge-empresas-que-fecham.pdf",
     "titulo": "6 em cada 10 empresas fecham antes de 5 anos", "h1": "6 em cada 10 empresas <em>fecham</em> antes de completar 5 anos",
     "lead": "O IBGE acompanhou as empresas abertas em 2012. <b>A maioria não chegou ao quinto aniversário.</b> As que ficam têm uma coisa em comum: enxergam o próprio dinheiro.",
     "fonte": ("IBGE, Demografia das Empresas", "17/10/2019", "https://agenciadenoticias.ibge.gov.br/agencia-noticias/2012-agencia-de-noticias/noticias/25739-seis-em-cada-dez-empresas-abertas-em-2012-encerraram-atividades-em-cinco-anos"),
     "estudo_h": "6 em 10", "barras": [("Fecharam em 5 anos", 60, "6 em 10"), ("Continuaram", 40, "4 em 10")], "barras_tit": "Empresas abertas em 2012, cinco anos depois",
     "estudo_p": "Das empresas que abriram em 2012, <b>seis em cada dez</b> tinham encerrado as atividades cinco anos depois. Fechar raramente é um susto de um dia: é o caixa que vaza aos poucos, o estoque que para e o cliente que some sem ninguém perceber.",
     "signif": [("O vazamento é silencioso", "Compra errada, imposto pago a mais, furo no caixa: nada disso aparece no extrato do dia."),
                ("Quem sobrevive enxerga", "Sabe o que vende, o que sobra e onde vaza, toda semana, não só no fim do ano."),
                ("Planilha não avisa", "Ela só mostra o que você abre para olhar. A IA avisa sozinha quando algo sai do normal.")],
     "dicas": [("Saiba quanto vai faturar", "Ter a previsão dos próximos 90 dias é o que separa decisão de aposta."),
               ("Confira o caixa todo dia", "Venda, Pix e nota batidos no mesmo dia. Furo descoberto no fim do mês já virou prejuízo."),
               ("Olhe o estoque parado", "Produto sem giro é dinheiro que você já pagou e não volta."),
               ("Descubra quem parou de comprar", "Cliente que some sem reclamar é o mais caro. Uma mensagem na hora certa traz de volta."),
               ("Tenha os números num lugar só", "Quando cada informação está num canto, ninguém enxerga o todo.")],
     "corrido": "Isso significa que a diferença entre a empresa que fecha e a que cresce, muitas vezes, é <b>enxergar o problema a tempo</b>. É para isso que eu criei o Gesthor: caixa, estoque, nota e Pix num lugar só, com uma IA que avisa onde o dinheiro está escapando, todo dia. Você pode testar 3 dias grátis. Se a sua empresa já tem sistema e o problema é outro, o Raio-X mostra onde a IA entra primeiro.",
     "produtos": ["gesthor", "raiox", "recep"]},
    {"id": "mck", "arq": "estudo-mckinsey-ia-que-trava.pdf",
     "titulo": "Quase toda empresa usa IA. Poucas fazem render", "h1": "Quase toda empresa usa IA. <em>Menos da metade</em> faz ela render",
     "lead": "A McKinsey ouviu empresas do mundo todo. <b>A IA chegou em quase todas, mas na maioria ficou presa no teste</b>, num canto da empresa.",
     "fonte": ("McKinsey, The State of AI in 2026", "agosto de 2026", "https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-state-of-ai"),
     "estudo_h": "9 em 10 usam, 44% escalam", "barras": [("Usam IA em alguma área", 90, "≈ 9 em 10"), ("Levaram para a operação inteira", 44, "44%")], "barras_tit": "Empresas pesquisadas pela McKinsey",
     "estudo_p": "Quase <b>9 em cada 10</b> empresas já usam IA em pelo menos uma área. Mas só <b>44%</b> conseguiram levar a IA para a operação inteira. O resto continua testando, sem ganho que apareça no resultado.",
     "signif": [("Ferramenta não é o problema", "Todo mundo tem acesso às mesmas IAs. O que falta é levar para o processo de verdade."),
                ("Quem sabe fazer render vale ouro", "A pessoa que tira a IA do teste e coloca na operação vira a peça que a empresa não larga."),
                ("Teste eterno custa caro", "Assinatura, horas e reunião sem resultado: é o jeito mais caro de usar IA.")],
     "dicas": [("Saia do chat", "Usar a IA para escrever texto é o começo. O ganho está em ligar a IA no WhatsApp, na planilha e no sistema."),
               ("Defina o resultado antes", "Horas economizadas, vendas recuperadas, erro a menos. Sem meta, todo teste parece bom."),
               ("Coloque em produção pequeno", "Um processo rodando de verdade vale mais que dez provas de conceito."),
               ("Aprenda a construir, não só a usar", "Quem monta agentes e automações não depende de ferramenta pronta."),
               ("Tenha alguém para destravar", "A maior parte desiste no primeiro erro. Quem tem alguém do lado termina.")],
     "corrido": "Isso significa que o mercado não precisa de mais gente que <b>testa</b> IA. Precisa de quem <b>coloca para rodar</b>. Se você quer ser essa pessoa, na sua empresa ou vendendo isso para outras, a mentoria comigo é o caminho: você monta a sua IA com o meu passo a passo e, quando trava, manda o print no WhatsApp que eu destravo. Se você é dono e quer isso pronto, a implantação é feita por mim e pela minha equipe.",
     "produtos": ["mentoria", "impl", "claude"]},
    {"id": "ms", "arq": "estudo-microsoft-linkedin-ia-no-trabalho.pdf",
     "titulo": "3 em cada 4 profissionais usam IA. Só 39% aprenderam", "h1": "3 em cada 4 profissionais usam IA. <em>Só 39%</em> aprenderam com a empresa",
     "lead": "A Microsoft e o LinkedIn ouviram profissionais em 31 países. <b>Quase todo mundo está improvisando</b>, e quem aprende do jeito certo sai na frente.",
     "fonte": ("Microsoft e LinkedIn, Work Trend Index", "08/05/2024", "https://blogs.microsoft.com/blog/2024/05/08/microsoft-and-linkedin-release-the-2024-work-trend-index-on-the-state-of-ai-at-work/"),
     "estudo_h": "75% usam, 39% treinados", "barras": [("Usam IA no trabalho", 75, "75%"), ("Levam a própria ferramenta", 78, "78%"), ("Treinados pela empresa", 39, "39%")], "barras_tit": "Profissionais em 31 países",
     "estudo_p": "<b>75%</b> dos profissionais já usam IA no trabalho e <b>78%</b> levam a própria ferramenta, sem esperar a empresa. Mas só <b>39%</b> receberam treinamento da empresa. Ou seja: a maioria usa escondido, do jeito que dá.",
     "signif": [("Usar errado é perder tempo", "Pedido mal feito gera resposta ruim, retrabalho e a sensação de que a IA 'não funciona'."),
                ("A referência do time é quem domina", "Quem mostra resultado com IA vira a pessoa que todo mundo procura. E referência é quem sobe."),
                ("A empresa não vai te ensinar", "Se só 39% foram treinados, esperar a empresa é ficar para trás.")],
     "dicas": [("Dê contexto no pedido", "Diga quem você é, para quem é o texto, o objetivo e o formato. A resposta muda completamente."),
               ("Peça exemplos e versões", "Pedir 3 versões e escolher a melhor é mais rápido do que corrigir uma."),
               ("Guarde os pedidos que funcionam", "Um bom prompt vira ferramenta. Monte a sua biblioteca."),
               ("Automatize o que repete", "Tarefa que você faz toda semana igual é candidata a virar agente."),
               ("Mostre o resultado", "Horas economizadas e erro a menos, em número. É isso que vira promoção.")],
     "corrido": "Isso significa que existe uma janela aberta agora: <b>quase todo mundo usa, quase ninguém sabe usar direito</b>. Quem aprende do jeito certo vira a referência do time e, muitas vezes, ganha mais por isso. Para começar hoje gastando pouco, os 100 prompts já fazem o trabalho de várias áreas. Se você quer ir além e construir a sua própria IA, a mentoria comigo te leva do pedido certo ao sistema rodando.",
     "produtos": ["prompts", "mentoria", "agentes"]},
    {"id": "pwc", "arq": "estudo-pwc-salario-de-quem-sabe-ia.pdf",
     "titulo": "Quem sabe usar IA ganha 56% a mais", "h1": "Quem sabe usar IA ganha <em>56% a mais</em> no mesmo cargo",
     "lead": "A PwC analisou quase 1 bilhão de anúncios de vaga em seis continentes. <b>Em todos os setores, a empresa paga mais para quem domina IA.</b>",
     "fonte": ("PwC, Global AI Jobs Barometer", "junho de 2025", "https://www.pwc.com/gx/en/news-room/press-releases/2025/ai-linked-to-a-fourfold-increase-in-productivity-growth.html"),
     "estudo_h": "+56%", "barras": [("Um ano antes", 45, "+25%"), ("Agora", 100, "+56%")], "barras_tit": "Prêmio salarial para vagas que pedem habilidade com IA",
     "estudo_p": "Vagas que pedem habilidade com IA pagam, em média, <b>56% a mais</b> do que vagas iguais sem essa exigência. Um ano antes, a diferença era de 25%. E os setores mais expostos à IA tiveram um crescimento de produtividade <b>quatro vezes maior</b>.",
     "signif": [("A diferença está subindo", "De 25% para 56% em um ano. Quem aprende agora pega a fase boa."),
                ("Não é só para programador", "O prêmio aparece em todos os setores: vendas, financeiro, atendimento, operação."),
                ("Quem constrói ganha mais", "Usar a IA é o primeiro degrau. Montar agentes e sistemas com ela é onde está o maior salto.")],
     "dicas": [("Escolha um problema real", "Aprender resolvendo algo do seu trabalho fixa muito mais do que curso genérico."),
               ("Construa algo que dá para mostrar", "Um agente funcionando vale mais que dez certificados no currículo."),
               ("Aprenda a programar com IA", "Ferramentas como o Claude Code deixam quem nunca programou construir sistema de verdade."),
               ("Coloque no ar", "Projeto parado no computador não conta. Publicado e usado, conta."),
               ("Cobre por resultado", "Quem entrega IA rodando pode cobrar pelo ganho que gera, não pela hora.")],
     "corrido": "Isso significa que aprender IA do jeito certo virou <b>a forma mais rápida de aumentar a sua renda</b>, seja subindo no emprego, seja vendendo isso para empresas. O caminho mais curto é construir: o guia de Claude Code te leva do primeiro comando ao sistema publicado. Se você quer fazer isso comigo do lado, destravando cada etapa no WhatsApp, a mentoria é o atalho.",
     "produtos": ["claude", "mentoria", "agentes"]},
]


def barras(e: dict) -> str:
    return (f'<p class="tag" style="margin-top:18px">{e["barras_tit"]}</p><div class="barras">'
            + "".join(f'<div><span>{n}</span><i style="--w:{w}%"></i><b>{v}</b></div>' for n, w, v in e["barras"]) + "</div>")


def paginas(e: dict) -> list[str]:
    nome, data, url = e["fonte"]
    t = e["titulo"]
    p = [bm.capa("Estudo comentado por Lucas Rangel", e["h1"], e["lead"])]
    p.append(f'<div class="e2"><span class="tag">O estudo</span><div class="big">{e["estudo_h"]}</div><p class="lead">{e["estudo_p"]}</p>{barras(e)}'
             f'<p class="fonte">Fonte: <b>{nome}</b>, {data}.<br><a href="{url}">{url[:95]}{"…" if len(url) > 95 else ""}</a></p></div>')
    p.append('<div class="e3"><span class="tag">O que isso significa para você</span><h2>Três coisas que <em>esse número</em> mostra</h2>'
             + "".join(bm.card(h, x) for h, x in e["signif"])
             + f'<div class="calc"><div><b>Quanto isso custa na sua empresa?</b><span>Eu calculo com você, em reais, no Raio-X de IA. De R$ 997 por R$ 0 até o fim do mês.</span></div>'
               f'<a href="{link("/diagnostico/", e["id"])}">Calcular agora →</a></div></div>')
    p.append('<span class="tag">Dicas gerais</span><h2>Por onde <em>começar a pensar</em></h2>'
             '<p class="lead" style="font-size:12pt">Não é o passo a passo completo: são os pontos que separam quem ganha dinheiro com IA de quem só testa.</p>'
             + "".join(f'<div class="dica"><span>{i + 1}</span><div><h3>{h}</h3><p>{x}</p></div></div>' for i, (h, x) in enumerate(e["dicas"])))
    prods = e["produtos"]
    princ = PRODUTOS[prods[0]]
    outros = "".join(f'<div class="prod"><div><b>{PRODUTOS[k][0]}</b><small>{PRODUTOS[k][1]}</small></div><a href="{link(PRODUTOS[k][2], e["id"])}">Ver agora</a></div>' for k in prods[1:])
    p.append(f'<span class="tag">Na prática</span><h2>O que eu faria <em>no seu lugar</em></h2><p class="corrido">{e["corrido"]}</p>'
             f'<div class="cta"><div class="tag">O próximo passo</div><h2 style="font-size:22pt">{princ[0]}</h2><p class="lead" style="font-size:12.5pt">{princ[1]}</p>'
             f'<a class="botao" href="{link(princ[2], e["id"])}">Quero agora →</a><p class="escuro">Ou me chama no WhatsApp: {bm.ZAP}. Quem responde sou eu.</p></div>{outros}')
    return [bm.pagina(c, i + 1, t) for i, c in enumerate(p)]


if __name__ == "__main__":
    for e in ESTUDOS:
        bm.imprime(e["arq"], e["titulo"] + " · Lucas Rangel", paginas(e))
