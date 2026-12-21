// Regras do funil (spec 114): quem vê qual oferta, em que ordem. Fonte única: o Raio-X, a tela depois da compra e o
// simulador (specs/114_estudo/sim_novo.js, que passa por todos os caminhos) leem este arquivo.
// Regra do Lucas (21/12/2026): a oferta principal e a segunda opção nunca passam do orçamento; só o upsell pode passar.
(function (raiz, f) {
  if (typeof module === 'object' && module.exports) module.exports = f()
  else raiz.RX_REGRAS = f()
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict'
  var TETO = { ate100: 100, ate1k: 1000, ate6k: 6000, ate15k: 15000, '15kmais': 1e9 }
  // o que não está no catálogo da loja (call, assinaturas)
  var PRECO = { individual: 5000, agentes: 4900, projeto: 12000, projetoBC: 12000, 'mentoria-whatsapp': 997, 'software-house': 9900,
    'gesthor-essencial': 129.9, 'gesthor-pro': 349.9, 'gesthor-avancado': 849.9, 'gesthor-empresa': 1299.9, recepcionista: 29.9, 'acompanhamento-mensal': 97, acompanhamento: 197 }
  var CALL = { individual: 1, agentes: 1, projeto: 1, projetoBC: 1 }
  // código-fonte e software house: só para quem disse que quer vender software ou conteúdo
  var CODIGO = { caixai: 1, 'caixai-sem-ia': 1, atende: 1, shape: 1, cortai: 1, 'software-house': 1 }
  var PRO = ['ia-no-seu-negocio', 'emissao-fiscal-ia', 'pix-boleto-api-bancaria', 'atendimento-omnicanal-ia', 'engenharia-de-ia', 'engenharia-de-dados', 'engenharia-software-ia', 'publicacao-apps-lojas', 'llm-proprio', 'edicao-de-video-ia', 'business-intelligence-ia', 'gateway-de-ia', 'automacao-de-navegador-ia', 'bancos-de-dados-rag', 'ia-sem-restricoes', 'producao-de-midia-ia', 'documentos-corporativos', 'carreira-ia', 'carreira-dados']
  // o que já vem dentro de cada pacote: ninguém paga duas vezes pela mesma coisa
  var DENTRO = { 'kit-dono-de-negocio': PRO.slice(0, 4), 'kit-dev-profissional': ['engenharia-de-ia', 'engenharia-software-ia', 'llm-proprio', 'gateway-de-ia', 'automacao-de-navegador-ia'],
    'kit-dados': ['engenharia-de-dados', 'business-intelligence-ia', 'bancos-de-dados-rag', 'carreira-dados'], 'kit-criador': ['edicao-de-video-ia', 'ia-sem-restricoes', 'producao-de-midia-ia'],
    'colecao-completa': PRO, 'pack-agentes': ['kit-agentes'], 'software-house': ['caixai', 'caixai-sem-ia'], caixai: ['caixai-sem-ia'] }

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

  function principal(r) {
    var i = r.investe, p = perfil(r)
    if (p === 'A') {
      if (i === 'ate1k') return (loja(r) && gestao(r) && gesthorCabe(r)) || 'mentoria-whatsapp'
      return { ate6k: 'individual', ate15k: 'agentes', '15kmais': 'projeto' }[i]
    }
    if (p === 'B') {
      if (i === 'ate100') return r.area === 'ti' ? 'claude-code' : em(r.area, ['vendas', 'atendimento']) ? 'kit-agentes' : 'automacao-de-navegador-ia'
      if (i === 'ate1k') return 'mentoria-whatsapp'
      if (i === 'ate15k' && r.objetivo === 'empresa' && r.dev !== 'sim') return 'agentes'
      return i === '15kmais' ? 'projetoBC' : 'individual'
    }
    if (i === 'ate100') return r.quer === 'conteudo' ? 'producao-de-midia-ia' : 'claude-code'
    if (i === 'ate1k') return 'mentoria-whatsapp'
    if (i === '15kmais') return 'projetoBC'
    if (em(r.quer, ['produto', 'softwarehouse'])) return i === 'ate15k' ? 'software-house' : 'caixai'
    return 'individual'
  }
  function planoB(r) {
    var i = r.investe, p = perfil(r)
    if (p === 'A') {
      if (i === 'ate1k') return principal(r) === 'mentoria-whatsapp' ? ((gestao(r) && gesthorCabe(r)) || 'kit-dono-de-negocio') : 'mentoria-whatsapp'
      if (tem(r, 'prospeccao')) return 'prospeccao-ia'
      return (gestao(r) && gesthorCabe(r)) || 'mentoria-whatsapp'
    }
    if (p === 'B') {
      if (i === 'ate100') return r.objetivo === 'cargo' && principal(r) !== 'kit-agentes' ? 'carreira-ia' : r.area === 'financeiro' ? 'documentos-corporativos' : 'prompts'
      return i === 'ate1k' ? kitDaArea(r) : 'colecao-completa'
    }
    if (i === 'ate100') return r.quer === 'conteudo' ? 'prompts' : 'kit-agentes'
    if (r.quer === 'conteudo') return i === 'ate1k' ? 'kit-criador' : 'cortai'
    if (i === 'ate1k') return r.quer === 'aprender' && r.hoje !== 'dev' ? 'pack-agentes' : 'kit-dev-profissional'
    if (em(r.quer, ['produto', 'softwarehouse'])) return { ate6k: 'caixai-sem-ia', ate15k: 'caixai', '15kmais': 'software-house' }[i]
    return 'mentoria-whatsapp'
  }
  // empresa grande que marcou pouco: compra pequena na tela, mas a conversa vale mais que a venda de R$ 997
  function callExtra(r) { return perfil(r) === 'A' && r.investe === 'ate1k' && em(r.fatura, ['ate1m', '1mmais']) }

  function prontos(r, preco) {
    var p = perfil(r), l = [], add = function (x) { l = l.concat(x || []) }
    if (p === 'A') {
      var D = { atendimento: 'atendimento-omnicanal-ia', vendas: 'pack-agentes', prospeccao: 'prospeccao-ia', compras: 'business-intelligence-ia', caixa: 'pix-boleto-api-bancaria', manual: 'automacao-de-navegador-ia', dados: 'business-intelligence-ia' }
      if (em(r.ramo, ['comercio', 'industria']) && r.investe !== 'ate1k' && tem(r, 'compras', 'manual')) add('visao-cameras')
      add((r.dores || []).map(function (d) { return D[d] })); add(['emissao-fiscal-ia', 'kit-dono-de-negocio', 'ia-no-seu-negocio', 'pack-agentes'])
    } else if (p === 'B') {
      if (r.dev === 'sim') add([TRAVA[r.trava], 'gateway-de-ia', 'engenharia-software-ia'])
      if (r.objetivo === 'cargo') add(em(r.area, ['financeiro', 'operacao']) ? 'carreira-dados' : 'carreira-ia')
      add({ ti: ['engenharia-de-ia', 'llm-proprio', 'gateway-de-ia'], financeiro: ['business-intelligence-ia', 'documentos-corporativos'], operacao: ['engenharia-de-dados', 'business-intelligence-ia', 'bancos-de-dados-rag'],
        vendas: ['pack-agentes', 'atendimento-omnicanal-ia'], atendimento: ['atendimento-omnicanal-ia', 'pack-agentes'] }[r.area] || ['documentos-corporativos', 'automacao-de-navegador-ia'])
      add('documentos-corporativos')
    } else {
      add({ produto: ['caixai-sem-ia', 'shape', 'atende', 'cortai'], softwarehouse: ['atende', 'shape', 'kit-dev-profissional'], producao: [TRAVA[r.trava], 'engenharia-software-ia', 'gateway-de-ia'],
        aprender: ['claude-code', 'engenharia-de-ia', 'carreira-ia'], conteudo: ['kit-criador', 'edicao-de-video-ia', 'producao-de-midia-ia', 'ia-sem-restricoes'] }[r.quer]); add('pack-agentes')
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
    return comprou === 'mentoria-whatsapp' || comprou === 'software-house' ? '' : 'acompanhamento-mensal' // quem já tem o Lucas do lado só ouve isso no fim
  }

  // depois da compra: [upsell, downsell]
  function pos(r, c, preco) {
    var p = perfil(r), barato = (preco[c] || PRECO[c]) <= 100
    if (c.indexOf('gesthor') === 0) return ['mentoria-whatsapp', 'pack-agentes']
    if (p === 'A') {
      var u = c === 'prospeccao-ia' ? 'mentoria-whatsapp' : tem(r, 'prospeccao') ? 'prospeccao-ia' : c === 'mentoria-whatsapp' ? 'kit-dono-de-negocio' : 'mentoria-whatsapp'
      return [u, c === 'kit-dono-de-negocio' || u === 'kit-dono-de-negocio' ? 'pack-agentes' : 'kit-dono-de-negocio']
    }
    if (p === 'B') {
      if (barato) return [kitDaArea(r), c === 'kit-agentes' ? 'documentos-corporativos' : 'pack-agentes']
      if (c === 'mentoria-whatsapp') return [kitDaArea(r), 'documentos-corporativos']
      return ['mentoria-whatsapp', 'pack-agentes']
    }
    if (r.quer === 'conteudo') return barato ? ['edicao-de-video-ia', 'ia-sem-restricoes'] : [c === 'cortai' ? 'mentoria-whatsapp' : 'cortai', c === 'kit-criador' ? 'pack-agentes' : 'kit-criador']
    if (barato) return ['kit-dev-profissional', 'engenharia-software-ia']
    if (c === 'software-house') return ['colecao-completa', 'pack-agentes']
    if (c === 'caixai') return ['atende', 'pack-agentes']
    if (c === 'caixai-sem-ia') return ['mentoria-whatsapp', 'pack-agentes']
    if (c === 'mentoria-whatsapp') return em(r.quer, ['produto', 'softwarehouse']) ? ['caixai-sem-ia', 'kit-dev-profissional'] : ['kit-dev-profissional', 'publicacao-apps-lojas']
    return ['mentoria-whatsapp', c === 'pack-agentes' ? 'claude-code' : 'pack-agentes']
  }
  // quem comprou direto na loja, sem fazer o Raio-X
  function posLoja(c, preco) {
    if (c.indexOf('gesthor') === 0) return ['mentoria-whatsapp', 'pack-agentes']
    var m = { 'mentoria-whatsapp': ['kit-dono-de-negocio', 'claude-code'], 'software-house': ['colecao-completa', 'pack-agentes'], 'pack-agentes': ['mentoria-whatsapp', 'claude-code'],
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
