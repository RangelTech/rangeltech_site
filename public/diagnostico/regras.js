// Regras do funil (spec 114): quem vê qual oferta, em que ordem. Fonte única: o Raio-X, a tela depois da compra e o
// simulador (specs/114_estudo/sim_novo.js, que passa por todos os caminhos) leem este arquivo.
// Regra do Lucas (21/12/2026): a oferta principal e a segunda opção nunca passam do orçamento; só o upsell pode passar.
(function (raiz, f) {
  if (typeof module === 'object' && module.exports) module.exports = f()
  else raiz.RX_REGRAS = f()
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict'
  var TETO = { ate100: 100, ate400: 400, ate1k: 1000, ate6k: 6000, ate15k: 15000, '15kmais': 1e9 }
  // o que não está no catálogo da loja (call, assinaturas)
  // spec 123 (29/12/2026): três portas de ticket alto (mentoria, implantação, escopo fechado) + comunidade como recorrência
  var PRECO = { individual: 4997, 'individual-6m': 9997, agentes: 5997, projeto: 14997, 'implantacao-6m': 29997, projetoBC: 9997,
    'mentoria-whatsapp': 997, 'mentoria-grupo': 1997, comunidade: 97, 'software-house': 9900,
    'gesthor-essencial': 129.9, 'gesthor-pro': 349.9, 'gesthor-avancado': 849.9, 'gesthor-empresa': 1299.9, recepcionista: 29.9, 'acompanhamento-mensal': 97, acompanhamento: 197 }
  var CALL = { individual: 1, 'individual-6m': 1, agentes: 1, projeto: 1, 'implantacao-6m': 1, projetoBC: 1 }
  // código-fonte e software house: só para quem disse que quer vender software ou conteúdo
  var CODIGO = { caixai: 1, 'caixai-sem-ia': 1, atende: 1, shape: 1, cortai: 1, 'software-house': 1 }
  var PRO = ['ia-no-seu-negocio', 'emissao-fiscal-ia', 'pix-boleto-api-bancaria', 'atendimento-omnicanal-ia', 'engenharia-de-ia', 'engenharia-de-dados', 'engenharia-software-ia', 'publicacao-apps-lojas', 'llm-proprio', 'edicao-de-video-ia', 'business-intelligence-ia', 'gateway-de-ia', 'automacao-de-navegador-ia', 'bancos-de-dados-rag', 'ia-sem-restricoes', 'producao-de-midia-ia', 'documentos-corporativos', 'carreira-ia', 'carreira-dados', 'venda-sem-escapar', 'estoque-e-compras-ia', 'caixa-sem-susto', 'instagram-que-vende', 'trabalho-no-automatico']
  // o que já vem dentro de cada pacote: ninguém paga duas vezes pela mesma coisa
  var DENTRO = { 'kit-dono-de-negocio': PRO.slice(0, 4), 'kit-dev-profissional': ['engenharia-de-ia', 'engenharia-software-ia', 'llm-proprio', 'gateway-de-ia', 'automacao-de-navegador-ia'],
    'kit-dados': ['engenharia-de-dados', 'business-intelligence-ia', 'bancos-de-dados-rag', 'carreira-dados'], 'kit-criador': ['edicao-de-video-ia', 'ia-sem-restricoes', 'producao-de-midia-ia'],
    'colecao-completa': PRO, 'pack-agentes': ['kit-agentes'], 'mentoria-grupo': ['mentoria-whatsapp'], 'software-house': ['caixai', 'caixai-sem-ia'], caixai: ['caixai-sem-ia'] }

  function tem(r) { var d = r.dores || []; for (var i = 1; i < arguments.length; i++) if (d.indexOf(arguments[i]) >= 0) return true; return false }
  function em(v, l) { return l.indexOf(v) >= 0 }
  function perfil(r) { return r.perfil === 'A' ? 'A' : (r.perfil === 'C' || r.objetivo === 'fora') ? 'C' : 'B' }
  function loja(r) { return em(r.ramo, ['comercio', 'food', 'oficina']) }
  function gestao(r) { return (loja(r) || r.ramo === 'industria') && tem(r, 'compras', 'caixa', 'manual', 'dados') }
  // plano do Gesthor pelo porte (não há módulos: muda só quantas lojas e caixas)
  function gesthor(r) { return 'gesthor-' + (r.folha === 'so' ? 'essencial' : ({ ate200k: 'pro', ate1m: 'avancado', '1mmais': 'empresa' }[r.fatura] || 'essencial')) }
  function gesthorCabe(r) { var g = gesthor(r); return PRECO[g] <= TETO[r.investe] ? g : null }
  function kitDaArea(r) { return r.area === 'ti' ? 'kit-dev-profissional' : em(r.area, ['financeiro', 'operacao']) ? 'kit-dados' : em(r.area, ['vendas', 'atendimento']) ? 'atendimento-omnicanal-ia' : 'ia-no-seu-negocio' }
  var TRAVA = { deploy: 'publicacao-apps-lojas', banco: 'bancos-de-dados-rag', pagamento: 'pix-boleto-api-bancaria', seguranca: 'engenharia-software-ia', ninguem: 'pack-agentes' }

  // §14 faixa de até R$ 400 (CLT e quem quer começar): [principal, segunda opção], as duas dentro dos R$ 400
  function c400(r) {
    if (r.quer === 'conteudo') return ['kit-criador', 'producao-de-midia-ia']
    if (r.quer === 'producao') { var t = TRAVA[r.trava] || 'pack-agentes'; return [t, t === 'bancos-de-dados-rag' ? 'prompts' : 'claude-code'] }
    // o curso ensina a montar exatamente o serviço da conta do resultado: uma IA atendendo o WhatsApp de um pequeno negócio
    return ['atendimento-omnicanal-ia', 'pack-agentes']
  }
  function b400(r) {
    if (r.area === 'ti') { if (r.dev === 'sim') return c400({ quer: 'producao', trava: r.trava }); return ['engenharia-de-ia', 'claude-code'] }
    if (em(r.area, ['financeiro', 'operacao'])) return ['kit-dados', 'automacao-de-navegador-ia']
    if (em(r.area, ['vendas', 'atendimento'])) return ['atendimento-omnicanal-ia', 'kit-agentes']
    return ['pack-agentes', r.objetivo === 'cargo' ? 'carreira-ia' : 'automacao-de-navegador-ia']
  }
  function principal(r) {
    var i = r.investe, p = perfil(r)
    if (p === 'A') {
      if (i === 'ate1k') return (loja(r) && gestao(r) && gesthorCabe(r)) || 'mentoria-whatsapp'
      return { ate6k: 'agentes', ate15k: 'projeto', '15kmais': 'implantacao-6m' }[i]
    }
    if (p === 'B') {
      if (i === 'ate100') return r.area === 'ti' ? 'claude-code' : em(r.area, ['vendas', 'atendimento']) ? 'kit-agentes' : 'automacao-de-navegador-ia'
      if (i === 'ate400') return b400(r)[0]
      if (i === 'ate1k') return 'mentoria-whatsapp'
      if (i === 'ate15k' && r.objetivo === 'empresa' && r.dev !== 'sim') return 'agentes'
      return i === '15kmais' ? 'projetoBC' : i === 'ate15k' ? 'individual-6m' : 'individual'
    }
    if (i === 'ate100') return r.quer === 'conteudo' ? 'producao-de-midia-ia' : 'claude-code'
    if (i === 'ate400') return c400(r)[0]
    if (i === 'ate1k') return 'mentoria-whatsapp'
    if (i === '15kmais') return 'projetoBC'
    if (em(r.quer, ['produto', 'softwarehouse'])) return i === 'ate15k' ? 'software-house' : 'caixai'
    if (r.quer === 'producao' && i === 'ate15k') return 'projetoBC' // dev com o projeto travado: eu termino o sistema (escopo fechado)
    return i === 'ate15k' ? 'individual-6m' : 'individual'
  }
  function planoB(r) {
    var i = r.investe, p = perfil(r)
    if (p === 'A') {
      if (i === 'ate1k') return principal(r) === 'mentoria-whatsapp' ? ((gestao(r) && gesthorCabe(r)) || 'kit-dono-de-negocio') : 'mentoria-whatsapp'
      if (tem(r, 'prospeccao')) return 'prospeccao-ia'
      return (gestao(r) && gesthorCabe(r)) || 'mentoria-grupo'
    }
    if (p === 'B') {
      if (i === 'ate100') return r.objetivo === 'cargo' && principal(r) !== 'kit-agentes' ? 'carreira-ia' : r.area === 'financeiro' ? 'documentos-corporativos' : 'prompts'
      if (i === 'ate400') return b400(r)[1]
      return i === 'ate1k' ? kitDaArea(r) : 'mentoria-grupo'
    }
    if (i === 'ate100') return r.quer === 'conteudo' ? 'prompts' : 'kit-agentes'
    if (i === 'ate400') return c400(r)[1]
    if (r.quer === 'conteudo') return i === 'ate1k' ? 'kit-criador' : 'cortai'
    if (i === 'ate1k') return r.quer === 'aprender' && r.hoje !== 'dev' ? 'pack-agentes' : 'kit-dev-profissional'
    if (em(r.quer, ['produto', 'softwarehouse'])) return { ate6k: 'caixai-sem-ia', ate15k: 'caixai', '15kmais': 'software-house' }[i]
    return 'mentoria-grupo'
  }
  // empresa grande que marcou pouco: compra pequena na tela, mas a conversa vale mais que a venda de R$ 997
  function callExtra(r) { return perfil(r) === 'A' && r.investe === 'ate1k' && em(r.fatura, ['ate1m', '1mmais']) }

  function prontos(r, preco) {
    var p = perfil(r), l = [], add = function (x) { l = l.concat(x || []) }
    if (p === 'A') {
      // spec 123 §7.8: cada dor do Raio-X tem o pacote com IA no centro que resolve ela
      var D = { atendimento: 'atendimento-omnicanal-ia', vendas: 'venda-sem-escapar', prospeccao: ['instagram-que-vende', 'prospeccao-ia'], compras: 'estoque-e-compras-ia', caixa: 'caixa-sem-susto', manual: 'documentos-corporativos', dados: 'business-intelligence-ia' }
      if (em(r.ramo, ['comercio', 'industria']) && r.investe !== 'ate1k' && tem(r, 'compras', 'manual')) add('visao-cameras')
      ;(r.dores || []).forEach(function (d) { add(D[d]) }); add(['emissao-fiscal-ia', 'kit-dono-de-negocio', 'ia-no-seu-negocio', 'pack-agentes'])
    } else if (p === 'B') {
      if (r.dev === 'sim') add([TRAVA[r.trava], 'gateway-de-ia', 'engenharia-software-ia'])
      if (r.objetivo === 'cargo') add(em(r.area, ['financeiro', 'operacao']) ? 'carreira-dados' : 'carreira-ia')
      // spec 124 Super CLT: quem trabalha para uma ou várias empresas ganha a IA lendo o chat, achando vaga e testando
      add('trabalho-no-automatico')
      add({ ti: ['engenharia-de-ia', 'llm-proprio', 'gateway-de-ia'], financeiro: ['business-intelligence-ia', 'documentos-corporativos'], operacao: ['engenharia-de-dados', 'business-intelligence-ia', 'bancos-de-dados-rag'],
        vendas: ['pack-agentes', 'atendimento-omnicanal-ia'], atendimento: ['atendimento-omnicanal-ia', 'pack-agentes'] }[r.area] || ['documentos-corporativos', 'automacao-de-navegador-ia'])
      add('documentos-corporativos')
    } else {
      add({ produto: ['caixai-sem-ia', 'shape', 'atende', 'cortai'], softwarehouse: ['atende', 'shape', 'kit-dev-profissional'], producao: [TRAVA[r.trava], 'engenharia-software-ia', 'gateway-de-ia'],
        aprender: ['claude-code', 'engenharia-de-ia', 'carreira-ia'], descobrir: ['pack-agentes', 'claude-code', 'carreira-ia', 'kit-agentes'], conteudo: ['instagram-que-vende', 'kit-criador', 'edicao-de-video-ia', 'producao-de-midia-ia', 'ia-sem-restricoes'] }[r.quer]); add(['pack-agentes', 'instagram-que-vende'])
    }
    add(['claude-code', 'kit-agentes', 'prompts', 'carreira-ia', 'documentos-corporativos'])
    var m = principal(r), b = planoB(r), vistos = {}
    return l.filter(function (s) { if (!s || vistos[s] || s === m || s === b || !(preco[s] <= TETO[r.investe])) return false; vistos[s] = 1; return true }).slice(0, 3)
  }

  // recorrência no fim: o que a pessoa vai usar todo mês
  function rec(r, comprou) {
    if (perfil(r) === 'A') {
      if (gestao(r)) return gesthor(r)
      if (r.ramo === 'servico' && tem(r, 'atendimento')) return 'recepcionista'
    }
    // spec 123: a recorrência é a comunidade (acervo inteiro liberado aos poucos). A mentoria já inclui a comunidade.
    return /^mentoria/.test(comprou || '') || comprou === 'software-house' ? '' : 'comunidade'
  }

  // depois da compra: [upsell, downsell]
  function pos(r, c, preco) {
    var p = perfil(r), barato = (preco[c] || PRECO[c]) <= 100
    if (c.indexOf('gesthor') === 0) return ['mentoria-whatsapp', 'pack-agentes']
    if (p === 'A') {
      var u = c === 'prospeccao-ia' ? 'mentoria-whatsapp' : tem(r, 'prospeccao') ? 'prospeccao-ia' : /^mentoria/.test(c) ? 'kit-dono-de-negocio' : 'mentoria-whatsapp'
      return [u, c === 'kit-dono-de-negocio' || u === 'kit-dono-de-negocio' ? 'pack-agentes' : 'kit-dono-de-negocio']
    }
    if (p === 'B') {
      // §14: o upsell de quem trabalha sempre tenta a mentoria; o downsell é barato
      if (/^mentoria/.test(c)) return [kitDaArea(r), 'documentos-corporativos']
      return ['mentoria-whatsapp', c === 'pack-agentes' ? 'claude-code' : 'pack-agentes']
    }
    // §14: quem quer renda também é levado para a mentoria depois de comprar
    if (r.quer === 'conteudo') return /^mentoria/.test(c) ? ['cortai', 'kit-criador'] : ['mentoria-whatsapp', barato ? 'edicao-de-video-ia' : c === 'kit-criador' ? 'pack-agentes' : 'kit-criador']
    if (c === 'software-house') return ['colecao-completa', 'pack-agentes']
    if (c === 'caixai') return ['atende', 'pack-agentes']
    if (c === 'caixai-sem-ia') return ['mentoria-whatsapp', 'pack-agentes']
    if (/^mentoria/.test(c)) return em(r.quer, ['produto', 'softwarehouse']) ? ['caixai-sem-ia', 'kit-dev-profissional'] : ['kit-dev-profissional', 'publicacao-apps-lojas']
    return ['mentoria-whatsapp', c === 'pack-agentes' ? 'claude-code' : 'pack-agentes']
  }
  // quem comprou direto na loja, sem fazer o Raio-X
  function posLoja(c, preco) {
    if (c.indexOf('gesthor') === 0) return ['mentoria-whatsapp', 'pack-agentes']
    var m = { 'mentoria-whatsapp': ['kit-dono-de-negocio', 'claude-code'], 'mentoria-grupo': ['kit-dono-de-negocio', 'kit-dados'], 'software-house': ['colecao-completa', 'pack-agentes'], 'pack-agentes': ['mentoria-whatsapp', 'claude-code'],
      'claude-code': ['pack-agentes', 'prompts'], prompts: ['pack-agentes', 'kit-agentes'], 'kit-agentes': ['ia-no-seu-negocio', 'claude-code'], acompanhamento: ['mentoria-whatsapp', 'pack-agentes'] }[c]
    return m || (preco[c] <= 100 ? ['pack-agentes', 'prompts'] : ['mentoria-whatsapp', 'pack-agentes'])
  }
  function conteudo(x) { return [x].concat(DENTRO[x] || []) }
  function repete(a, b) { var B = conteudo(b); return conteudo(a).some(function (x) { return B.indexOf(x) >= 0 }) }
  // monta a cadeia sem repetir nada do que a pessoa acabou de levar (inclui as caixinhas marcadas)
  function cadeia(levou, pref, preco) {
    var livre = function (s) { return preco[s] > 0 && !levou.some(function (x) { return repete(x, s) }) }
    var reserva = ['mentoria-whatsapp', 'pack-agentes', 'claude-code', 'documentos-corporativos', 'prompts']
    var u = [pref[0]].concat(reserva).filter(livre)[0]
    if (!u) return []
    var d = [pref[1]].concat(reserva).filter(function (s) { return livre(s) && !repete(u, s) && preco[s] < preco[u] })[0]
    return d ? [u, d] : [u]
  }
  return { TETO: TETO, PRECO: PRECO, CALL: CALL, CODIGO: CODIGO, DENTRO: DENTRO, perfil: perfil, gestao: gestao, gesthor: gesthor, principal: principal, planoB: planoB, callExtra: callExtra,
    prontos: prontos, rec: rec, pos: pos, posLoja: posLoja, repete: repete, cadeia: cadeia }
})
