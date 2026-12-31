"""Order bumps, cross-sell e upgrade da linha Rangel Tech Pro (spec 112 §6.10).

Cada checkout oferece 3 produtos parecidos, escritos pela dor ("quer X? leve também Y"), com o preço do bump da spec
112 §3B (cerca de metade do preço cheio, terminando em 7). A Cakto cobra 1 oferta por pagamento: cada combinação vira
uma oferta-combo criada por tools/cria_combos.py. O mesmo mapa alimenta a seção "Resolve junto" das landings.
"""

# preço do bump de cada produto (preço cheio -> bump)
PRECO_BUMP = {47: 27, 67: 37, 97: 47, 147: 77, 197: 97, 297: 147, 397: 197}

# gancho (a dor em forma de pergunta) e o que resolve, por produto oferecido
GANCHO = {
    "documentos-corporativos": ("Ainda monta relatório e planilha na mão? Leve também Documentos Corporativos",
                                "A IA entrega Word, Excel, PowerPoint e PDF prontos, com a cara da sua empresa e sem conta errada."),
    "pix-boleto-api-bancaria": ("Ainda paga taxa por boleto e confere Pix na mão? Leve também Pix e Boleto",
                                "Cobrança direto no seu banco, baixa automática e lembrete para o cliente pagar."),
    "atendimento-omnicanal-ia": ("Cliente esperando resposta no WhatsApp? Leve também Atendimento com IA",
                                 "A IA responde em segundos, até de madrugada, e só chama você quando vale dinheiro."),
    "emissao-fiscal-ia": ("Paga API de nota fiscal todo mês? Leve também Emissão Fiscal com IA",
                          "NF-e, NFC-e e NFS-e direto na SEFAZ, sem mensalidade de emissora."),
    "ia-no-seu-negocio": ("Quer saber onde a IA devolve dinheiro na sua empresa? Leve também IA no seu Negócio",
                          "Raio-X dos processos, a conta do retorno antes de gastar e o primeiro piloto rodando."),
    "engenharia-de-ia": ("Quer colocar IA em produção sem passar vergonha na demonstração? Leve também Engenharia de IA",
                         "Agentes, RAG, avaliação e custo sob controle, do jeito que roda com cliente de verdade."),
    "engenharia-de-dados": ("Dado espalhado e número que não bate? Leve também Engenharia de Dados",
                            "Pipelines que não quebram, custo de nuvem medido e dado confiável para a IA usar."),
    "engenharia-software-ia": ("A IA escreve o código, mas ele quebra em produção? Leve também Engenharia de Software",
                               "O método sênior do spec ao deploy: teste, segurança, servidor e volta automática."),
    "publicacao-apps-lojas": ("O app está pronto e ainda fora da loja? Leve também Publicação de Apps",
                              "Play Store e App Store sem Mac, sem reprovação e sem semanas perdidas."),
    "llm-proprio": ("Quer subir a sua própria IA, com todo o poder e sem pagar por token? Leve também LLM Próprio",
                    "Modelo aberto rodando na sua GPU, com números reais de custo e velocidade."),
    "edicao-de-video-ia": ("Uma hora de vídeo vira uma tarde de edição? Leve também Edição de Vídeo com IA",
                           "Cortes, legenda e motion prontos para postar, num estúdio que roda sozinho."),
    "business-intelligence-ia": ("Quer dashboards que impressionam a diretoria? Leve também Business Intelligence",
                                 "Painel que qualquer pessoa entende, com número que bate com a fonte."),
    "gateway-de-ia": ("Pagando três assinaturas de IA? Leve também Gateway de IA",
                      "Um endereço só para todos os modelos: usa o mais barato que resolve e troca sozinho se um cair."),
    "automacao-de-navegador-ia": ("Alguém passa o dia copiando de um sistema para outro? Leve também Automação de Navegador",
                                  "A IA abre o site, preenche, baixa e cola na planilha sozinha, sem precisar de API."),
    "bancos-de-dados-rag": ("A IA não acha a informação da sua empresa? Leve também Bancos de Dados e RAG",
                            "Banco que aguenta crescer, backup que volta de verdade e busca que acha a resposta certa."),
    "ia-sem-restricoes": ("A IA recusa pedido legítimo do seu trabalho? Leve também IA Sem Restrições",
                          "Modelo aberto que responde o que o seu trabalho precisa, rodando no seu controle."),
    "producao-de-midia-ia": ("Gastando créditos testando imagem e vídeo? Leve também Produção de Mídia com IA",
                             "O modelo certo para cada peça, no preço certo, sem queimar crédito testando."),
    "venda-sem-escapar": ("Orçamento enviado e ninguém deu retorno? Leve também Venda que Não Escapa",
                          "Uma IA no seu WhatsApp chama de volta o orçamento, o Pix não pago e o cliente que sumiu."),
    "instagram-que-vende": ("Comentário e direct sem resposta na hora? Leve também Instagram que Vende",
                            "A IA responde o comentário, conversa no direct e leva o seguidor até o link de pagamento."),
    "estoque-e-compras-ia": ("Compra no olho e sobra produto parado? Leve também Estoque sem Chute",
                             "A IA lança a nota, prevê o que vai faltar e pede cotação aos fornecedores pelo WhatsApp."),
    "caixa-sem-susto": ("Descobre o aperto no dia do boleto? Leve também Caixa sem Susto",
                        "O dia do aperto semanas antes, e uma IA cobrando quem deve no WhatsApp, com Pix e sem constranger."),
    "trabalho-no-automatico": ("Mensagem do chefe perdida no meio de dez grupos? Leve também Trabalho no Automático",
                               "A IA lê o Teams, o Slack e o Google Chat, avisa só o que é com você e já deixa a resposta pronta."),
    "carreira-ia": ("Quer saber qual vaga de IA paga mais? Leve também o guia Carreira em IA",
                    "O mapa da profissão, com salários e o plano de estudo."),
    "carreira-dados": ("Quer o mapa da carreira em dados? Leve também o guia Carreira em Dados",
                       "Salários, vagas e o plano de estudo que pula as siglas que não importam."),
}

# 3 parecidos por produto (o que resolve a próxima dor de quem comprou este)
BUMPS_PRO = {
    "ia-no-seu-negocio": ["atendimento-omnicanal-ia", "pix-boleto-api-bancaria", "documentos-corporativos"],
    "emissao-fiscal-ia": ["pix-boleto-api-bancaria", "engenharia-software-ia", "documentos-corporativos"],
    "pix-boleto-api-bancaria": ["emissao-fiscal-ia", "atendimento-omnicanal-ia", "documentos-corporativos"],
    "atendimento-omnicanal-ia": ["ia-no-seu-negocio", "gateway-de-ia", "documentos-corporativos"],
    "engenharia-de-ia": ["llm-proprio", "gateway-de-ia", "bancos-de-dados-rag"],
    "engenharia-de-dados": ["business-intelligence-ia", "bancos-de-dados-rag", "carreira-dados"],
    "engenharia-software-ia": ["publicacao-apps-lojas", "automacao-de-navegador-ia", "gateway-de-ia"],
    "publicacao-apps-lojas": ["pix-boleto-api-bancaria", "engenharia-software-ia", "automacao-de-navegador-ia"],
    "llm-proprio": ["gateway-de-ia", "engenharia-de-ia", "ia-sem-restricoes"],
    "edicao-de-video-ia": ["producao-de-midia-ia", "ia-sem-restricoes", "automacao-de-navegador-ia"],
    "business-intelligence-ia": ["engenharia-de-dados", "bancos-de-dados-rag", "carreira-dados"],
    "gateway-de-ia": ["llm-proprio", "engenharia-de-ia", "automacao-de-navegador-ia"],
    "automacao-de-navegador-ia": ["engenharia-software-ia", "gateway-de-ia", "documentos-corporativos"],
    "bancos-de-dados-rag": ["engenharia-de-ia", "business-intelligence-ia", "engenharia-de-dados"],
    "ia-sem-restricoes": ["llm-proprio", "producao-de-midia-ia", "gateway-de-ia"],
    "producao-de-midia-ia": ["edicao-de-video-ia", "ia-sem-restricoes", "gateway-de-ia"],
    "documentos-corporativos": ["ia-no-seu-negocio", "business-intelligence-ia", "automacao-de-navegador-ia"],
    "venda-sem-escapar": ["instagram-que-vende", "caixa-sem-susto", "atendimento-omnicanal-ia"],
    "instagram-que-vende": ["venda-sem-escapar", "atendimento-omnicanal-ia", "producao-de-midia-ia"],
    "estoque-e-compras-ia": ["caixa-sem-susto", "venda-sem-escapar", "emissao-fiscal-ia"],
    "caixa-sem-susto": ["estoque-e-compras-ia", "venda-sem-escapar", "pix-boleto-api-bancaria"],
    "carreira-ia": ["engenharia-de-ia", "engenharia-software-ia", "llm-proprio"],
    "carreira-dados": ["engenharia-de-dados", "business-intelligence-ia", "bancos-de-dados-rag"],
    "trabalho-no-automatico": ["automacao-de-navegador-ia", "carreira-ia", "engenharia-software-ia"],
    "visao-cameras": ["atendimento-omnicanal-ia", "llm-proprio", "engenharia-de-ia"],
    # kits: o que ainda não está dentro do kit
    "kit-dono-de-negocio": ["documentos-corporativos", "automacao-de-navegador-ia", "business-intelligence-ia"],
    "kit-dev-profissional": ["bancos-de-dados-rag", "publicacao-apps-lojas", "carreira-ia"],
    "kit-dados": ["engenharia-de-ia", "automacao-de-navegador-ia", "documentos-corporativos"],
    "kit-criador": ["gateway-de-ia", "llm-proprio", "automacao-de-navegador-ia"],
}
# a Coleção já tem a linha inteira: oferece os agentes prontos, o guia Claude Code e o acompanhamento (bumps do funil)
BUMPS_FUNIL = {"colecao-completa": ["agentes9", "claude", "acompanhamento"]}


def bumps(pro: dict) -> tuple[dict, dict]:
    """(BUMPS, BUMPS_DE) no formato do build.py."""
    b = {}
    for s, (g, t) in GANCHO.items():
        p = pro[s]["preco"]
        v = PRECO_BUMP[p]
        b[s] = {"gancho": g, "nome": pro[s]["nome"], "valor": float(v), "preco": f"R$ {v}", "de": f"R$ {p}", "item": s, "texto": t}
    de = {m: list(ks) for m, ks in BUMPS_PRO.items()}
    de.update(BUMPS_FUNIL)
    return b, de


def catalogo(L, img) -> dict:
    """Vitrine pública para a área do cliente (spec 113): nome, preço, gancho e relacionados. Sem link de entrega."""
    itens = {}
    for s, p in L.PRO.items():
        g = GANCHO.get(s)
        itens[s] = {"nome": p["nome"], "preco": p["preco"], "de": p.get("de", 0), "chamada": p.get("chamada", ""),
                    "gancho": g[0] if g else "", "texto": g[1] if g else "", "url": f"/loja/{s}/", "img": img(s),
                    "relacionados": BUMPS_PRO.get(s, []), "kit": p.get("kit", "")}
    for s, k in L.KITS.items():
        itens[s] = {"nome": k["nome"], "preco": k["preco"], "de": k.get("separados", 0), "chamada": k.get("chamada", ""),
                    "gancho": "", "texto": "", "url": f"/loja/{s}/", "img": img(s), "relacionados": BUMPS_PRO.get(s, []),
                    "itens": k["itens"], "kit": ""}
    return {"produtos": itens, "mentoria": {"nome": "Mentoria com o Lucas", "url": "/diagnostico/",
            "texto": "Quer aplicar com alguém do lado? Na mentoria eu reviso o seu caso real e te levo até o sistema rodando."}}
