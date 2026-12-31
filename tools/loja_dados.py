"""Prateleira rangeltech.net/loja/ (spec 112 §6): a linha Rangel Tech Pro (pacotes de skills + guias + código-fonte),
kits e Coleção. Preço = spec 112 §3B (preço por dor). Ofertas da Cakto em tools/dados/pro_cakto.json (cria_pro.py).
Capítulos e skills de cada guia em tools/dados/loja_guias.json (tirados das fontes dos pacotes).
"""
import json
from pathlib import Path

GUIAS = json.loads((Path(__file__).resolve().parent / "dados" / "loja_guias.json").read_text(encoding="utf-8"))

# Ordem = ordem da prateleira dentro de cada seção.
# chave: codigo, nome, preco, de, cat (seção), skills, paginas, chamada (frase de venda), resumo, para (público),
#        tem (o que vem dentro), troca (o que ele substitui / por que vale), bump (slug, preço do bump), kit
PRO = {
    "ia-no-seu-negocio": dict(
        codigo="S17", nome="IA no seu Negócio", preco=397, de=1497, cat="negocio", skills=7, paginas=28,
        chamada="Descubra onde a IA economiza tempo e dinheiro na sua empresa, e coloque para rodar em 90 dias.",
        resumo="O método que eu uso nas empresas que atendo, em pacote: raio-x dos processos, cálculo do retorno antes de gastar, o primeiro piloto, os números do negócio toda segunda-feira e a equipe usando com regras claras.",
        para=["Dono e gestor de empresa pequena e média", "Quem já testou ChatGPT e não viu resultado no caixa", "Quem quer saber quanto a IA devolve antes de investir"],
        tem=["7 skills que fazem o diagnóstico com você, passo a passo", "Planilha de retorno: quanto custa e quanto devolve cada automação", "9 cadernos de receitas por ramo (comércio, clínica, serviços e mais)", "6 bibliotecas de prompts por função da equipe", "Modelo de política de uso de IA e checklist de LGPD", "Guia de 28 páginas em linguagem de dono, sem jargão"],
        troca="Uma consultoria de diagnóstico custa milhares de reais. Aqui você tem o mesmo roteiro para aplicar sozinho.",
        bump=("documentos-corporativos", 37), kit="kit-dono-de-negocio"),
    "venda-sem-escapar": dict(
        codigo="S18", nome="Venda que Não Escapa", preco=197, de=597, cat="negocio", skills=8, paginas=37,
        chamada="Uma IA no seu WhatsApp que chama de volta o orçamento parado, o Pix não pago e o cliente que sumiu.",
        resumo="O dinheiro que já é seu, parado em orçamento sem retorno, Pix gerado e não pago, carrinho abandonado e cliente que comprava e sumiu. O pacote acha esse dinheiro nas planilhas que você já tem, monta a lista de quem chamar hoje e põe uma IA vendendo no seu WhatsApp oficial: chama no tempo certo, responde quem volta, contorna o \"achei caro\" sem inventar preço, marca o retorno e manda o link certo para fechar.",
        para=["Dono de loja, clínica e serviço que manda orçamento e não acompanha", "Quem vende por Pix e link e vê pagamento ficar pela metade", "Quem tem cliente antigo que parou de comprar"],
        tem=["8 skills: orçamento até fechar, mensagens, Pix e carrinho, clientes que sumiram, pós-venda, régua e vendedor com IA", "Vendedor com IA no WhatsApp oficial, com cerca de preço, desconto e link", "Lista \"chamar hoje\" em ordem de dinheiro com chance", "Régua sem bloqueio: janela 8h-20h, 1 mensagem por dia, SAIR para sempre", "A IA entra no seu sistema pelo navegador e baixa orçamentos e vendas", "113 testes com padrões plantados", "Guia de 37 páginas"],
        troca="Vendedor que só faz retorno custa um salário por mês. Aqui a IA faz o retorno e você fecha.",
        bump=("instagram-que-vende", 147), kit=""),
    "instagram-que-vende": dict(
        codigo="S19", nome="Instagram que Vende", preco=297, de=997, cat="negocio", skills=7, paginas=27,
        chamada="A IA que planeja e escreve os posts, responde o comentário na hora e leva a conversa até a venda no direct.",
        resumo="A mesma pilha que opera o Instagram da Rangel Tech, em pacote: o mês de posts pela dor do seu cliente, gancho e palavra-chave em cada post, resposta no comentário e no direct na hora, conversa de venda com cerca de preço e link, retorno de quem sumiu e a conta de quantas conversas e vendas cada post trouxe. Só pela API oficial do Instagram.",
        para=["Negócio que posta e não vê o direct virar venda", "Quem demora para responder comentário e perde o cliente", "Criador e prestador de serviço que vende pelo Instagram"],
        tem=["7 skills: estratégia, conteúdo, comentário que vira conversa, DM que vende, régua, diagnóstico e medir", "Operador com IA que responde comentário e direct pela API oficial", "Posts escritos e desenhados com as cores da sua marca, aprovados por você", "Diagnóstico (quiz) que vira lead com nota", "Medir: conversas por mil alcançados e vendas ligadas ao post", "103 testes", "Guia de 27 páginas"],
        troca="Agência de social media cobra por mês e não responde o direct de madrugada. Aqui a IA é sua.",
        bump=("venda-sem-escapar", 97), kit=""),
    "estoque-e-compras-ia": dict(
        codigo="S20", nome="Estoque sem Chute", preco=197, de=597, cat="negocio", skills=10, paginas=31,
        chamada="A IA que cuida do estoque e das compras pelo WhatsApp: lança a nota, prevê o que vai faltar e pede cotação.",
        resumo="Estoque que você enxerga e compra que não sai no chute: a IA no seu WhatsApp lê a nota por XML ou foto e lança depois do seu SIM, prevê a venda de cada produto com o erro medido, diz quanto comprar, pede cotação aos fornecedores pelo WhatsApp e lê a resposta, confere a prateleira por foto e entra no seu sistema pelo navegador.",
        para=["Loja, mercado, farmácia, pet shop e restaurante", "Quem compra no olho e tem produto parado e produto faltando", "Quem perde tempo lançando nota e pedindo cotação"],
        tem=["10 skills: assistente no WhatsApp, curva ABC, quanto comprar, previsão, nota, cotação, prateleira, perdas, ficha técnica e IA no sistema", "Nota de entrada por XML ou foto, com SIM antes de lançar", "Previsão com o erro medido nas últimas semanas", "Cotação pelo WhatsApp com a IA lendo a resposta solta do fornecedor", "Foto da prateleira: repor, pedir ou contar", "111 testes", "Guia de 31 páginas"],
        troca="Produto parado é dinheiro na prateleira. Saber quanto comprar paga o pacote na primeira compra bem feita.",
        bump=("caixa-sem-susto", 97), kit=""),
    "caixa-sem-susto": dict(
        codigo="S21", nome="Caixa sem Susto", preco=197, de=597, cat="negocio", skills=7, paginas=33,
        chamada="O dia do aperto no caixa semanas antes de ele chegar, e uma IA cobrando no WhatsApp sem constranger ninguém.",
        resumo="As 13 semanas do seu caixa dia a dia, no certo, na previsão e no pior caso, com o dia em que o saldo fura o mínimo e o que fazer com número na mão. Uma IA cobra no seu WhatsApp oficial com Pix, acordo dentro da sua regra e \"já paguei\" conferido; o extrato se confere com as contas; a margem de cada produto, o preço mínimo e o pró-labore que cabe no seu pior mês saem prontos.",
        para=["Quem vende bem e mesmo assim aperta no dia do boleto", "Quem tem cliente devendo e não cobra por vergonha", "Quem tira pró-labore sem saber se sobrou"],
        tem=["7 skills: caixa das próximas semanas, cobrança com IA, conciliação, margem e preço, pró-labore e resultado, assistente do caixa", "Cobrador com IA no WhatsApp oficial, com cerca do Código de Defesa do Consumidor", "O pior dia das próximas semanas, não só o fim da semana", "Margem por produto e simulação de imposto novo (reforma 2027) com a alíquota do seu contador", "Pergunte pelo WhatsApp: \"consigo pagar 12 mil dia 5?\"", "114 testes", "Guia de 33 páginas"],
        troca="Um boleto pago com juros ou um empréstimo de emergência a menos já paga o pacote.",
        bump=("estoque-e-compras-ia", 97), kit=""),
    "emissao-fiscal-ia": dict(
        codigo="S13", nome="Emissão Fiscal com IA", preco=297, de=997, cat="negocio", skills=10, paginas=44,
        chamada="Emita NF-e, NFC-e e NFS-e direto na SEFAZ, sem pagar API emissora todo mês.",
        resumo="O conhecimento fiscal que roda num ERP em produção, em 27 estados: certificado A1, impostos da nota, assinatura, autorização, contingência, cancelamento, carta de correção, inutilização e a reforma tributária (IBS e CBS).",
        para=["Dev e software house que fazem sistema de gestão", "Quem paga API de nota fiscal todo mês", "Quem precisa entender a reforma tributária na prática"],
        tem=["10 skills: NF-e, NFC-e, NFS-e Nacional, eventos, impostos, reforma e mais", "9 programas prontos: assinar, autorizar, consultar, cancelar e corrigir", "Testado contra a SEFAZ de verdade, com certificado real", "QR Code da NFC-e, DANFE e contingência explicados", "Notas recebidas (DF-e) e o fechamento do mês", "Guia de 44 páginas com os erros reais e como resolver"],
        troca="API emissora custa de R$ 90 a R$ 550 por mês. O pacote se paga entre o primeiro e o terceiro mês.",
        bump=("documentos-corporativos", 37), kit="kit-dono-de-negocio"),
    "pix-boleto-api-bancaria": dict(
        codigo="S14", nome="Pix e Boleto via API Bancária", preco=297, de=997, cat="negocio", skills=7, paginas=29,
        chamada="Receba Pix com baixa automática e emita boleto direto na conta da empresa, sem taxa de intermediário.",
        resumo="O banco do seu cliente conversando com o seu sistema: Pix que dá baixa sozinho, boleto sem trabalho manual, extrato que se confere sozinho, pagamento de contas com aprovação e aviso na hora sem cair em aviso falso.",
        para=["Dev que integra cobrança em sistema", "Empresa que paga taxa por cobrança a intermediário", "Quem concilia extrato na mão todo mês"],
        tem=["7 skills: Pix, boleto, conciliação, pagar contas, webhook e certificado do banco", "10 programas em Python, só com a biblioteca padrão", "Caminho testado no Asaas, Banco do Brasil e Sicoob", "Conferência de assinatura do aviso do banco (sem aviso falso)", "Certificado mTLS do banco explicado passo a passo", "Guia de 29 páginas em linguagem simples"],
        troca="Intermediário cobra perto de R$ 2 por cobrança paga: 300 cobranças são uns R$ 600 por mês.",
        bump=("documentos-corporativos", 37), kit="kit-dono-de-negocio"),
    "atendimento-omnicanal-ia": dict(
        codigo="S8", nome="Atendimento Omnicanal com IA", preco=297, de=997, cat="negocio", skills=7, paginas=37,
        chamada="Seu WhatsApp e seu Instagram atendendo 24 horas, com as regras que você escreveu.",
        resumo="Uma IA atendendo no WhatsApp, no Instagram e no Messenger: regras do negócio escritas pelo dono, prova antes de ligar, uma pessoa assumindo quando precisa, grupos que se cuidam sozinhos e os cuidados que evitam número bloqueado.",
        para=["Dono de negócio que perde venda por demora no WhatsApp", "Agência e freelancer que querem vender atendimento com IA", "Dev que monta atendimento para clientes"],
        tem=["7 skills: atendente, API oficial da Meta, ponte própria, Chatwoot, grupos e webhook seguro", "O cérebro do atendimento: responder, chamar humano ou ficar quieto", "Caminho oficial (Meta) e caminho próprio no seu servidor", "Grupos de pós-venda: comprou entra, reembolsou sai", "Segurança, LGPD e como não ter o número bloqueado", "Guia de 37 páginas, do zero a vender o serviço"],
        troca="Plataforma de atendimento com IA custa R$ 199 por mês ou mais. Aqui é seu, e você pode vender como serviço.",
        bump=("documentos-corporativos", 37), kit="kit-dono-de-negocio"),
    "engenharia-de-ia": dict(
        codigo="S16", nome="Engenharia de IA", preco=297, de=997, cat="dev", skills=8, paginas=25,
        chamada="Do protótipo ao produto com LLM em produção, aguentando cliente de verdade.",
        resumo="Agentes que não saem do trilho, RAG que acha e cita, avaliação que prova melhora, custo e latência sob controle, dado pessoal protegido, ataques barrados e operação com números. Com as boas práticas que eu aprendi nas empresas por onde passei, na AWS, no Google Cloud, no Azure e em servidor próprio.",
        para=["Dev que já fez o protótipo e precisa colocar em produção", "Quem quer virar engenheiro de IA", "Time que tem assistente de IA dando resposta errada"],
        tem=["8 skills: agentes, RAG, avaliação, custo, guardrails, observabilidade e nuvem", "Boas práticas de AWS (Bedrock), Google Cloud (Vertex AI), Azure OpenAI e GPU própria", "7 programas prontos, funcionam com qualquer API compatível com OpenAI", "Avaliação com estatística: saber se melhorou de verdade", "Defesa contra prompt injection e vazamento de dado pessoal", "Projeto completo: assistente de atendimento do começo ao fim", "Guia de 25 páginas direto ao ponto"],
        troca="É o que separa quem brinca com IA de quem é pago para colocar IA no ar.",
        bump=("carreira-ia", 27), kit="kit-dev-profissional"),
    "engenharia-de-dados": dict(
        codigo="S10", nome="Engenharia de Dados com IA", preco=297, de=997, cat="dados", skills=9, paginas=38,
        chamada="Do arquivo solto ao número em que a diretoria confia, com MLOps e IA sobre os dados.",
        resumo="Ingestão que não perde nem duplica, camadas que qualquer pessoa entende, qualidade provada com contrato, número que bate com a fonte, custo medido antes de cortar, linhagem, previsão com MLOps e IA respondendo sobre os dados sem inventar. Com as boas práticas que eu aprendi nas empresas por onde passei, na AWS, no Google Cloud, no Azure e em servidor próprio.",
        para=["Analista que quer virar engenheiro de dados", "Engenheiro de dados que quer subir de nível", "Empresa com números que não batem entre áreas"],
        tem=["9 skills: pipelines, lakehouse, qualidade, custo, catálogo, MLOps, IA nos dados e nuvem", "Boas práticas de AWS, Google Cloud, Azure e servidor próprio, com tradução de serviço entre elas", "7 programas prontos: ingestão, reconciliação, custo e mais", "Camadas raw, trusted e semântica explicadas com exemplo", "Medir custo do warehouse antes de cortar", "Previsão com MLOps: treinar, provar e vigiar", "Guia de 38 páginas com os erros reais de 8 empresas"],
        troca="Formação em dados por assinatura custa R$ 1.800 ou mais. Aqui é o que se usa no trabalho.",
        bump=("carreira-dados", 27), kit="kit-dados"),
    "engenharia-software-ia": dict(
        codigo="S1", nome="Engenharia de Software com IA", preco=197, de=597, cat="dev", skills=12, paginas=50,
        chamada="Do spec ao deploy, do jeito sênior: o código que a IA gera aguentando cliente real.",
        resumo="O método completo para sair do código que a IA gerou e chegar em sistema que aguenta cliente: spec viva, arquitetura, testes que pegam bug, padrões de arquitetura consolidados de mercado, front premium sem cara de IA, os 14 furos de segurança e do CI/CD à produção, com deploy que volta sozinho e operação em AWS, GCP, Azure ou servidor próprio.",
        para=["Quem programa com Claude Code, Codex ou Cursor", "Dev júnior e pleno que querem trabalhar como sênior", "Quem já teve sistema quebrando em produção"],
        tem=["12 skills: spec, arquitetura, testes, front premium, segurança, CI/CD, QA, revisão, operação, nuvem e texto sem cara de IA", "Padrões de arquitetura consolidados de mercado, com decisão registrada (ADR)", "Front premium e textos sem cara de IA (skills front-premium e humanize)", "Do CI/CD até a produção: AWS, GCP, Azure ou servidor próprio", "Modelos de CI/CD com volta automática quando o deploy falha", "Roteiro dos 14 furos de segurança de app feito com IA", "QA com evidência em PDF que o cliente entende", "Projeto completo: do áudio com o pedido ao sistema no ar", "Guia de 50 páginas, o mais completo da linha"],
        troca="É o método de quem entrega sistema para empresa grande, num pacote que roda no seu agente.",
        bump=("automacao-de-navegador-ia", 57), kit="kit-dev-profissional"),
    "publicacao-apps-lojas": dict(
        codigo="S15", nome="Publicação de Apps nas Lojas", preco=197, de=597, cat="dev", skills=7, paginas=33,
        chamada="Do sistema web à Google Play e à App Store, sem Mac e sem reprovação.",
        resumo="Transforme um sistema web em aplicativo, gere o app na nuvem, teste no próprio computador, monte uma ficha que vende e passe pela revisão das duas lojas na primeira tentativa. O mesmo caminho do app do Gesthor.",
        para=["Dev que tem sistema web e quer app", "Quem não tem Mac e precisa publicar na App Store", "Quem já levou reprovação da Apple ou do Google"],
        tem=["7 skills: Capacitor, build na nuvem, Google Play, App Store, teste e ficha da loja", "Modelos prontos de build Android e iOS na nuvem", "Verificador que acha o que reprova antes de enviar", "Teste no computador como se fosse um celular", "Atualizar o app sem depender da loja", "Guia de 33 páginas em linguagem simples"],
        troca="Evita comprar Mac, evita semanas de reprovação e ida e volta com a revisão.",
        bump=("pix-boleto-api-bancaria", 147), kit=""),
    "llm-proprio": dict(
        codigo="S3", nome="LLM Próprio em GPU", preco=147, de=497, cat="dev", skills=7, paginas=39,
        chamada="Seu modelo de IA aberto, na sua placa, com números de verdade antes de gastar.",
        resumo="Escolha o modelo e a GPU, suba um servidor compatível com OpenAI, meça velocidade e acerto, alugue GPU sem susto na fatura e publique uma API segura. Com a matriz de dez placas que eu medi.",
        para=["Empresa que não pode mandar dado para fora", "Dev que quer IA sem custo por token", "Quem vai alugar GPU e não quer errar a conta"],
        tem=["7 skills: modelo, GPU, servidor, aluguel, medição, API e voz", "Calculadora de memória da placa para qualquer modelo", "Medidor de velocidade e custo por milhão de tokens", "Matriz real de 10 GPUs, da RTX 3090 à H100", "API publicada com HTTPS e chave", "Guia de 39 páginas com a campanha de testes por trás"],
        troca="Um erro de dimensionamento de GPU custa mais que o pacote no primeiro dia de aluguel.",
        bump=("gateway-de-ia", 47), kit="kit-dev-profissional"),
    "edicao-de-video-ia": dict(
        codigo="S6", nome="Edição de Vídeo e Motion com IA", preco=147, de=497, cat="criador", skills=5, paginas=35,
        chamada="O estúdio inteiro no seu computador: cortes, legenda, motion e reel narrado, sem crédito de IA.",
        resumo="Cortes verticais com legenda palavra a palavra, motion graphics por código, reel narrado com voz neural, desenho animado e engenharia reversa de vídeo viral, tudo rodando no processador. O motor dos produtos de vídeo da Rangel Tech.",
        para=["Editor e criador de conteúdo", "Quem quer vender cortes e reels", "Agência que produz vídeo em volume"],
        tem=["5 skills: edição, cortes virais, motion por código, reel narrado e desenho animado", "Motor de cortes com legenda sincronizada por palavra", "Motion graphics em que cada quadro é código", "Copiar a estrutura de um viral sem copiar o vídeo", "Modelos e fontes inclusos (5 MB de pacote)", "Guia de 35 páginas, do primeiro corte a vender edição"],
        troca="Ferramenta de cortes com IA cobra por minuto. Aqui roda no seu computador, sem limite.",
        bump=("producao-de-midia-ia", 37), kit="kit-criador"),
    "business-intelligence-ia": dict(
        codigo="S9", nome="Business Intelligence com IA", preco=147, de=497, cat="dados", skills=6, paginas=35,
        chamada="O painel em que a diretoria confia: um indicador, uma definição, um número certo.",
        resumo="SQL que não mente, Metabase pela API sem apagar o trabalho de ninguém, migração de centenas de cartões com segurança, Power BI como código revisado automaticamente, DAX que não erra quando o filtro muda e painel que quem não é técnico entende.",
        para=["Analista de BI e de dados", "Quem mantém Metabase ou Power BI", "Gestor que recebe número diferente de cada área"],
        tem=["6 skills: BI com IA, Metabase, Power BI como código, KPI, painel e SQL", "Cliente da API do Metabase testado contra um Metabase de verdade", "Migração em massa de cartões quando o banco muda de nome", "Revisão automática de modelo e DAX", "Regras de painel que se entende sozinho", "Guia de 35 páginas com os erros reais"],
        troca="Um número errado na reunião de diretoria custa mais caro que qualquer ferramenta.",
        bump=("carreira-dados", 27), kit="kit-dados"),
    "gateway-de-ia": dict(
        codigo="S2", nome="Gateway de IA", preco=97, de=297, cat="dev", skills=8, paginas=34,
        chamada="Todos os seus modelos de IA atrás de um endereço só, com rodízio de contas e economia de tokens.",
        resumo="Junte Claude Code, Codex e APIs baratas num roteador próprio, no seu PC ou numa VPS, com rodízio de contas, fallback, o modelo certo para cada trabalho e uma API compatível com OpenAI para os seus apps.",
        para=["Quem paga várias assinaturas de IA", "Dev que usa Claude Code, Codex e Cursor", "Quem quer uma API de IA própria para os seus apps"],
        tem=["8 skills: roteador local, VPS, contas, combos, ferramentas, economia e diagnóstico", "Combo com fallback: um modelo cai, o outro assume", "Claude Code, Codex, Cursor e Roo ligados no mesmo endereço", "VPS com HTTPS e a API travada por chave", "Testador que confere a montagem", "Guia de 34 páginas, do zero ao uso diário"],
        troca="Corta assinatura repetida e manda o trabalho simples para o modelo barato.",
        bump=("documentos-corporativos", 37), kit="kit-dev-profissional"),
    "automacao-de-navegador-ia": dict(
        codigo="S7", nome="Automação de Navegador com IA", preco=97, de=297, cat="dev", skills=5, paginas=31,
        chamada="Seu agente usando o navegador como você: abre o painel logado, clica, preenche e baixa.",
        resumo="O agente abre o painel já logado, lê, clica, preenche, baixa relatório, sobe arquivo, testa o site no celular com relatório em PDF e opera programa sem API, sem bloquear conta nem bagunçar as suas abas.",
        para=["Quem faz tarefa repetida em painel web", "Dev que testa site e app", "Quem precisa de dado de sistema que não tem API"],
        tem=["5 skills: navegador, conexão CDP, navegador isolado, QA e controle da tela", "Ponte com o seu Chrome: uma conexão, uma aprovação", "Perfis salvos e tarefas que rodam sozinhas", "QA com evidência em PDF no celular e no computador", "Receitas de escritório prontas", "Guia de 31 páginas"],
        troca="Automação de tela sob encomenda custa caro. Aqui o seu agente faz.",
        bump=("documentos-corporativos", 37), kit="kit-dev-profissional"),
    "bancos-de-dados-rag": dict(
        codigo="S11", nome="Bancos de Dados e RAG", preco=97, de=297, cat="dados", skills=6, paginas=42,
        chamada="O banco que aguenta o produto crescer, com busca por significado e backup que volta.",
        resumo="Escolha o banco certo, modele tabelas que aguentam crescer, ache o motivo da consulta lenta, mude o banco sem derrubar o site, monte busca por significado no Postgres, faça o ClickHouse somar bilhões de linhas e prove que o backup volta.",
        para=["Dev que cuida do banco de um produto no ar", "Quem vai montar RAG com dados da empresa", "Quem nunca testou se o backup volta"],
        tem=["6 skills: bancos, Postgres em produção, migração, pgvector, ClickHouse e backup", "6 programas testados contra bancos de verdade", "Explicador de consulta lenta que não muda nada no banco", "Migração com o site no ar, passo a passo", "RAG em produção dentro do Postgres", "Guia de 42 páginas"],
        troca="Uma noite com o banco fora do ar paga este pacote muitas vezes.",
        bump=("carreira-dados", 27), kit="kit-dados"),
    "ia-sem-restricoes": dict(
        codigo="S4", nome="IA Sem Restrições", preco=97, de=297, cat="criador", skills=5, paginas=30,
        chamada="Um modelo aberto que não recusa pedido legítimo de adulto, na sua placa, com trava por intenção.",
        resumo="Tenha um modelo aberto que responde, rodando na sua placa, com a taxa de recusa medida e uma trava por intenção no seu aplicativo, em três níveis. Com os testes e os limites que a lei impõe.",
        para=["Quem cria produto de IA para público adulto", "Dev que precisa de modelo que não trava à toa", "Quem quer medir e provar a taxa de recusa"],
        tem=["5 skills: escolher pesos, servir, medir recusa, trava por intenção e o guia", "Medidor de recusa com prompts em português e estatística", "Trava por intenção em três níveis, com limites absolutos", "Ideias de produtos que dá para montar", "Capítulo jurídico para ler antes de abrir para clientes", "Guia de 30 páginas"],
        troca="Modelo fechado recusa pedido legítimo e você perde o cliente. Aqui você decide.",
        bump=("producao-de-midia-ia", 37), kit="kit-criador"),
    "producao-de-midia-ia": dict(
        codigo="S5", nome="Produção de Imagem e Vídeo com IA", preco=67, de=197, cat="criador", skills=5, paginas=27,
        chamada="Imagem e vídeo com qualidade de anúncio pelo menor custo que ainda presta.",
        resumo="Escolha entre assinatura, marketplace de modelos e GPU própria sob demanda, gere imagem e vídeo com qualidade de anúncio, revise antes de publicar e precifique mídia para clientes e planos. Com os custos medidos.",
        para=["Criador e social media", "Quem faz criativo de anúncio", "Quem quer vender mídia com IA"],
        tem=["5 skills: imagem, vídeo, mídia barata, GPU sob demanda e preço", "Orçamento de mídia com custos medidos por imagem e por vídeo", "Rascunho barato antes do vídeo final", "Voz, clonagem e dublagem", "Como precificar mídia para cliente sem tomar prejuízo", "Guia de 27 páginas"],
        troca="Gerar imagem uma a uma sai quase 4 vezes mais caro que em lote: medir antes muda a conta.",
        bump=("documentos-corporativos", 37), kit="kit-criador"),
    "documentos-corporativos": dict(
        codigo="S12", nome="Documentos Corporativos com IA", preco=47, de=147, cat="negocio", skills=7, paginas=36,
        chamada="Word, Excel, PowerPoint e PDF que saem certos da IA, conferidos antes de enviar.",
        resumo="Relatório com sumário de verdade, proposta gerada de um modelo, planilha cujo total bate, apresentação em que o texto cabe no slide e PDF em que a tarja apaga mesmo. Com programas testados no Office de verdade e uma skill que tira a cara de IA de todo texto antes de sair.",
        para=["Quem passa o dia em Word, Excel e PowerPoint", "Consultor e analista que entregam relatório", "Qualquer pessoa que já mandou planilha com total errado"],
        tem=["7 skills: Word, Excel, PowerPoint, PDF, automação do Office e texto sem cara de IA", "Skill humanize: tira a cara de IA dos seus documentos e apresentações (clichê, ritmo de robô, exagero)", "5 programas próprios: relatório, proposta, planilha, slides e PDF", "Conferência do total da planilha antes de enviar", "Tarja de PDF que apaga de verdade (não só cobre)", "Proposta que se preenche sozinha a partir de um modelo", "Guia de 36 páginas"],
        troca="Uma tarde a menos de retrabalho por semana já paga o pacote.",
        bump=("carreira-ia", 27), kit=""),
    "trabalho-no-automatico": dict(
        codigo="S22", nome="Trabalho no Automático", preco=297, de=997, cat="trabalho", skills=7, paginas=20,
        chamada="A IA que lê o Teams, o Slack e o Google Chat por você, acha vaga todo dia e testa antes de você entregar.",
        resumo="Para quem trabalha em uma, duas ou dez empresas: a IA vigia os chats e avisa só o que é com você, já com a tarefa, o prazo e o rascunho da resposta; rotinas rodando 24 horas num servidor seu; vagas novas todo dia com nota e carta honesta; os dados da empresa no GCP, na AWS e no Databricks mapeados sem rodar consulta cara; plano de teste e relatório em PDF; e as mesmas skills em todo computador.",
        para=["Quem trabalha para mais de uma empresa ao mesmo tempo", "CLT que perde mensagem do chefe no meio de dez grupos", "Dev, analista e QA que querem entregar mais em menos horas"],
        tem=["7 skills: vigia de chat, rotinas 24h, agente de vagas, nuvem corporativa, agente testador e sincronia de skills", "Vigia do Teams, Google Chat, Slack e Discord: tarefa, prazo e rascunho, você aprova antes de enviar", "Servidor de rotinas (Airflow) pronto para subir, com a porta fechada para a internet", "Vagas da Gupy, do LinkedIn e de vagas remotas com nota e carta que não inventa experiência", "Mapa dos dados no GCP, AWS e Databricks com o custo da consulta antes de rodar", "Plano de teste a partir da spec e relatório em PDF com prints", "70 testes", "Guia de 20 páginas"],
        troca="Uma mensagem do chefe que passou batido custa mais que o pacote. Uma vaga a mais no mês paga ele dezenas de vezes.",
        bump=("automacao-de-navegador-ia", 47), kit=""),
    "carreira-ia": dict(
        codigo="G1", nome="Carreira em Inteligência Artificial", preco=47, de=97, cat="carreira", skills=0, paginas=34,
        chamada="Do primeiro passo à vaga de engenheiro de IA: o mapa honesto da profissão que mais cresce.",
        resumo="Papéis, salários com fonte, o que estudar e em que ordem, o plano de 26 semanas, o portfólio que faz o recrutador parar, certificações que valem, entrevista técnica e como ganhar dinheiro com IA fora do emprego.",
        para=["Quem quer entrar em IA", "Dev que quer migrar para IA", "Quem vem de outra área"],
        tem=["Mapa dos papéis em IA e o que cada um faz", "Salários de 2026 com fonte", "Plano de estudo de 26 semanas", "O portfólio que faz recrutador parar", "Certificações que valem a pena e as que não", "Guia em PDF de 34 páginas"],
        troca="Curso de carreira custa centenas de reais. Este é o mapa de quem saiu do Delphi e virou engenheiro de IA.",
        bump=("documentos-corporativos", 37), kit=""),
    "carreira-dados": dict(
        codigo="G2", nome="Carreira em Dados", preco=47, de=97, cat="carreira", skills=0, paginas=29,
        chamada="Do SQL ao engenheiro de dados sênior, com o plano de 26 semanas e portfólio com dados reais.",
        resumo="Papéis, salários com fonte, a pilha moderna (lakehouse, dbt, Airflow, Spark, BigQuery, Databricks), plano de 26 semanas, portfólio com dados públicos reais, certificações, entrevista e a ponte entre dados e IA.",
        para=["Quem quer entrar em dados", "Analista que quer virar engenheiro", "Quem quer subir para sênior"],
        tem=["Mapa da carreira em dados", "Salários com fonte", "A pilha moderna explicada sem enrolação", "Plano de 26 semanas", "Portfólio com dados públicos reais", "Guia em PDF de 29 páginas"],
        troca="Escrito por quem passou por TOTVS, Cogna, Cielo, Bradesco e Drogasil.",
        bump=("documentos-corporativos", 37), kit="kit-dados"),
    "visao-cameras": dict(
        codigo="M1", nome="Visão Computacional para Câmeras", preco=4990, de=0, cat="fonte", skills=4, paginas=34,
        chamada="O código-fonte que faz as câmeras que já estão na parede contarem, vigiarem e avisarem.",
        resumo="Sistema completo em Python: lê a câmera ao vivo, conta quem cruza a linha, vigia área e horário, mede lotação, lê placa brasileira, reconhece rosto com trava de LGPD, guarda foto e clipe do evento e avisa no Telegram com foto. Painel web com senha.",
        para=["Integrador de câmeras e segurança eletrônica", "Software house que quer vender visão computacional", "Empresa que quer contar fluxo e vigiar áreas"],
        tem=["Código-fonte completo, sem trava e sem mensalidade", "Detector com licença Apache-2.0 (pode vender)", "Linha, zona, horário, lotação, placa e rosto", "Alerta no Telegram e webhook assinado", "Painel web com senha e banco de eventos", "Guia de 34 páginas + 4 skills para implantar com o seu agente"],
        troca="Câmera com analítico de fábrica custa caro por canal. Com o código, você vende o serviço com a sua marca.",
        bump=("atendimento-omnicanal-ia", 147), kit=""),
}
KITS = {
    "kit-dono-de-negocio": dict(nome="Kit Dono de Negócio", preco=697, itens=["ia-no-seu-negocio", "emissao-fiscal-ia", "pix-boleto-api-bancaria", "atendimento-omnicanal-ia"],
                                chamada="IA, nota fiscal, cobrança e atendimento: as quatro dores do dono de negócio em um kit."),
    "kit-dev-profissional": dict(nome="Kit Dev Profissional", preco=597, itens=["engenharia-de-ia", "engenharia-software-ia", "llm-proprio", "gateway-de-ia", "automacao-de-navegador-ia"],
                                 chamada="O kit do dev que entrega sistema com IA em produção: método, IA, modelo próprio, roteador e navegador."),
    "kit-dados": dict(nome="Kit Dados", preco=397, itens=["engenharia-de-dados", "business-intelligence-ia", "bancos-de-dados-rag", "carreira-dados"],
                      chamada="Do pipeline ao painel: engenharia, BI, bancos e o mapa da carreira em dados."),
    "kit-criador": dict(nome="Kit Criador", preco=197, itens=["edicao-de-video-ia", "ia-sem-restricoes", "producao-de-midia-ia"],
                        chamada="O estúdio do criador: edição e cortes, mídia com IA barata e um modelo que não trava."),
    "colecao-completa": dict(nome="Coleção Completa Rangel Tech Pro", preco=1497, itens=[k for k, v in PRO.items() if v["cat"] != "fonte"],
                             chamada="Os 24 produtos da linha Rangel Tech Pro: todos os pacotes e os dois guias de carreira."),
}
for _k in KITS.values():
    _k["separados"] = sum(PRO[i]["preco"] for i in _k["itens"])
CATS = [
    ("negocio", "Para o seu negócio", "Nota fiscal, cobrança, atendimento e IA na empresa."),
    ("dev", "Para quem desenvolve", "Método, IA em produção, modelo próprio, apps e automação."),
    ("dados", "Dados e BI", "Pipelines, painéis e bancos que aguentam crescer."),
    ("criador", "Para criadores", "Vídeo, imagem e IA para conteúdo."),
    ("trabalho", "Para o seu trabalho", "A IA lendo o chat, achando vaga, rodando rotina e testando antes de você entregar."),
    ("carreira", "Carreira", "O mapa da profissão, com salários e plano de estudo."),
    ("fonte", "Código-fonte", "Sistemas completos para implantar ou revender com a sua marca."),
]
# próximo degrau depois da compra (§6): pacote → kit da persona → S12; kit → Coleção
for _s, _p in PRO.items():
    _p["pos"] = [x for x in ([_p["kit"] or "colecao-completa", "documentos-corporativos"] if _s != "documentos-corporativos" else ["carreira-ia", "colecao-completa"]) if x != _s]
for _s in KITS:
    KITS[_s]["pos"] = [] if _s == "colecao-completa" else ["colecao-completa"]
