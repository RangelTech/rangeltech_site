// Chat Raio-X de IA (spec 111 §18). Quiz com falas prontas; a IA (via /api/raiox/*) só ajusta a fala,
// entende texto livre e escreve "o que eu faria". Se a IA falhar, vale a fala pronta: o chat nunca para.
(function () {
  'use strict'
  var ZAP = '5562999671998'
  var $ = function (s, el) { return (el || document).querySelector(s) }
  var tela = $('#tela')
  var R = {}            // respostas (chaves curtas, vão para o servidor)
  var ROT = {}          // rótulo legível de cada resposta
  var hist = []         // pilha para "voltar"
  var selo = ''
  var provaVista = false
  var lead = { nome: '', whatsapp: '', email: '' }
  var oferta = null, numero = 0, passosIA = null
  var sessao = (function () {
    try { var s = sessionStorage.getItem('rx-sessao'); if (s) return s } catch (e) {}
    var n = (crypto.randomUUID ? crypto.randomUUID() : Date.now().toString(36) + Math.random().toString(36).slice(2, 12))
    try { sessionStorage.setItem('rx-sessao', n) } catch (e) {}
    return n
  })()
  var q = new URLSearchParams(location.search)
  var origem = { ref: document.referrer.slice(0, 160), aparelho: /iphone|ipad/i.test(navigator.userAgent) ? 'iPhone' : /android/i.test(navigator.userAgent) ? 'Android' : 'computador' }
  ;['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'ramo', 'fbclid'].forEach(function (k) { if (q.get(k)) origem[k] = q.get(k).slice(0, 120) })
  var rt = function (n, d, o) { try { return window.rt ? window.rt(n, d, o) : '' } catch (e) { return '' } }

  // ------------------------------------------------------------------ util
  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c] }) }
  function brl(v) { return 'R$ ' + Math.round(v).toLocaleString('pt-BR') }
  function fimMes() { var d = new Date(); return new Date(d.getFullYear(), d.getMonth() + 1, 0, 23, 59, 59) }
  function dataFim() { var f = fimMes(); return String(f.getDate()).padStart(2, '0') + '/' + String(f.getMonth() + 1).padStart(2, '0') }
  function espera(ms) { return new Promise(function (r) { setTimeout(r, ms) }) }
  function post(url, corpo, ms) {
    var ctl = window.AbortController ? new AbortController() : null
    var t = ctl ? setTimeout(function () { ctl.abort() }, ms || 8000) : 0
    return fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo), signal: ctl ? ctl.signal : undefined })
      .then(function (r) { clearTimeout(t); return r.json().catch(function () { return {} }).then(function (j) { if (!r.ok) { var e = new Error(j.detail || 'erro'); e.status = r.status; throw e } return j }) })
  }
  function ctx() { return { nome: lead.nome.split(' ')[0], perfil: ramoNome(), ramo: ROT.ramo || ROT.area || '', objetivo: ROT.objetivo || ROT.quer || '', respostas: ROT } }
  function ramoNome() { return { A: 'dono ou gestor de empresa', B: 'trabalha numa empresa', C: 'quer ganhar dinheiro com IA' }[R.perfil] || '' }

  // contador até o fim do mês
  function tic() {
    var s = Math.max(0, (fimMes() - new Date()) / 1000 | 0), D = s / 86400 | 0; s %= 86400
    var h = s / 3600 | 0; s %= 3600; var m = s / 60 | 0; s %= 60
    var t = D + 'd ' + String(h).padStart(2, '0') + 'h ' + String(m).padStart(2, '0') + 'm ' + String(s).padStart(2, '0') + 's'
    document.querySelectorAll('.cont').forEach(function (e) { e.textContent = t })
  }
  setInterval(tic, 1000)

  // ------------------------------------------------------------------ perguntas e falas prontas (§18.3 e §18.5)
  var INVESTE_A = [
    ['ate1k', 'Até R$ 1.000', 'Faixa de quem quer resultado rápido e sem risco. <b>É onde a maioria começa.</b>'],
    ['ate6k', 'Até R$ 6.000', 'Isso já resolve <b>uma dor inteira</b> da empresa, do começo ao fim.'],
    ['ate15k', 'Até R$ 15.000', 'Com isso dá para fazer <b>sob medida</b>, do jeito da sua operação.', 'Pronto para escalar'],
    ['15kmais', 'R$ 15 mil ou mais', 'Você está no grupo dos <b>3 em cada 100</b> que tratam IA como investimento, não como gasto.', 'Perfil de projeto', 'TOP 3%']
  ]
  var INVESTE_BC = [['ate100', 'Até R$ 100', 'Começar pequeno é inteligente. <b>Eu comecei assim também.</b>']].concat([
    ['ate1k', 'Até R$ 1.000', 'Faixa de quem quer resultado rápido e sem risco. <b>É onde a maioria começa.</b>'],
    ['ate6k', 'Até R$ 6.000', 'Com isso você já sai do básico e <b>monta algo de verdade</b>.'],
    ['ate15k', 'Até R$ 15.000', 'Com isso dá para ter <b>atenção individual</b> e ir bem mais rápido.', 'Perfil de alto nível'],
    ['15kmais', 'R$ 15 mil ou mais', 'Você está no grupo dos <b>3 em cada 100</b> que tratam IA como investimento, não como gasto.', 'Perfil de projeto', 'TOP 3%']
  ])
  var DORES = [
    ['atendimento', 'WhatsApp que ninguém dá conta'],
    ['vendas', 'Venda que escapa por falta de retorno'],
    ['compras', 'Estoque e compras no chute'],
    ['caixa', 'Não sei quanto vou faturar'],
    ['manual', 'Digitação, planilha e processo caro'],
    ['dados', 'Informação espalhada, cada uma num lugar']
  ]
  var FATURA = [
    ['ate20k', 'Até R$ 20 mil', 'Fase de crescer com pouco. Aqui a IA faz o papel do <b>funcionário que você ainda não contratou</b>.', 'Empresário em crescimento'],
    ['ate50k', 'R$ 20 a 50 mil', 'Você está no grupo que <b>mais cresce com IA</b>: empresa que já vende, mas ainda decide no feeling.', 'Empresário em crescimento', '7 EM CADA 10'],
    ['ate200k', 'R$ 50 a 200 mil', 'Empresa desse tamanho costuma perder <b>de 5% a 12% do faturamento</b> em processo manual. Guarda isso.', 'Empresário pronto para escalar'],
    ['ate1m', 'R$ 200 mil a 1 milhão', 'Nesse porte, cada ponto de margem vale <b>dezenas de milhares por ano</b>. A IA mira exatamente aí.', 'Empresário pronto para escalar'],
    ['1mmais', 'Mais de R$ 1 milhão', 'Operação grande: aqui um projeto de IA bem feito <b>se paga no primeiro trimestre</b>.', 'Operação de alto nível']
  ]
  function ops(lista) { return lista.map(function (o) { return { v: o[0], t: o[1], fb: o[2], selo: o[3], chip: o[4] } }) }

  var P = {
    perfil: { q: 'Quem é você?', ops: [
      { v: 'dono', t: 'Sou dono ou sócio', fb: 'Boa. Dono que procura IA antes do concorrente sai na frente. <b>7 em cada 10 empresas</b> ainda nem começaram.', selo: 'Empresário atento', chip: 'SAIU NA FRENTE' },
      { v: 'gestor', t: 'Sou diretor ou gestor', fb: 'Ótimo. Gestor que leva IA para dentro vira a peça mais importante da empresa. Só <b>2 em cada 10</b> fazem isso.', selo: 'Gestor estratégico' },
      { v: 'func', t: 'Trabalho numa empresa', fb: 'Gostei. Quem trabalha na empresa e já pensa em IA está <b>dois passos à frente</b> do resto do time.', selo: 'Profissional em ascensão' },
      { v: 'ganhar', t: 'Quero ganhar dinheiro com IA', fb: 'Boa. Nunca foi tão barato começar: hoje dá para vender IA com <b>menos de R$ 100</b> de ferramenta.', selo: 'Empreendedor de IA' }] },
    ramo: { q: 'Qual é o ramo da empresa?', ops: [
      { v: 'comercio', t: 'Comércio ou loja', fb: 'Comércio é onde a IA paga a conta mais rápido: <b>estoque, caixa e WhatsApp</b> viram dinheiro em semanas.' },
      { v: 'food', t: 'Restaurante, lanchonete ou delivery', fb: 'Food vive de margem apertada. Quem controla <b>desperdício e pedido</b> com IA ganha de 3 a 8 pontos de margem.' },
      { v: 'servico', t: 'Serviços: clínica, escritório, agência', fb: 'Em serviço, quem responde o cliente <b>em 5 minutos</b> leva o contrato. A IA faz isso até de madrugada.' },
      { v: 'oficina', t: 'Oficina ou autopeças', fb: 'Oficina perde dinheiro em <b>orçamento que não volta</b> e peça parada. A IA corre atrás de cada um.' },
      { v: 'industria', t: 'Indústria ou distribuidora', fb: 'Indústria e distribuidora têm o maior ganho: <b>compras e previsão de demanda</b> com IA mudam o caixa.' },
      { v: 'outro', t: 'Outro', fb: 'Todo ramo tem processo repetitivo. É ali que a IA entra primeiro, <b>em qualquer negócio</b>.' }] },
    fatura: { q: 'Quanto a empresa fatura por mês?', sub: 'Mais ou menos. Isso fica só entre a gente.', ops: ops(FATURA) },
    investeA: { chave: 'investe', q: 'Quanto você investiria para resolver isso de vez?', sub: 'Para eu te mostrar o caminho certo, sem empurrar nada.', ops: ops(INVESTE_A) },
    dores: { q: 'Onde o dinheiro escapa hoje?', sub: 'Marque quantas quiser.', multi: true, ops: ops(DORES) },
    perda: { q: 'Quanto você acha que perde por mês com isso?', sub: 'Chute honesto. Quase todo mundo erra para menos.', ops: [
      { v: 'ate2k', t: 'Até R$ 2 mil', m: 1500 }, { v: 'ate10k', t: 'R$ 2 a 10 mil', m: 6000 }, { v: 'ate50k', t: 'R$ 10 a 50 mil', m: 25000 },
      { v: '50kmais', t: 'Mais de R$ 50 mil', m: 60000 },
      { v: 'naosei', t: 'Não faço ideia', fb: 'Normal: <b>9 em cada 10</b> donos não sabem. Eu calculo para você no resultado.' }] },
    objetivo: { q: 'O que você quer com IA?', ops: [
      { v: 'empresa', t: 'Melhorar a empresa onde trabalho', fb: 'Esse é o perfil mais raro: o funcionário que <b>vira dono do problema</b>. É assim que se vira sócio.', selo: 'Futuro sócio' },
      { v: 'cargo', t: 'Subir de cargo e de salário', fb: 'Você tem perfil de quem sobe. Quem domina IA vira insubstituível, e <b>só 1 em cada 10</b> já domina.', selo: 'Perfil de quem sobe', chip: '1 EM CADA 10' },
      { v: 'fora', t: 'Ganhar dinheiro por fora', fb: 'Boa. Renda extra com IA é o caminho mais rápido hoje: <b>dá para começar à noite</b>, sem largar o emprego.', selo: 'Empreendedor de IA' }] },
    area: { q: 'Em que área você trabalha?', ops: [
      { v: 'vendas', t: 'Vendas' }, { v: 'financeiro', t: 'Financeiro' }, { v: 'operacao', t: 'Operação ou logística' },
      { v: 'ti', t: 'TI ou sistemas', fb: 'TI é quem decide se a IA da empresa <b>vai para o ar ou fica no PowerPoint</b>.' },
      { v: 'atendimento', t: 'Atendimento' }, { v: 'outra', t: 'Outra' }],
      fb: 'Essa é uma das áreas que <b>mais mudam com IA</b> até 2027. Quem chega primeiro vira a referência.' },
    dev: { q: 'Você já fez algum sistema com IA que quer pôr no ar?', ops: [
      { v: 'sim', t: 'Sim, já fiz e quero pôr no ar', fb: '<b>9 em cada 10</b> sistemas feitos com IA nunca chegam em produção. Você já passou da parte mais difícil.', selo: 'Construtor', chip: 'PARTE DIFÍCIL FEITA' },
      { v: 'nao', t: 'Ainda não', fb: 'Tranquilo. O caminho é o mesmo: <b>resolver um problema real</b> da empresa primeiro.' }] },
    trava: { q: 'O que trava hoje?', ops: [
      { v: 'deploy', t: 'Servidor e deploy' }, { v: 'banco', t: 'Banco de dados e login' }, { v: 'pagamento', t: 'Pagamento' },
      { v: 'seguranca', t: 'Segurança' }, { v: 'ninguem', t: 'Está no ar, mas ninguém usa' }],
      fb: 'Isso é exatamente o que separa projeto de produto. <b>Tem método para isso</b>, e eu uso todo dia.' },
    fatura_empresa: { q: 'Quanto a empresa fatura, mais ou menos?', ops: ops(FATURA).map(function (o) { return { v: o.v, t: o.t } }).concat([{ v: 'naosei', t: 'Não sei' }]),
      fb: 'Boa. Isso me ajuda a calcular <b>quanto a empresa deixa na mesa</b> por não usar IA.' },
    doresB: { chave: 'dores', q: 'Onde a empresa mais perde?', sub: 'Marque quantas quiser.', multi: true, ops: ops(DORES) },
    hoje: { q: 'Hoje você é:', ops: [
      { v: 'clt', t: 'CLT', fb: 'Muita gente que vende IA hoje começou CLT. <b>O salário banca o começo</b>, sem risco.' },
      { v: 'autonomo', t: 'Autônomo ou freela', fb: 'Autônomo que usa IA <b>atende 3 vezes mais cliente</b> no mesmo tempo.' },
      { v: 'dev', t: 'Dev ou agência', fb: 'Dev com IA hoje <b>entrega em dias o que levava meses</b>. Você está no lugar certo.', selo: 'Construtor' },
      { v: 'negocio', t: 'Tenho um negócio', fb: 'Ótimo. Quem já tem negócio <b>vende IA para a própria base</b> de clientes primeiro.' }] },
    quer: { q: 'O que você quer?', ops: [
      { v: 'aprender', t: 'Aprender a fazer', fb: 'Aprender do jeito certo economiza <b>meses de tentativa e erro</b>.' },
      { v: 'producao', t: 'Já fiz um sistema com IA e quero pôr no ar', fb: '<b>9 em cada 10</b> sistemas feitos com IA nunca chegam em produção. Você já passou da parte mais difícil.', selo: 'Construtor', chip: 'PARTE DIFÍCIL FEITA' },
      { v: 'softwarehouse', t: 'Ter minha software house', fb: 'Você pensa como empresário. Quem vende software com IA hoje <b>cobra recorrência, não hora</b>.', selo: 'Dono de software house' },
      { v: 'produto', t: 'Ter um produto pronto para vender já', fb: 'Produto pronto é o atalho: você <b>pula a parte de construir</b> e vai direto para a venda.', selo: 'Empreendedor de IA' }] },
    usa_ia: { q: 'Já programa ou usa IA no dia a dia?', ops: [
      { v: 'nunca', t: 'Nunca', fb: 'Melhor assim: você <b>aprende do jeito certo</b>, sem vício.' },
      { v: 'pouco', t: 'Um pouco', fb: 'Já tem a base. Agora é <b>transformar isso em dinheiro</b>.' },
      { v: 'bastante', t: 'Bastante', fb: 'Então você está mais perto do que imagina. <b>Falta o método de venda</b>.', selo: 'Construtor' }] },
    prazo: { q: 'Em quanto tempo quer o primeiro cliente?', ops: [
      { v: '30d', t: 'Em 30 dias', fb: 'Dá. Quem segue o método fecha o <b>primeiro cliente em 30 dias</b>, em média.', chip: 'MODO ACELERADO' },
      { v: '90d', t: 'Em 90 dias', fb: 'Prazo realista. Em 90 dias dá para ter <b>cliente e recorrência</b>.' },
      { v: 'sempressa', t: 'Sem pressa', fb: 'Sem pressa também funciona, desde que <b>comece agora</b>.' }] },
    investeBC: { chave: 'investe', q: 'Quanto dá para investir em você agora?', sub: 'Para eu te mostrar o caminho certo, sem empurrar nada.', ops: ops(INVESTE_BC) }
  }
  Object.keys(P).forEach(function (id) { P[id].id = id; P[id].chave = P[id].chave || id })

  // sequência de perguntas pelo que já foi respondido (§18.3)
  function seq() {
    if (!R.perfil) return ['perfil']
    if (R.perfil === 'A') return ['perfil', 'ramo', 'fatura', 'investeA', 'dores', 'perda']
    if (R.perfil === 'B' && R.objetivo !== 'fora') {
      var b = ['perfil', 'objetivo', 'area']
      if (R.area === 'ti') { b.push('dev'); if (R.dev === 'sim') return b.concat(['trava', 'investeBC']) }
      return b.concat(['fatura_empresa', 'doresB', 'investeBC'])
    }
    var c = R.perfil === 'B' ? ['perfil', 'objetivo'] : ['perfil', 'hoje']
    return c.concat(['quer', R.quer === 'producao' ? 'trava' : 'usa_ia', 'prazo', 'investeBC'])
  }
  function respondida(id) { var k = P[id].chave; return R[k] != null && !(Array.isArray(R[k]) && !R[k].length) }
  function proxima() { var s = seq(); for (var i = 0; i < s.length; i++) if (!respondida(s[i])) return s[i]; return null }
  // total estável na barra: 7 telas (6 perguntas + contato); só cresce se o caminho for mais longo
  function contagem() { var s = seq(), n = 0; s.forEach(function (id) { if (respondida(id)) n++ }); return { feitas: n, total: Math.max(7, n + 1), resta: s.length - n } }

  // ------------------------------------------------------------------ telas
  function mostra(html) { tela.innerHTML = html; tela.classList.remove('aparece'); void tela.offsetWidth; tela.classList.add('aparece'); window.scrollTo(0, 0) }
  function seloHtml() { return selo ? '<span class="selo" id="selo"><i></i>' + esc(selo) + '</span>' : '<span></span>' }
  function sobeSelo(novo) {
    if (!novo || novo === selo) return
    selo = novo
    var s = $('#selo')
    if (s) { s.innerHTML = '<i></i>' + esc(selo); s.classList.remove('sobe'); void s.offsetWidth; s.classList.add('sobe') }
    else { var m = $('.meta'); if (m && m.lastElementChild) m.lastElementChild.outerHTML = seloHtml(); $('#selo') && $('#selo').classList.add('sobe') }
  }

  function abertura() {
    mostra('<div class="faixa"><span>Grátis só até ' + dataFim() + '</span><b class="cont">--</b></div>' +
      '<div class="ab-hero" role="img" aria-label="Lucas Rangel"></div>' +
      '<div class="ab-tx"><span class="selo"><i></i>Raio-X de IA da sua empresa</span>' +
      '<h1>Descubra quanto dinheiro você <em>perde no escuro</em>.</h1>' +
      '<div class="de"><s>R$ 997</s> &nbsp;<b>R$ 0 até o fim do mês</b> · 2 minutos</div>' +
      '<div class="fala"><button class="av p" type="button" data-gaveta aria-label="Quem é o Lucas"></button><p><b>Essa conversa é com a minha IA.</b> Eu treinei ela para falar igual eu. Imagina o que eu faço na sua empresa.</p></div></div>' +
      '<div class="ab-acao"><button class="btn ouro" id="comecar" type="button">Começar meu Raio-X</button><p class="mini">7 perguntas · sem cadastro no começo</p></div>')
    tic()
    $('#comecar').onclick = function () { rt('StartQuiz', { origem: origem.utm_source || origem.ref || 'direto' }, { servidor: true }); pergunta('perfil') }
  }

  var atual = null
  function pergunta(id, pre) {
    atual = P[id]
    var marcado = pre !== undefined ? pre : R[atual.chave]
    var c = contagem(), pct = Math.round(c.feitas / c.total * 100)
    var fraseTopo = c.feitas === 0 ? 'Bora lá. Primeiro, me conta:' : (R.perfil && c.resta === 1 && (R.perfil !== 'B' || R.area !== 'ti' || R.dev) ? 'Última antes do resultado:' : ['Agora me fala uma coisa:', 'Boa. Próxima:', 'Continua comigo:', 'Isso me ajuda muito. Agora:'][c.feitas % 4])
    var opsHtml = atual.ops.map(function (o) {
      var sel = atual.multi ? (marcado || []).indexOf(o.v) >= 0 : marcado === o.v
      return '<button type="button" class="op' + (sel ? ' sel' : '') + '" data-v="' + o.v + '">' + esc(o.t) + '</button>'
    }).join('')
    mostra('<div class="meta"><span>Pergunta ' + (c.feitas + 1) + ' de ' + c.total + '</span>' + seloHtml() + '</div>' +
      '<div class="prog"><i style="width:' + Math.max(4, pct) + '%"></i></div>' +
      '<div class="fala" style="margin:14px 0 0"><button class="av p" type="button" data-gaveta aria-label="Quem é o Lucas"></button><div class="bal">' + fraseTopo + '</div></div>' +
      '<h2 class="q">' + esc(atual.q) + (atual.sub ? '<small>' + esc(atual.sub) + '</small>' : '') + '</h2>' +
      '<div class="ops" id="ops">' + opsHtml + '</div>' +
      (atual.multi ? '<button type="button" class="btn ouro seguir" id="pronto" disabled>Pronto</button>' : '') +
      '<form class="livre" id="livre"><input id="livre-t" maxlength="300" placeholder="ou escreve do seu jeito" aria-label="Responder com suas palavras"><button aria-label="Enviar">&#8594;</button></form>' +
      '<div id="fb"></div>' +
      (hist.length ? '<p class="mini" style="margin-top:14px"><a href="#" id="voltar">voltar</a></p>' : ''))
    var caixa = $('#ops')
    caixa.addEventListener('click', function (e) {
      var b = e.target.closest('.op'); if (!b || caixa.classList.contains('travado')) return
      if (atual.multi) {
        b.classList.toggle('sel')
        $('#pronto').disabled = !caixa.querySelector('.sel')
        return
      }
      escolhe([b.getAttribute('data-v')])
    })
    if (atual.multi) {
      $('#pronto').disabled = !caixa.querySelector('.sel')
      $('#pronto').onclick = function () { escolhe([].map.call(caixa.querySelectorAll('.sel'), function (b) { return b.getAttribute('data-v') })) }
    }
    $('#livre').onsubmit = function (e) { e.preventDefault(); livre($('#livre-t').value.trim()) }
    var v = $('#voltar'); if (v) v.onclick = function (e) { e.preventDefault(); voltar() }
  }

  function voltar() {
    var h = hist.pop(); if (!h) return
    var antes = h.id === 'perfil' ? R.quem : R[P[h.id].chave]
    R = h.R; ROT = h.ROT; selo = h.selo
    pergunta(h.id, antes)
  }

  function fbDe(p, vals) {
    if (p.chave === 'dores') {
      if (vals.indexOf('caixa') >= 0) return { fb: 'Não saber quanto vai faturar é o mais comum: <b>8 em cada 10</b> donos estão assim. E é aí que a IA paga a conta mais rápido.', chip: 'ACHEI ONDE MEXER' }
      if (vals.length >= 3) return { fb: 'Várias frentes vazando ao mesmo tempo. A boa notícia: <b>uma IA bem feita fecha várias</b> de uma vez.', chip: 'ACHEI ONDE MEXER' }
      return { fb: 'Isso é mais comum do que parece: <b>8 em cada 10</b> empresas perdem dinheiro exatamente aí.' }
    }
    var o = p.ops.filter(function (x) { return x.v === vals[0] })[0] || {}
    if (p.chave === 'perda' && o.m) return { fb: 'Isso dá <b>' + brl(o.m * 12) + ' por ano</b>. Guarda esse número, ele vai aparecer no seu resultado.' }
    return { fb: o.fb || p.fb || 'Anotado. <b>Isso muda o caminho</b> que eu vou te mostrar.', selo: o.selo, chip: o.chip }
  }

  function escolhe(vals, textoIA) {
    var p = atual
    hist.push({ id: p.id, R: JSON.parse(JSON.stringify(R)), ROT: JSON.parse(JSON.stringify(ROT)), selo: selo })
    var rotulos = vals.map(function (v) { var o = p.ops.filter(function (x) { return x.v === v })[0]; return o ? o.t : v })
    if (p.id === 'perfil') R.perfil = { dono: 'A', gestor: 'A', func: 'B', ganhar: 'C' }[vals[0]], R.quem = vals[0]
    else R[p.chave] = p.multi ? vals : vals[0]
    ROT[p.chave === 'perfil' ? 'perfil' : p.chave] = rotulos.join(', ')
    var caixa = $('#ops'); caixa.classList.add('travado')
    caixa.querySelectorAll('.op').forEach(function (b) { b.classList.toggle('sel', vals.indexOf(b.getAttribute('data-v')) >= 0); b.disabled = true })
    var pr = $('#pronto'); if (pr) pr.remove()
    var lv = $('#livre'); if (lv) lv.remove()
    var c = contagem()
    rt('RaioXPasso', { passo: c.feitas, pergunta: p.chave, resposta: String(R[p.chave] || '').slice(0, 60), ramo: R.perfil })
    post('/api/raiox/progresso', { sessao: sessao, passo: c.feitas, perfil: R.perfil, respostas: R, origem: origem }, 6000).catch(function () {})
    var f = fbDe(p, vals)
    feedback(textoIA || f.fb, f, !textoIA && c.feitas >= 3)
  }

  function feedback(base, f, usaIA) {
    var fb = $('#fb')
    fb.className = 'fb'
    fb.innerHTML = '<div class="av p"></div><div class="bal dig aparece"><i></i><i></i><i></i></div>'
    var t0 = Date.now()
    var pIA = usaIA ? post('/api/raiox/fala', { base: base.replace(/<[^>]+>/g, ''), contexto: ctx() }, 2600).then(function (j) { return j.texto }).catch(function () { return '' }) : Promise.resolve('')
    Promise.all([pIA, espera(700 + Math.random() * 500)]).then(function (r) {
      var txt = r[0] && r[0].length > 20 ? esc(r[0]) : base
      fb.innerHTML = '<div class="av p"></div><div class="bal aparece">' + txt + (f.chip ? '<br><span class="chip">' + esc(f.chip) + '</span>' : '') + '</div>'
      sobeSelo(f.selo)
      var b = document.createElement('button')
      b.type = 'button'; b.className = 'btn ouro seguir aparece'; b.textContent = proxima() ? 'Continuar' : 'Ver meu resultado'
      b.onclick = avancar
      fb.insertAdjacentElement('afterend', b)
      b.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
      void t0
    })
  }

  function avancar() {
    var c = contagem()
    if (!provaVista && c.feitas >= 3 && proxima()) { provaVista = true; return prova() }
    var id = proxima()
    if (id) return pergunta(id)
    analisando()
  }

  // tela de prova (Cariani): print de cliente já publicado ou número grande
  function prova() {
    var img = { comercio: '04_mercadinho_rogerio', food: '05_lanchonete_aline', servico: '01_clinica_carla', oficina: '06_autocenter_sergio', industria: '02_distribuidora_marcelo', outro: '03_contabilidade_patricia' }[R.ramo]
    var html
    if (R.perfil === 'A') html = '<div class="grande">+R$ 2,1 mi</div><h2>analisados em empresas como a sua</h2><p>Gente que estava no mesmo ponto que você, respondendo essas mesmas perguntas.</p>' +
      '<img src="/funil/provas/' + (img || '01_clinica_carla') + '.webp" alt="Mensagem de cliente no WhatsApp" width="1040" height="1100"><p class="quem">mensagem real de cliente, publicada com autorização</p>'
    else if (R.perfil === 'B' && R.objetivo !== 'fora') html = '<div class="grande">1 em 10</div><h2>domina IA dentro da empresa</h2><p>Você está virando esse 1. E é ele que o chefe chama quando o assunto é importante.</p>' +
      '<img src="/funil/provas/08_agentes_fabio.webp" alt="Mensagem de cliente no WhatsApp" width="1040" height="996"><p class="quem">mensagem real de aluno, publicada com autorização</p>'
    else html = '<div class="grande">30 dias</div><h2>até o primeiro cliente</h2><p>É a média de quem segue o método do começo ao fim, sem pular etapa.</p>' +
      '<img src="/funil/provas/09_claude_code_renata.webp" alt="Mensagem de aluna no WhatsApp" width="1040" height="960"><p class="quem">mensagem real de aluna, publicada com autorização</p>'
    mostra('<div class="meta"><span>Você está indo bem</span>' + seloHtml() + '</div><div class="prova">' + html + '</div><button class="btn ouro" type="button" id="seg">Continuar meu Raio-X</button>')
    rt('RaioXProva', { ramo: R.perfil })
    $('#seg').onclick = function () { pergunta(proxima()) }
  }

  // texto livre → IA encaixa numa opção ou responde a dúvida
  function livre(texto) {
    if (!texto) return
    var p = atual, fb = $('#fb')
    fb.className = 'fb'
    fb.innerHTML = '<div class="av p"></div><div class="bal dig aparece"><i></i><i></i><i></i></div>'
    rt('RaioXLivre', { pergunta: p.chave })
    post('/api/raiox/livre', { pergunta: p.q, opcoes: p.ops.map(function (o) { return o.t }), texto: texto, contexto: ctx() }, 8000).then(function (j) {
      if (j.opcao != null && p.ops[j.opcao]) {
        $('#livre-t').value = ''
        var v = p.ops[j.opcao].v
        return escolhe(p.multi ? [v] : [v], j.texto ? esc(j.texto) : '')
      }
      var quem = /quem|golpe|confi|verdade|real|lucas/i.test(texto)
      fb.innerHTML = '<div class="av p"></div><div class="bal aparece">' + esc(j.texto || 'Boa pergunta. Toca numa das opções aí em cima que eu te explico tudo no resultado.') +
        (quem ? '<br><button type="button" class="rx-chip" data-gaveta style="margin-top:8px">Ver quem é o Lucas</button>' : '') + '</div>'
    }).catch(function () {
      fb.innerHTML = '<div class="av p"></div><div class="bal aparece">Não peguei direito. Toca na opção mais perto do que você quis dizer, que eu sigo daqui.</div>'
    })
  }

  // ------------------------------------------------------------------ roteador (§18.4)
  var OFERTAS = {
    projeto: { tipo: 'Raio-X grátis + projeto sob medida', h: 'Eu construo a IA da sua empresa', p: 'Na call de 30 minutos eu faço o Raio-X ao vivo e te mostro o projeto: o que a IA assume, em quanto tempo e quanto volta. Feito por mim e pela minha equipe.', call: true, pdf: 'A' },
    agentes: { tipo: 'Raio-X grátis + agentes sob medida', h: 'Agentes de IA feitos para a sua operação', p: 'Na call eu faço o Raio-X ao vivo e te mostro quais agentes resolvem primeiro onde o dinheiro escapa, com prazo e retorno.', call: true },
    individual: { tipo: 'Mentoria individual', h: 'Mentoria individual comigo', p: 'Vaga com atenção individual. Eu converso com você antes para ver se faz sentido, e na call já faço o Raio-X da sua situação.', call: true },
    projetoBC: { tipo: 'Projeto sob medida', h: 'Eu construo o seu sistema sob medida', p: 'Na call eu entendo o que você quer construir e te mostro o projeto: escopo, prazo e como ele começa a dar dinheiro.', call: true },
    gesthor: { tipo: 'Sistema com IA para a sua empresa', h: 'Gesthor: caixa, estoque, nota e WhatsApp com IA', p: 'O sistema que eu criei para comércio: vende, controla o estoque, emite nota e a IA te avisa onde o dinheiro está escapando.', preco: 'R$ 129,90', de: '', unid: 'por mês · teste 3 dias grátis', slug: 'gesthor-essencial-teste', cta: 'Começar meu teste de 3 dias', pos: 'Depois da assinatura, o Kit 3 agentes de IA sai por R$ 47 com 1 clique.' },
    recepcionista: { tipo: 'Atendimento com IA', h: 'Recepcionista de IA no seu WhatsApp', p: 'Responde, agenda e tira dúvida do seu cliente 24 horas, com o jeito da sua empresa. Você só entra quando precisa.', preco: 'R$ 29,90', unid: 'por mês · a partir de', link: '/ofertas/recepcionista/', cta: 'Ver os planos' },
    claude: { tipo: 'Comece hoje', h: 'Claude Code: do zero ao sistema no ar', p: 'O passo a passo que eu uso para construir sistema com IA, do primeiro comando até o sistema funcionando.', preco: 'R$ 97', de: 'R$ 297', unid: 'acesso na hora', slug: 'claude-code', cta: 'Quero o Claude Code', bump: { t: 'Leve junto: 100 prompts que fazem o trabalho da equipe', v: '+ R$ 27' } },
    mentoria: { tipo: 'Mentoria no WhatsApp', h: 'Mentoria comigo no WhatsApp', p: 'Você monta a sua IA comigo, tirando dúvida direto no WhatsApp. Travou, manda o print, eu destravo.', preco: 'R$ 997', de: 'R$ 1.997', unid: 'ou 12x de R$ 99,70', slug: 'mentoria-whatsapp', cta: 'Quero a mentoria', bump: { t: 'Leve junto: Pack 9 agentes de IA prontos', v: '+ R$ 197' } },
    caixai: { tipo: 'Produto pronto para vender', h: 'Código do Caixaí com a sua marca', p: 'O sistema de gestão com IA que já roda em loja de verdade, com o código-fonte e a instalação, para você vender como seu.', preco: 'R$ 5.990', unid: 'ou R$ 2.490 sem a IA', slug: 'caixai', cta: 'Quero o código', bump: { t: 'Leve junto: Pack 9 agentes de IA prontos', v: '+ R$ 197' }, alt: { t: 'Prefiro a versão sem IA (R$ 2.490)', slug: 'caixai-sem-ia' } },
    softwarehouse: { tipo: 'Software house pronta', h: 'Sua software house pronta para vender', p: 'Código dos sistemas, a sua marca, mentoria comigo e os primeiros contatos para você começar a vender.', preco: 'R$ 9.900', unid: 'em até 12x', slug: 'software-house', cta: 'Quero minha software house', pos: 'Depois da compra, o acompanhamento de 60 dias no WhatsApp sai por R$ 197 com 1 clique.' }
  }
  var GRANDES = ['compras', 'caixa', 'manual', 'dados']
  function rotear() {
    var inv = R.investe
    if (R.perfil === 'A') {
      if (inv === '15kmais') return 'projeto'
      var grande = (R.dores || []).some(function (d) { return GRANDES.indexOf(d) >= 0 })
      if (inv === 'ate15k' || (['ate200k', 'ate1m', '1mmais'].indexOf(R.fatura) >= 0 && grande)) return 'agentes'
      if ((R.dores || []).length === 1 && R.dores[0] === 'atendimento') return 'recepcionista'
      if (['comercio', 'food', 'oficina'].indexOf(R.ramo) >= 0) return 'gesthor'
      if ((R.dores || []).indexOf('atendimento') >= 0 && R.ramo === 'servico') return 'recepcionista'
      return 'mentoria'
    }
    if (inv === '15kmais') return 'projetoBC'
    if (inv === 'ate100') return 'claude'
    if (inv === 'ate1k') return 'mentoria'
    var c = R.perfil === 'C' || R.objetivo === 'fora'
    if (c && R.quer === 'produto') return 'caixai'
    if (c && R.quer === 'softwarehouse') return inv === 'ate15k' ? 'softwarehouse' : 'caixai'
    return 'individual'
  }

  // número do resultado (§18.7): A/B perda por ano; C quanto pode faturar por mês
  var MEIO_FAT = { ate20k: 15000, ate50k: 35000, ate200k: 110000, ate1m: 450000, '1mmais': 1500000, naosei: 80000 }
  var MEIO_PERDA = { ate2k: 1500, ate10k: 6000, ate50k: 25000, '50kmais': 60000 }
  function calcula() {
    if (R.perfil === 'A') {
      // perda informada: o mesmo número que a fala prometeu ("ele vai aparecer no seu resultado")
      if (MEIO_PERDA[R.perda]) return { tipo: 'perda', v: MEIO_PERDA[R.perda] * 12 }
      var m = MEIO_FAT[R.fatura] * 0.08 * (1 + Math.min((R.dores || []).length, 4) * 0.05)
      return { tipo: 'perda', v: Math.round(m * 12 / 100) * 100 }
    }
    if (R.perfil === 'B' && R.objetivo !== 'fora' && R.dev !== 'sim') {
      var f = MEIO_FAT[R.fatura_empresa] || 80000
      return { tipo: 'perda', v: Math.round(f * (0.04 + Math.min((R.dores || []).length, 4) * 0.01) * 12 / 100) * 100 }
    }
    var base = { aprender: 4000, producao: 6000, softwarehouse: 15000, produto: 8000 }[R.quer] || 5000
    base *= { nunca: 0.6, pouco: 1, bastante: 1.4 }[R.usa_ia] || 1.1
    base *= { ate100: 0.5, ate1k: 0.8, ate6k: 1, ate15k: 1.3, '15kmais': 2 }[R.investe] || 1
    return { tipo: 'ganho', v: Math.max(2500, Math.round(base / 100) * 100) }
  }
  function passosPadrao(k) {
    var d = {
      projeto: ['Mapear onde o dinheiro escapa, com os números da sua operação', 'Colocar a IA no processo que mais perde, medindo o ganho toda semana', 'Expandir para as outras áreas com o que já se pagou'],
      agentes: ['Escolher o processo que mais perde dinheiro hoje', 'Colocar um agente nele, ligado aos seus sistemas e ao WhatsApp', 'Medir o ganho no primeiro mês e só então ampliar'],
      gesthor: ['Colocar caixa, estoque e nota num lugar só', 'Deixar a IA avisar o que está parado e o que está faltando', 'Usar a previsão de vendas para comprar certo'],
      recepcionista: ['Ligar a IA no WhatsApp da empresa com as suas respostas', 'Deixar ela agendar e responder 24 horas', 'Entrar só nas conversas que valem dinheiro'],
      claude: ['Instalar o Claude Code e fazer o primeiro sistema simples', 'Resolver um problema real seu ou da empresa com ele', 'Mostrar o resultado e cobrar por isso'],
      mentoria: ['Escolher um problema real para resolver com IA', 'Montar a solução comigo, passo a passo, no WhatsApp', 'Colocar para rodar e mostrar o resultado'],
      individual: ['Entender exatamente onde você está e aonde quer chegar', 'Montar um plano individual, com o que fazer em cada semana', 'Executar com acompanhamento direto comigo'],
      projetoBC: ['Desenhar o sistema e o que ele precisa fazer para dar dinheiro', 'Construir com a minha equipe, com entregas semanais', 'Colocar no ar e te ensinar a operar e vender'],
      caixai: ['Pegar o sistema pronto, com a sua marca', 'Instalar no primeiro cliente com o meu passo a passo', 'Vender para a próxima loja com a mesma receita'],
      softwarehouse: ['Começar com a software house montada e a sua marca', 'Fechar os primeiros clientes com os contatos que vêm junto', 'Crescer com recorrência mensal, não com hora']
    }
    return d[k] || d.mentoria
  }

  function analisando() {
    var k = rotear(); oferta = OFERTAS[k]; oferta.k = k
    var n = calcula(); numero = n
    rt('RaioXAnalise', { ramo: R.perfil, oferta: k })
    post('/api/raiox/progresso', { sessao: sessao, passo: 99, perfil: R.perfil, respostas: R, oferta: k, origem: origem, concluiu: true }, 6000).catch(function () {})
    var pIA = post('/api/raiox/resultado', { contexto: ctx(), oferta: oferta.tipo + ': ' + oferta.h + (oferta.call ? ' (call grátis de 30 minutos comigo)' : ' (compra direta no site, sem call)') }, 10000).then(function (j) { return j.passos || [] }).catch(function () { return [] })
    var linhas = R.perfil === 'A' ? ['Lendo seu faturamento', 'Comparando com empresas do seu ramo', 'Somando onde o dinheiro escapa', 'Montando o que eu faria no seu lugar']
      : R.perfil === 'B' && R.objetivo !== 'fora' ? ['Lendo o seu momento', 'Comparando com quem já sobe com IA', 'Calculando quanto a empresa deixa na mesa', 'Montando o que eu faria no seu lugar']
        : ['Lendo o seu momento', 'Comparando com quem já ganha com IA', 'Calculando quanto você pode faturar', 'Montando o que eu faria no seu lugar']
    mostra('<div class="anl"><div class="anel"><svg width="156" height="156"><circle cx="78" cy="78" r="68" stroke="#1F1F26" stroke-width="7" fill="none"/><circle id="arco" cx="78" cy="78" r="68" stroke="url(#g)" stroke-width="7" fill="none" stroke-linecap="round" stroke-dasharray="428" stroke-dashoffset="428"/><defs><linearGradient id="g"><stop offset="0" stop-color="#8A5A1C"/><stop offset="1" stop-color="#F2D27A"/></linearGradient></defs></svg><b id="pct">0%</b></div>' +
      '<div class="passos">' + linhas.map(function (l) { return '<div class="passo"><i></i>' + l + '</div>' }).join('') + '</div></div>')
    var arco = $('#arco'), pct = $('#pct'), ps = [].slice.call(document.querySelectorAll('.passos .passo')), p = 0, t0 = Date.now()
    var id = setInterval(function () {
      p = Math.min(100, Math.round((Date.now() - t0) / 38))
      arco.style.strokeDashoffset = 428 - 428 * p / 100; pct.textContent = p + '%'
      ps.forEach(function (e, i) { var lim = (i + 1) * 25; e.className = 'passo' + (p >= lim ? ' ok' : p >= lim - 25 ? ' ag' : '') })
      if (p >= 100) {
        clearInterval(id)
        Promise.race([pIA, espera(5500).then(function () { return [] })]).then(function (ps2) {
          passosIA = ps2 && ps2.length === 3 ? ps2 : passosPadrao(k)
          captura()
        })
      }
    }, 55)
  }

  function numeroHtml() {
    return numero.tipo === 'perda'
      ? '<p class="ola">' + (lead.nome ? esc(lead.nome.split(' ')[0]) + ', s' : 'S') + 'ua empresa deixa de ganhar</p><div class="num perda" id="num">R$ 0</div><p class="num-sub">por ano, pelo que você me contou</p>'
      : '<p class="ola">' + (lead.nome ? esc(lead.nome.split(' ')[0]) + ', v' : 'V') + 'ocê pode faturar</p><div class="num ganho" id="num">R$ 0</div><p class="num-sub">por mês com IA, pelo que você me contou</p>'
  }

  function captura() {
    var nomeTit = R.perfil === 'C' || R.objetivo === 'fora' ? 'Seu Raio-X está pronto' : 'Seu Raio-X está pronto'
    mostra('<div class="meta"><span>Último passo</span>' + seloHtml() + '</div>' +
      '<div class="borrado"><div class="dentro">' + numeroHtml().replace('R$ 0', brl(numero.v)) + '<div class="card" style="margin-top:12px"><h3>O que eu faria no seu lugar</h3><div class="lista"><div>' + passosIA.map(esc).join('</div><div>') + '</div></div></div></div></div>' +
      '<h2 class="q" style="margin-top:0">' + nomeTit + '. Para onde eu mando?</h2>' +
      '<form id="cap" novalidate><div class="campo"><label for="c-nome">Seu nome</label><input id="c-nome" autocomplete="name" maxlength="80" required></div>' +
      '<div class="campo"><label for="c-zap">Seu WhatsApp com DDD</label><input id="c-zap" inputmode="tel" autocomplete="tel" placeholder="(62) 99999-9999" required><small>Mando o resultado e o PDF grátis. Sem spam: quem fala com você sou eu.</small></div>' +
      '<div id="c-erro"></div><button class="btn ouro" id="c-ok">Ver meu resultado</button></form>' +
      '<p class="priv">Seus dados ficam com a Rangel Tech e não vão para mais ninguém. <a href="/privacidade/" target="_blank" rel="noopener">Privacidade</a></p>')
    var z = $('#c-zap')
    z.addEventListener('input', function () {
      var d = z.value.replace(/\D/g, '').slice(0, 11)
      z.value = d.length > 6 ? '(' + d.slice(0, 2) + ') ' + d.slice(2, d.length - 4) + '-' + d.slice(-4) : d.length > 2 ? '(' + d.slice(0, 2) + ') ' + d.slice(2) : d
    })
    $('#cap').onsubmit = function (e) {
      e.preventDefault()
      var nome = $('#c-nome').value.trim(), tel = z.value.replace(/\D/g, '')
      if (nome.length < 2 || tel.length < 10) { $('#c-erro').innerHTML = '<div class="erro">Confere o nome e o WhatsApp com DDD.</div>'; return }
      lead.nome = nome; lead.whatsapp = tel
      $('#c-ok').disabled = true; $('#c-ok').textContent = 'Liberando...'
      var ev = rt('Lead', { content_name: oferta.k, perfil: R.perfil })
      post('/api/raiox/lead', { nome: nome, whatsapp: tel, respostas: Object.assign({}, R, { perfil: R.perfil }), rotulos: ROT, oferta: oferta.k + ' · ' + oferta.h, numero: numero, passos: passosIA, sessao: sessao, event_id: ev, url: location.href, fbp: window.rt && rt.cookie ? rt.cookie('_fbp') : '', fbc: window.rt && rt.cookie ? rt.cookie('_fbc') : '', origem: origem }, 9000)
        .catch(function () {}).then(resultado)
    }
  }

  function pdfDe() {
    if (R.perfil === 'A') return { url: '/lucas/materiais/ia-no-seu-ramo.pdf', t: 'O que a IA já faz nas empresas do seu ramo' }
    if (R.perfil === 'B' && R.objetivo !== 'fora') return { url: '/lucas/materiais/7-cargos-da-ia.pdf', t: 'Os 7 cargos que a IA está criando nas empresas' }
    return { url: '/lucas/materiais/5-jeitos-de-ganhar-com-ia.pdf', t: 'Mapa dos 5 jeitos de ganhar dinheiro com IA em 2027' }
  }
  function zapLink() {
    var linhas = ['Oi Lucas! Fiz o Raio-X de IA no site.', 'Nome: ' + lead.nome]
    Object.keys(ROT).forEach(function (k) { linhas.push(k + ': ' + ROT[k]) })
    linhas.push('Caminho: ' + oferta.h)
    return 'https://wa.me/' + ZAP + '?text=' + encodeURIComponent(linhas.join('\n'))
  }
  function linkCheckout(slug, bump) {
    var p = new URLSearchParams({ w: lead.whatsapp, nome: lead.nome, utm_source: 'raiox', utm_content: R.perfil + '-' + oferta.k })
    if (bump) p.set('bump', '1')
    return '/checkout/' + slug + '/?' + p.toString()
  }

  function resultado() {
    var o = oferta, pdf = pdfDe()
    rt('RaioXResultado', { oferta: o.k, ramo: R.perfil, valor: numero.v })
    var corpoOferta
    if (o.call) {
      corpoOferta = '<div class="preco"><s>R$ 997</s><strong>R$ 0</strong><span>call de 30 min · só até ' + dataFim() + '</span></div>' +
        '<div class="acoes" style="margin-top:12px"><button class="btn ouro" type="button" id="agendar">Escolher meu horário grátis</button>' +
        '<a class="btn zap" href="' + zapLink() + '" target="_blank" rel="noopener" id="zap">Prefiro falar no WhatsApp</a></div>'
    } else {
      corpoOferta = '<div class="preco">' + (o.de ? '<s>' + o.de + '</s>' : '') + '<strong>' + o.preco + '</strong><span>' + o.unid + '</span></div>' +
        (o.bump ? '<label class="bump"><input type="checkbox" id="bump"><span><b>' + esc(o.bump.t) + '</b>Entrega na hora, junto com o principal. <em>' + o.bump.v + '</em></span></label>' : '') +
        (o.pos ? '<p class="num-sub" style="margin-top:8px">' + esc(o.pos) + '</p>' : '') +
        '<div class="acoes" style="margin-top:12px"><a class="btn ouro" id="comprar" href="' + (o.slug ? linkCheckout(o.slug) : o.link) + '">' + o.cta + '</a>' +
        (o.alt ? '<a class="btn sec" href="' + linkCheckout(o.alt.slug) + '">' + esc(o.alt.t) + '</a>' : '') +
        '<a class="btn zap" href="' + zapLink() + '" target="_blank" rel="noopener" id="zap">Prefiro falar no WhatsApp</a></div>' +
        '<div class="garantia" style="margin-top:10px"><span>Pagamento seguro</span><span>Garantia de 7 dias</span>' + (o.slug ? '<span>Pix ou cartão</span>' : '') + '</div>'
    }
    mostra('<div class="faixa"><span>' + (o.call ? 'Raio-X grátis só até ' + dataFim() : 'Condição do Raio-X vale até ' + dataFim()) + '</span><b class="cont">--</b></div>' +
      '<div class="res"><div>' + seloHtml() + numeroHtml() + '</div>' +
      '<div class="card"><h3>O que eu faria no seu lugar</h3><div class="lista"><div>' + passosIA.map(esc).join('</div><div>') + '</div></div></div>' +
      '<div class="card oferta"><div class="of-tipo">' + esc(o.tipo) + '</div><h2>' + esc(o.h) + '</h2><p>' + esc(o.p) + '</p>' + corpoOferta + '</div>' +
      '<a class="pdf" href="' + pdf.url + '" target="_blank" rel="noopener" id="pdf"><span class="cap"></span><span><b>Presente: ' + esc(pdf.t) + '</b>PDF de 5 páginas, liberado para você</span></a>' +
      (o.call ? '<p class="apoio">Quer ler antes da call? <a href="/lucas/implantacao/" target="_blank" rel="noopener">Veja como eu trabalho</a></p>' : '') +
      '</div>')
    tic()
    var alvo = numero.v, el = $('#num'), ini = performance.now()
    ;(function f(t) { var k = Math.min(1, (t - ini) / 1600), e = 1 - Math.pow(1 - k, 3); el.textContent = brl(alvo * e); if (k < 1) requestAnimationFrame(f) })(ini)
    setTimeout(function () { el.textContent = brl(alvo) }, 1700) // aba em segundo plano não roda requestAnimationFrame
    $('#pdf').onclick = function () { rt('RaioXPdf', { ramo: R.perfil }) }
    $('#zap').onclick = function () { rt('Contact', { oferta: o.k }, { servidor: true }) }
    if (o.call) $('#agendar').onclick = agenda
    var bump = $('#bump'), comprar = $('#comprar')
    if (bump) bump.onchange = function () { comprar.href = linkCheckout(o.slug, bump.checked); rt(bump.checked ? 'bump_marcado' : 'bump_desmarcado', { oferta: o.k }) }
    if (comprar) comprar.onclick = function () { rt('RaioXOferta', { oferta: o.k, bump: bump && bump.checked ? 1 : 0 }) }
  }

  // ------------------------------------------------------------------ agenda dentro do chat (API, sem sair do site)
  var dias = null, diaSel = 0, horaSel = null
  function agenda() {
    rt('RaioXAgenda', { oferta: oferta.k })
    mostra('<div class="meta"><span>Marcar o seu Raio-X</span>' + seloHtml() + '</div>' +
      '<div class="fala" style="margin:14px 0"><div class="av p"></div><div class="bal">Escolhe o melhor horário. São 30 minutos por vídeo, comigo.</div></div>' +
      '<div id="ag"><p class="carregando">Buscando os horários livres...</p></div>' +
      '<p class="mini" style="margin-top:14px"><a href="#" id="volta-res">voltar ao resultado</a></p>')
    $('#volta-res').onclick = function (e) { e.preventDefault(); resultado() }
    var pr = dias ? Promise.resolve({ dias: dias }) : fetch('/api/raiox/horarios').then(function (r) { if (!r.ok) throw new Error(); return r.json() })
    pr.then(function (j) {
      dias = (j.dias || []).filter(function (d) { return d.horarios && d.horarios.length })
      if (!dias.length) throw new Error()
      diaSel = 0; horaSel = null; desenhaAgenda()
    }).catch(function () {
      $('#ag').innerHTML = '<div class="erro">Não consegui ver a agenda agora.</div><a class="btn zap" href="' + zapLink() + '" target="_blank" rel="noopener">Marcar pelo WhatsApp</a>'
    })
  }
  function desenhaAgenda() {
    var d = dias[diaSel]
    $('#ag').innerHTML = '<div class="dias">' + dias.map(function (x, i) { var p = x.rotulo.split(', '); return '<button type="button" class="dia' + (i === diaSel ? ' sel' : '') + '" data-i="' + i + '">' + esc(p[0]) + '<b>' + esc(p[1] || '') + '</b></button>' }).join('') + '</div>' +
      '<div class="horas">' + d.horarios.map(function (h) { return '<button type="button" class="hora' + (horaSel === h.inicio ? ' sel' : '') + '" data-h="' + esc(h.inicio) + '">' + esc(h.hora) + '</button>' }).join('') + '</div>' +
      '<div id="ag-form"></div>'
    $('#ag').querySelectorAll('.dia').forEach(function (b) { b.onclick = function () { diaSel = +b.getAttribute('data-i'); horaSel = null; desenhaAgenda() } })
    $('#ag').querySelectorAll('.hora').forEach(function (b) { b.onclick = function () { horaSel = b.getAttribute('data-h'); desenhaAgenda(); formAgenda() } })
    if (horaSel) formAgenda()
  }
  function formAgenda() {
    var d = dias[diaSel], h = d.horarios.filter(function (x) { return x.inicio === horaSel })[0]
    $('#ag-form').innerHTML = '<form id="ag-f" style="margin-top:16px" novalidate><div class="campo"><label for="ag-email">Seu e-mail</label><input id="ag-email" type="email" autocomplete="email" maxlength="160" value="' + esc(lead.email) + '"><small>O convite com o link da chamada vai para ele.</small></div>' +
      '<div id="ag-erro"></div><button class="btn ouro" id="ag-ok">Confirmar ' + esc(d.rotulo) + ' às ' + esc(h.hora) + '</button></form>'
    $('#ag-email').focus({ preventScroll: true })
    $('#ag-f').scrollIntoView({ behavior: 'smooth', block: 'nearest' })
    $('#ag-f').onsubmit = function (e) {
      e.preventDefault()
      var email = $('#ag-email').value.trim()
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) { $('#ag-erro').innerHTML = '<div class="erro">Confere o e-mail: o link da chamada vai para ele.</div>'; return }
      lead.email = email
      var b = $('#ag-ok'); b.disabled = true; b.textContent = 'Marcando...'
      var ev = rt('Schedule', { oferta: oferta.k })
      post('/api/raiox/agendar', { nome: lead.nome, whatsapp: lead.whatsapp, email: email, inicio: horaSel, respostas: Object.assign({}, R), rotulos: ROT, oferta: oferta.k + ' · ' + oferta.h, sessao: sessao, event_id: ev, url: location.href, fbp: rt.cookie ? rt.cookie('_fbp') : '', fbc: rt.cookie ? rt.cookie('_fbc') : '' }, 20000)
        .then(function (j) { marcado(j) })
        .catch(function (er) {
          if (er.status === 409) { dias = null; $('#ag-erro').innerHTML = '<div class="erro">' + esc(er.message) + ' Escolhe outro, por favor.</div>'; setTimeout(agenda, 1800); return }
          b.disabled = false; b.textContent = 'Tentar de novo'
          $('#ag-erro').innerHTML = '<div class="erro">' + esc(er.message && er.message !== 'erro' ? er.message : 'Não consegui marcar agora.') + '</div><a class="btn zap" href="' + zapLink() + '" target="_blank" rel="noopener">Marcar pelo WhatsApp</a>'
        })
    }
  }
  function marcado(j) {
    var pdf = pdfDe()
    mostra('<div class="centro" style="margin-top:20px"><div class="ok-grande"><svg viewBox="0 0 24 24" fill="none" stroke-width="2.6"><path d="M5 12l5 5 9-10"/></svg></div>' +
      '<h2 class="q" style="margin:0 0 8px">Marcado, ' + esc(lead.nome.split(' ')[0]) + '.</h2><p class="de" style="font-size:17px"><b style="color:var(--tx)">' + esc(j.quando) + '</b> (horário de Brasília)</p></div>' +
      '<div class="card" style="margin-top:20px"><h3>O que acontece agora</h3><div class="lista"><div>O convite com o link da chamada chegou no seu e-mail ' + esc(lead.email) + '</div><div>Eu já recebi as suas respostas e chego na call sabendo onde mexer</div><div>Se precisar mudar, me chama no WhatsApp</div></div></div>' +
      '<div class="acoes" style="margin-top:16px">' + (j.meet ? '<a class="btn sec" href="' + esc(j.meet) + '" target="_blank" rel="noopener">Link da chamada</a>' : '') +
      '<a class="pdf" href="' + pdf.url + '" target="_blank" rel="noopener"><span class="cap"></span><span><b>Enquanto isso: ' + esc(pdf.t) + '</b>PDF de 5 páginas, liberado</span></a>' +
      '<a class="btn zap" href="https://wa.me/' + ZAP + '?text=' + encodeURIComponent('Oi Lucas! Marquei meu Raio-X para ' + j.quando + '.') + '" target="_blank" rel="noopener">Falar comigo no WhatsApp</a></div>')
  }

  // ------------------------------------------------------------------ gaveta "quem é o Lucas" (§18.15)
  var gav = $('#gaveta'), fundo = $('#fundo-g')
  function abreGaveta() { fundo.hidden = false; gav.hidden = false; void gav.offsetWidth; fundo.classList.add('on'); gav.classList.add('on'); rt('RaioXGaveta', { passo: contagem().feitas }); gav.focus() }
  function fechaGaveta() { fundo.classList.remove('on'); gav.classList.remove('on'); setTimeout(function () { fundo.hidden = true; gav.hidden = true }, 320) }
  document.addEventListener('click', function (e) { if (e.target.closest('[data-gaveta]')) { e.preventDefault(); abreGaveta() } })
  fundo.onclick = fechaGaveta
  $('#fecha-g').onclick = fechaGaveta
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !gav.hidden) fechaGaveta() })

  // ------------------------------------------------------------------ rede neural discreta ao fundo (do protótipo)
  function rede(cv) {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
    var ctx2 = cv.getContext('2d'), W, H, dpr = Math.min(2, devicePixelRatio || 1)
    function tam() { W = innerWidth; H = innerHeight; cv.width = W * dpr; cv.height = H * dpr; ctx2.setTransform(dpr, 0, 0, dpr, 0, 0) }
    tam(); addEventListener('resize', tam)
    var a = 1, rnd = function () { return (a = (a * 16807) % 2147483647) / 2147483647 }
    var n = innerWidth < 700 ? 60 : 90, forca = 0.5
    var pts = []; for (var i = 0; i < n; i++) { var u = rnd() * 6.283, v = Math.acos(2 * rnd() - 1); pts.push({ x: Math.sin(v) * Math.cos(u), y: Math.cos(v) * 0.8, z: Math.sin(v) * Math.sin(u), p: rnd() * 6.28 }) }
    var links = []; pts.forEach(function (p, i) { pts.forEach(function (q2, j) { if (j > i && Math.hypot(p.x - q2.x, p.y - q2.y, p.z - q2.z) < 0.42) links.push([i, j]) }) })
    var pulsos = []
    function quadro(t) {
      if (document.hidden) return requestAnimationFrame(quadro)
      ctx2.clearRect(0, 0, W, H); var ang = t / 26000, ca = Math.cos(ang), sa = Math.sin(ang)
      var Rr = Math.min(W, H) * (W < 700 ? 0.75 : 0.6), cx = W * (W < 700 ? 0.6 : 0.8), cy = H * 0.4
      var PP = pts.map(function (p) { var x = p.x * ca - p.z * sa, z = p.x * sa + p.z * ca, s = 1.6 / (2.6 + z); return { x: cx + x * Rr * s, y: cy + p.y * Rr * s, z: z, s: s } })
      ctx2.lineWidth = 1
      links.forEach(function (l) { var al = (0.05 + 0.06 * (2 - PP[l[0]].z - PP[l[1]].z) / 4) * forca; ctx2.strokeStyle = 'rgba(224,168,74,' + al + ')'; ctx2.beginPath(); ctx2.moveTo(PP[l[0]].x, PP[l[0]].y); ctx2.lineTo(PP[l[1]].x, PP[l[1]].y); ctx2.stroke() })
      pts.forEach(function (p, i) { var q2 = PP[i], br = 0.25 + 0.25 * Math.sin(t / 900 + p.p); ctx2.fillStyle = 'rgba(242,210,122,' + (br + 0.15) * forca + ')'; ctx2.beginPath(); ctx2.arc(q2.x, q2.y, 1.4 * q2.s + 0.4, 0, 6.3); ctx2.fill() })
      if (Math.random() < 0.035 * forca && links.length) pulsos.push({ l: links[Math.random() * links.length | 0], t: 0 })
      for (var k = pulsos.length - 1; k >= 0; k--) {
        var pu = pulsos[k]; pu.t += 0.018; if (pu.t > 1) { pulsos.splice(k, 1); continue }
        var A = PP[pu.l[0]], B = PP[pu.l[1]], x = A.x + (B.x - A.x) * pu.t, y = A.y + (B.y - A.y) * pu.t
        var g = ctx2.createRadialGradient(x, y, 0, x, y, 7); g.addColorStop(0, 'rgba(242,210,122,' + 0.9 * forca + ')'); g.addColorStop(1, 'rgba(242,210,122,0)'); ctx2.fillStyle = g; ctx2.beginPath(); ctx2.arc(x, y, 7, 0, 6.3); ctx2.fill()
      }
      requestAnimationFrame(quadro)
    }
    requestAnimationFrame(quadro)
  }
  rede($('#rede'))

  rt('ViewContent', { content_name: 'raiox' }, { servidor: true })
  abertura()
  window.__raiox = { R: R, rotear: rotear, calcula: calcula, get oferta() { return oferta } } // para o teste por CDP
})()
