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
  // escassez semanal: vale até domingo 23:59:59 e reinicia toda semana
  function fimMes() { var d = new Date(); return new Date(d.getFullYear(), d.getMonth(), d.getDate() + (7 - d.getDay()) % 7, 23, 59, 59) }
  function dataFim() { var f = fimMes(); return 'domingo, ' + String(f.getDate()).padStart(2, '0') + '/' + String(f.getMonth() + 1).padStart(2, '0') + ', à meia-noite' }
  function espera(ms) { return new Promise(function (r) { setTimeout(r, ms) }) }
  function post(url, corpo, ms) {
    var ctl = window.AbortController ? new AbortController() : null
    var t = ctl ? setTimeout(function () { ctl.abort() }, ms || 8000) : 0
    return fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo), signal: ctl ? ctl.signal : undefined })
      .then(function (r) { clearTimeout(t); return r.json().catch(function () { return {} }).then(function (j) { if (!r.ok) { var e = new Error(j.detail || 'erro'); e.status = r.status; throw e } return j }) })
  }
  function ctx() { return { nome: lead.nome.split(' ')[0], perfil: ramoNome(), ramo: ROT.ramo || ROT.area || '', objetivo: ROT.objetivo || ROT.quer || '', respostas: ROT } }
  function ramoNome() { return { A: 'dono ou gestor de empresa', B: 'trabalha numa empresa', C: 'quer ganhar dinheiro com IA' }[R.perfil] || '' }

  // contador até domingo à meia-noite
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
    ['15kmais', 'R$ 15 mil ou mais', 'Você trata IA como <b>investimento, não como gasto</b>. É assim que ela rende.', 'Perfil de projeto', 'PERFIL DE PROJETO']
  ]
  var INVESTE_BC = [['ate100', 'Até R$ 100', 'Começar pequeno é inteligente. <b>Eu comecei assim também.</b>']].concat([
    ['ate1k', 'Até R$ 1.000', 'Faixa de quem quer resultado rápido e sem risco. <b>É onde a maioria começa.</b>'],
    ['ate6k', 'Até R$ 6.000', 'Com isso você já sai do básico e <b>monta algo de verdade</b>.'],
    ['ate15k', 'Até R$ 15.000', 'Com isso dá para ter <b>atenção individual</b> e ir bem mais rápido.', 'Perfil de alto nível'],
    ['15kmais', 'R$ 15 mil ou mais', 'Você trata IA como <b>investimento, não como gasto</b>. É assim que ela rende.', 'Perfil de projeto', 'PERFIL DE PROJETO']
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
    ['ate50k', 'R$ 20 a 50 mil', 'Empresa que já vende, mas ainda decide no feeling: é <b>onde a IA mais muda o jogo</b>.', 'Empresário em crescimento'],
    ['ate200k', 'R$ 50 a 200 mil', 'Nesse porte, <b>processo manual come margem</b> todo mês, sem ninguém ver.', 'Empresário pronto para escalar'],
    ['ate1m', 'R$ 200 mil a 1 milhão', 'Nesse porte, cada ponto de margem vale <b>dezenas de milhares por ano</b>. A IA mira exatamente aí.', 'Empresário pronto para escalar'],
    ['1mmais', 'Mais de R$ 1 milhão', 'Operação grande: aqui um projeto de IA bem feito <b>se paga em poucos meses</b>.', 'Operação de alto nível']
  ]
  function ops(lista) { return lista.map(function (o) { return { v: o[0], t: o[1], fb: o[2], selo: o[3], chip: o[4] } }) }

  var P = {
    perfil: { q: 'Quem é você?', ops: [
      { v: 'dono', t: 'Sou dono ou sócio', fb: 'Boa. Dono que procura IA <b>antes do concorrente</b> sai na frente.', selo: 'Empresário atento', chip: 'SAIU NA FRENTE' },
      { v: 'gestor', t: 'Sou diretor ou gestor', fb: 'Ótimo. Gestor que leva IA para dentro vira <b>a peça mais importante</b> da empresa.', selo: 'Gestor estratégico' },
      { v: 'func', t: 'Trabalho numa empresa', fb: 'Gostei. Quem trabalha na empresa e já pensa em IA está <b>dois passos à frente</b> do resto do time.', selo: 'Profissional em ascensão' },
      { v: 'ganhar', t: 'Quero ganhar dinheiro com IA', fb: 'Boa. Nunca foi tão barato começar: hoje dá para vender IA com <b>menos de R$ 100</b> de ferramenta.', selo: 'Empreendedor de IA' }] },
    ramo: { q: 'Qual é o ramo da empresa?', ops: [
      { v: 'comercio', t: 'Comércio ou loja', fb: 'Comércio é onde a IA paga a conta mais rápido: <b>estoque, caixa e WhatsApp</b> viram dinheiro em semanas.' },
      { v: 'food', t: 'Restaurante, lanchonete ou delivery', fb: 'Food vive de margem apertada. Quem controla <b>desperdício e pedido</b> com IA protege a margem.' },
      { v: 'servico', t: 'Serviços: clínica, escritório, agência', fb: 'Em serviço, quem responde o cliente <b>primeiro</b> leva o contrato. A IA faz isso até de madrugada.' },
      { v: 'oficina', t: 'Oficina ou autopeças', fb: 'Oficina perde dinheiro em <b>orçamento que não volta</b> e peça parada. A IA corre atrás de cada um.' },
      { v: 'industria', t: 'Indústria ou distribuidora', fb: 'Indústria e distribuidora têm o maior ganho: <b>compras e previsão de demanda</b> com IA mudam o caixa.' },
      { v: 'outro', t: 'Outro', fb: 'Todo ramo tem processo repetitivo. É ali que a IA entra primeiro, <b>em qualquer negócio</b>.' }] },
    fatura: { q: 'Quanto a empresa fatura por mês?', sub: 'Mais ou menos. Isso fica só entre a gente.', ops: ops(FATURA) },
    folha: { q: 'Quanto sai por mês com a equipe?', sub: 'Salários e encargos, mais ou menos. Isso entra na conta da sua perda.', ops: [
      { v: 'so', t: 'Sou só eu, sem equipe', fb: 'Então <b>o seu tempo é o recurso mais caro</b> da empresa. É ele que a IA devolve primeiro.' },
      { v: 'ate10k', t: 'Até R$ 10 mil' }, { v: 'ate30k', t: 'R$ 10 a 30 mil' }, { v: 'ate100k', t: 'R$ 30 a 100 mil' },
      { v: '100kmais', t: 'Mais de R$ 100 mil', fb: 'Nesse tamanho, <b>cada hora repetida da equipe</b> custa caro todo mês. A IA mira aí.' },
      { v: 'naosei', t: 'Não sei', fb: 'Sem problema. Eu uso a média do mercado para o seu porte <b>e mostro a conta</b>.' }],
      fb: 'Boa. Folha é onde a IA mais devolve: <b>hora paga em tarefa repetida</b> vira dinheiro de volta.' },
    investeA: { chave: 'investe', q: 'Quanto você investiria para resolver isso de vez?', sub: 'Para eu te mostrar o caminho certo, sem empurrar nada.', ops: ops(INVESTE_A) },
    dores: { q: 'Onde o dinheiro escapa hoje?', sub: 'Marque quantas quiser.', multi: true, ops: ops(DORES) },
    perda: { q: 'Quanto você acha que perde por mês com isso?', sub: 'Chute honesto. Quase todo mundo erra para menos.', ops: [
      { v: 'ate2k', t: 'Até R$ 2 mil', m: 1500 }, { v: 'ate10k', t: 'R$ 2 a 10 mil', m: 6000 }, { v: 'ate50k', t: 'R$ 10 a 50 mil', m: 25000 },
      { v: '50kmais', t: 'Mais de R$ 50 mil', m: 60000 },
      { v: 'naosei', t: 'Não faço ideia', fb: 'Normal: <b>quase nenhum dono sabe</b>. Eu calculo para você no resultado.' }] },
    objetivo: { q: 'O que você quer com IA?', ops: [
      { v: 'empresa', t: 'Melhorar a empresa onde trabalho', fb: 'Esse é o perfil mais raro: o funcionário que <b>vira dono do problema</b>. É assim que se vira sócio.', selo: 'Futuro sócio' },
      { v: 'cargo', t: 'Subir de cargo e de salário', fb: 'Você tem perfil de quem sobe. Quem domina IA vira <b>insubstituível</b>.', selo: 'Perfil de quem sobe', chip: 'EM ASCENSÃO' },
      { v: 'fora', t: 'Ganhar dinheiro por fora', fb: 'Boa. Renda extra com IA é o caminho mais rápido hoje: <b>dá para começar à noite</b>, sem largar o emprego.', selo: 'Empreendedor de IA' }] },
    area: { q: 'Em que área você trabalha?', ops: [
      { v: 'vendas', t: 'Vendas' }, { v: 'financeiro', t: 'Financeiro' }, { v: 'operacao', t: 'Operação ou logística' },
      { v: 'ti', t: 'TI ou sistemas', fb: 'TI é quem decide se a IA da empresa <b>vai para o ar ou fica no PowerPoint</b>.' },
      { v: 'atendimento', t: 'Atendimento' }, { v: 'outra', t: 'Outra' }],
      fb: 'Essa é uma das áreas que <b>mais mudam com IA</b> até 2027. Quem chega primeiro vira a referência.' },
    dev: { q: 'Você já fez algum sistema com IA que quer pôr no ar?', ops: [
      { v: 'sim', t: 'Sim, já fiz e quero pôr no ar', fb: 'A maior parte dos projetos de IA <b>para no teste</b> e nunca vai para o ar. Você já passou da parte mais difícil.', selo: 'Construtor', chip: 'PARTE DIFÍCIL FEITA' },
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
      { v: 'autonomo', t: 'Autônomo ou freela', fb: 'Autônomo que usa IA <b>atende mais cliente</b> no mesmo tempo.' },
      { v: 'dev', t: 'Dev ou agência', fb: 'Dev com IA hoje <b>entrega em dias o que levava meses</b>. Você está no lugar certo.', selo: 'Construtor' },
      { v: 'negocio', t: 'Tenho um negócio', fb: 'Ótimo. Quem já tem negócio <b>vende IA para a própria base</b> de clientes primeiro.' }] },
    quer: { q: 'O que você quer?', ops: [
      { v: 'aprender', t: 'Aprender a fazer', fb: 'Aprender do jeito certo economiza <b>meses de tentativa e erro</b>.' },
      { v: 'producao', t: 'Já fiz um sistema com IA e quero pôr no ar', fb: 'A maior parte dos projetos de IA <b>para no teste</b> e nunca vai para o ar. Você já passou da parte mais difícil.', selo: 'Construtor', chip: 'PARTE DIFÍCIL FEITA' },
      { v: 'softwarehouse', t: 'Ter minha software house', fb: 'Você pensa como empresário. Quem vende software com IA hoje <b>cobra recorrência, não hora</b>.', selo: 'Dono de software house' },
      { v: 'produto', t: 'Ter um produto pronto para vender já', fb: 'Produto pronto é o atalho: você <b>pula a parte de construir</b> e vai direto para a venda.', selo: 'Empreendedor de IA' }] },
    usa_ia: { q: 'Já programa ou usa IA no dia a dia?', ops: [
      { v: 'nunca', t: 'Nunca', fb: 'Melhor assim: você <b>aprende do jeito certo</b>, sem vício.' },
      { v: 'pouco', t: 'Um pouco', fb: 'Já tem a base. Agora é <b>transformar isso em dinheiro</b>.' },
      { v: 'bastante', t: 'Bastante', fb: 'Então você está mais perto do que imagina. <b>Falta o método de venda</b>.', selo: 'Construtor' }] },
    prazo: { q: 'Em quanto tempo quer o primeiro cliente?', ops: [
      { v: '30d', t: 'Em 30 dias', fb: 'Dá. Com foco, <b>30 dias</b> é prazo possível para o primeiro cliente.', chip: 'MODO ACELERADO' },
      { v: '90d', t: 'Em 90 dias', fb: 'Prazo realista. Em 90 dias dá para ter <b>cliente e recorrência</b>.' },
      { v: 'sempressa', t: 'Sem pressa', fb: 'Sem pressa também funciona, desde que <b>comece agora</b>.' }] },
    investeBC: { chave: 'investe', q: 'Quanto dá para investir em você agora?', sub: 'Para eu te mostrar o caminho certo, sem empurrar nada.', ops: ops(INVESTE_BC) }
  }
  Object.keys(P).forEach(function (id) { P[id].id = id; P[id].chave = P[id].chave || id })

  // sequência de perguntas pelo que já foi respondido (§18.3)
  function seq() {
    if (!R.perfil) return ['perfil']
    if (R.perfil === 'A') return ['perfil', 'ramo', 'fatura', 'folha', 'investeA', 'dores', 'perda']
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
  // o pop-up de saída (/assets/saida.js) lê em que ponto a pessoa está
  window.rtRx = function () {
    var fase = document.querySelector('.res') ? 'resultado' : document.querySelector('#cap') ? 'captura' : (R.perfil || !document.querySelector('#comecar')) ? 'quiz' : 'inicio'
    var c = R.perfil ? contagem() : { feitas: 0, resta: 7 }
    return { fase: fase, feitas: c.feitas, resta: Math.max(0, c.resta) }
  }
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

  // §22 régua no site: quem viu o resultado e saiu sem marcar call ganha uma faixa de volta (8 dias) e entra no público RaioXSemCall
  var volta = {
    K: 'rx_volta',
    guarda: function () {
      try { localStorage.setItem(this.K, JSON.stringify({ t: Date.now(), R: R, ROT: ROT, lead: lead, k: oferta.k, numero: numero, selo: selo, passos: passosIA })) } catch (e) {}
      clearTimeout(this.tm)
      this.tm = setTimeout(function () { if (!document.querySelector('.ok-grande')) rt('RaioXSemCall', { oferta: oferta && oferta.k, valor: numero && numero.v }, { servidor: true }) }, 90000)
    },
    marcou: function () { clearTimeout(this.tm); try { localStorage.removeItem(this.K); localStorage.setItem('rx_marcou', String(Date.now())) } catch (e) {} },
    le: function () {
      try { var d = JSON.parse(localStorage.getItem(this.K) || 'null'); if (d && Date.now() - d.t < 8 * 864e5 && OFERTAS[d.k]) return d } catch (e) {}
      return null
    },
    faixa: function () {
      var d = this.le(); if (!d) return ''
      var n = ((d.lead && d.lead.nome) || '').split(' ')[0]
      return '<div class="rx-volta" id="rx-volta"><b>' + (n ? esc(n) + ', o' : 'O') + ' seu horário grátis ainda está livre.</b><span>A call de diagnóstico volta para R$ 997 em ' + dataFim() + '.</span>' +
        '<button class="btn ouro" type="button" id="rx-volta-b">Ver meu resultado e marcar</button></div>'
    },
    restaura: function () {
      var d = this.le(); if (!d) return
      R = d.R || {}; ROT = d.ROT || {}; lead = d.lead || lead; numero = d.numero; selo = d.selo || selo
      oferta = OFERTAS[d.k]; oferta.k = d.k; passosIA = d.passos || passosPadrao(d.k)
      rt('RaioXVoltou', { oferta: d.k, dias: Math.round((Date.now() - d.t) / 864e5) }, { servidor: true })
      resultado()
    }
  }
  function abertura() {
    var LG = ['bradesco.png', 'cielo.png', 'drogasil.svg', 'totvs.svg', 'sem-parar.svg']
    mostra(volta.faixa() + '<div class="ab-hero" role="img" aria-label="Lucas Rangel"><span class="ab-ataque"><i></i>Enquanto você lê isso, seu concorrente já usa IA</span></div>' +
      '<div class="ab-tx"><h1>Descubra quanto dinheiro você está <em>perdendo</em>.</h1>' +
      '<p class="ab-sub">Cliente indo pro concorrente. Hora jogada no lixo. Salário parado. <b>Em 2 minutos eu te mostro, em reais, quanto isso já te custou.</b></p></div>' +
      '<div class="oferta"><span class="of-k">Raio-X + call de diagnóstico comigo</span>' +
      '<div class="of-preco"><s>R$ 997</s><b>R$ 0</b></div>' +
      '<div class="of-fim">Só até ' + dataFim() + '. Depois volta pra R$ 997. <span>Acaba em <b class="cont">--</b></span></div></div>' +
      '<div class="ab-acao"><button class="btn ouro grande" id="comecar" type="button">Quero saber quanto eu perco &#8594;</button><p class="mini">7 perguntas · sem cadastro · resultado na hora</p></div>' +
      '<div class="ab-aut"><p>12 anos com dados e IA. Já passou por:</p><div class="ab-lg">' + LG.map(function (f) { return '<span><img src="/lucas/logos/' + f + '" alt=""></span>' }).join('') + '</div>' +
      '<p><b>61 mentorados</b> em 25 estados.</p></div>' +
      '<div class="fala"><button class="av p" type="button" data-gaveta aria-label="Quem é o Lucas"></button><p><b>Essa conversa é com a minha IA.</b> Treinei ela pra falar igual eu. Se ela te convence em 2 minutos, imagina o que faz na sua empresa.</p></div>')
    tic()
    var vb = $('#rx-volta-b'); if (vb) vb.onclick = function () { volta.restaura() }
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
    if (ultImp) { delete impVistos[ultImp]; ultImp = '' }
    var antes = h.id === 'perfil' ? R.quem : R[P[h.id].chave]
    R = h.R; ROT = h.ROT; selo = h.selo
    pergunta(h.id, antes)
  }

  function fbDe(p, vals) {
    if (p.chave === 'dores') {
      if (vals.indexOf('caixa') >= 0) return { fb: 'Não saber quanto vai faturar é o mais comum. E é <b>aí que a IA paga a conta</b> mais rápido.', chip: 'ACHEI ONDE MEXER' }
      if (vals.length >= 3) return { fb: 'Várias frentes vazando ao mesmo tempo. A boa notícia: <b>uma IA bem feita fecha várias</b> de uma vez.', chip: 'ACHEI ONDE MEXER' }
      return { fb: 'Isso é mais comum do que parece: <b>muita empresa perde dinheiro</b> exatamente aí.' }
    }
    var o = p.ops.filter(function (x) { return x.v === vals[0] })[0] || {}
    if (p.chave === 'perda' && o.m) return { fb: 'Anotado. Agora eu cruzo o seu chute com <b>o seu faturamento e a sua folha</b>.' }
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
    feedback(textoIA || f.fb, f, !textoIA && c.feitas >= 3, vals)
  }

  // ------------------------------------------------------------------ telas de impacto (§18.16): dado real, com fonte
  var FONTES = {
    sebrae: { n: 'Sebrae, Transformação Digital nos Pequenos Negócios', d: '17/08/2026', u: 'https://agenciasebrae.com.br/dados/pequenos-negocios-do-brasil-usam-mais-ia-que-os-norte-americanos-aponta-sebrae/' },
    fgv: { n: 'Sebrae e FGV IBRE, Uso de IA nos negócios', d: '27/11/2025', u: 'https://blogdoibre.fgv.br/posts/uso-de-ia-nos-negocios-no-brasil-0' },
    ibge: { n: 'IBGE, PINTEC Semestral', d: '24/09/2025', u: 'https://agenciadenoticias.ibge.gov.br/agencia-noticias/2012-agencia-noticias/noticias/44551-de-2022-a-2024-percentual-de-empresas-industriais-utilizando-inteligencia-artificial-subiu-de-16-9-para-41-9' },
    ibgeDemo: { n: 'IBGE, Demografia das Empresas', d: '17/10/2019', u: 'https://agenciadenoticias.ibge.gov.br/agencia-noticias/2012-agencia-de-noticias/noticias/25739-seis-em-cada-dez-empresas-abertas-em-2012-encerraram-atividades-em-cinco-anos' },
    hbr: { n: 'Harvard Business Review, The Short Life of Online Sales Leads', d: 'março de 2011', u: 'https://hbr.org/2011/03/the-short-life-of-online-sales-leads' },
    mck: { n: 'McKinsey, The State of AI in 2026', d: 'agosto de 2026', u: 'https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-state-of-ai' },
    pwc: { n: 'PwC, Global AI Jobs Barometer', d: 'junho de 2025', u: 'https://www.pwc.com/gx/en/news-room/press-releases/2025/ai-linked-to-a-fourfold-increase-in-productivity-growth.html' },
    ms: { n: 'Microsoft e LinkedIn, Work Trend Index', d: '08/05/2024', u: 'https://blogs.microsoft.com/blog/2024/05/08/microsoft-and-linkedin-release-the-2024-work-trend-index-on-the-state-of-ai-at-work/' }
  }
  function print(img, quem) { return { t: 'foto', src: '/funil/provas/' + img + '.webp', leg: '', print: true } }
  var IMP = {
    br_eua: { k: 'PARABÉNS', h: 'Você está no grupo que mexe com IA antes do concorrente.', f: 'sebrae',
      vis: { t: 'barras', tit: 'Pequenos negócios que usaram IA nas últimas 2 semanas', itens: [['Brasil', 52, 1], ['Estados Unidos', 21]] },
      p: ['O Sebrae ouviu milhares de donos de pequenos negócios: <b>52% usaram IA</b> nas duas semanas antes da pesquisa. Nos Estados Unidos, só <b>21%</b>.',
        'E <b>6 em cada 10 donos</b> dizem que vão adotar ou ampliar IA no próximo semestre. Quem organiza isso primeiro fica com o cliente de quem demorar.'] },
    demanda: { k: 'O MERCADO ESTÁ COMPRANDO', h: '6 em cada 10 donos de pequenos negócios vão investir em IA nos próximos meses.', f: 'sebrae',
      vis: { t: 'medidor', v: 60, rot: 'pretendem adotar ou ampliar IA no próximo semestre' },
      p: ['Isso é cliente. Padaria, clínica, oficina, loja, escritório: <b>todo mundo quer</b>, e quase ninguém sabe fazer funcionar.',
        'Quem sabe entregar IA que resolve problema de verdade <b>não precisa caçar cliente</b>: o cliente já está procurando.'] },
    hbr: { k: 'NOTÍCIA', h: 'Quem responde em até 1 hora tem quase 7 vezes mais chance de fechar.', f: 'hbr',
      vis: { t: 'manchete', veic: 'Harvard Business Review', tit: 'The Short Life of Online Sales Leads', res: 'Estudo com 1,25 milhão de contatos de clientes em 42 empresas.' },
      p: ['Comparado com quem responde uma hora depois. Contra quem demora um dia, a diferença passa de <b>60 vezes</b>.',
        'No WhatsApp é igual: cliente que espera vai no concorrente. A IA responde em segundos, até de madrugada, e <b>te passa só o que é venda</b>.'] },
    hbr60: { k: 'DADO REAL', h: 'Responder no mesmo dia vale 60 vezes mais do que responder amanhã.', f: 'hbr',
      vis: { t: 'contador', v: '60×', rot: 'mais chance de fechar respondendo em até 1 hora do que depois de 24 horas' },
      p: ['A Harvard Business Review analisou <b>1,25 milhão de contatos</b> de clientes. O cliente esfria muito mais rápido do que parece.',
        'Orçamento mandado na sexta e cobrado na terça já é <b>cliente perdido</b>. A IA cobra no mesmo dia, sozinha, e só te chama quando o cliente responde.'] },
    ind: { k: 'NOTÍCIA', h: 'O uso de IA mais que dobrou na indústria em dois anos.', f: 'ibge',
      vis: { t: 'manchete', veic: 'Agência IBGE Notícias', tit: 'De 2022 a 2024, percentual de empresas industriais utilizando inteligência artificial subiu de 16,9% para 41,9%', barras: [['2022', 16.9], ['2024', 41.9, 1]] },
      p: ['Foi a tecnologia que mais cresceu na pesquisa do IBGE. E onde ela mais entra é na <b>administração e na venda</b>, não só na fábrica.',
        'Na indústria e na distribuidora, o ganho grande está em <b>compras, previsão de demanda e pedido</b>. É por ali que eu começo.'] },
    mck: { k: 'DADO REAL', h: 'Quase toda empresa já usa IA. Menos da metade conseguiu fazer ela render na empresa inteira.', f: 'mck',
      vis: { t: 'medidor', v: 44, rot: 'das empresas levaram a IA para a operação inteira' },
      p: ['A McKinsey ouviu empresas do mundo todo: quase <b>9 em cada 10</b> já usam IA em alguma área. Mas a maioria ainda está no teste, num canto da empresa.',
        'O que falta não é ferramenta. É <b>alguém que leve a IA para a operação</b> e faça ela dar resultado. Quem faz isso vira a peça que a empresa não larga.'] },
    ms: { k: 'DADO REAL', h: '3 em cada 4 profissionais já usam IA no trabalho. Só 39% aprenderam com a empresa.', f: 'ms',
      vis: { t: 'barras', tit: 'Profissionais em 31 países', itens: [['Usam IA no trabalho', 75], ['Levam a própria ferramenta', 78], ['Foram treinados pela empresa', 39, 1]] },
      p: ['Ou seja: <b>quase todo mundo está improvisando</b>. Usa a IA escondido, do jeito que dá.',
        'Quem aprende do jeito certo e mostra resultado <b>vira a referência do time</b>. E referência é quem sobe.'] },
    pwc: { k: 'DADO REAL', h: 'Quem sabe usar IA ganha 56% a mais no mesmo cargo.', f: 'pwc',
      vis: { t: 'contador', v: '+56%', rot: 'de salário para quem tem habilidade com IA, no mesmo cargo' },
      p: ['A PwC analisou quase <b>1 bilhão de vagas</b> em seis continentes. Em todos os setores, a empresa paga mais para quem sabe usar IA.',
        'Um ano antes, a diferença era de 25%. <b>Está subindo rápido</b>. Quem aprende agora pega a fase boa.'] },
    fecha: { k: 'NOTÍCIA', h: '6 em cada 10 empresas fecham antes de completar 5 anos.', f: 'ibgeDemo',
      vis: { t: 'manchete', veic: 'Agência IBGE Notícias', tit: 'Seis em cada dez empresas abertas em 2012 encerraram atividades em cinco anos' },
      p: ['A empresa que fica é a que <b>enxerga o próprio dinheiro</b>: sabe o que vende, o que sobra e onde vaza.',
        'É exatamente o que você acabou de marcar. A IA mostra o vazamento <b>antes de virar prejuízo</b>, todo dia, sem você abrir planilha.'] },
    dev: { k: 'PARABÉNS', h: 'Você já está do lado de quem constrói, e esse lado é o que mais ganha.', f: 'pwc',
      vis: { t: 'contador', v: '+56%', rot: 'de salário para quem tem habilidade com IA, no mesmo cargo' },
      p: ['A PwC analisou quase <b>1 bilhão de vagas</b>: em todos os setores o mercado paga mais para quem sabe usar IA. Para quem programa, isso vale em dobro.',
        'Quem junta código com IA <b>entrega em dias o que levava meses</b>. Agora é transformar isso em cliente e em recorrência.'] },
    producao: { k: 'PARABÉNS', h: 'Você passou da parte em que a maioria desiste.', f: 'mck',
      vis: { t: 'medidor', v: 44, rot: 'das empresas conseguiram tirar a IA do teste e levar para a operação' },
      p: ['Pela McKinsey, a maior parte das empresas ainda está <b>no teste</b>. Quem tem algo construído já está na frente.',
        'Agora é a parte de servidor, banco, login, pagamento e segurança. <b>Tem método para isso</b>, e eu faço todo dia.'] },
    p_mercado: { k: 'FEEDBACK DE CLIENTE', h: '"O caixa fechava errado e eu só descobria no fim do mês."', vis: print('04_mercadinho_rogerio'),
      p: ['Estoque, caixa e WhatsApp: são os três lugares em que o comércio mais perde e onde a IA <b>vira dinheiro em semanas</b>.'] },
    p_food: { k: 'FEEDBACK DE CLIENTE', h: '"Caiu a internet num sábado lotado e o caixa continuou vendendo."', vis: print('05_lanchonete_aline'),
      p: ['No food, cada pedido perdido é margem que não volta. A IA <b>atende, anota e lembra</b>, e você cuida do que importa.'] },
    p_oficina: { k: 'FEEDBACK DE CLIENTE', h: '"Antes eu ficava domingo à noite inteira cadastrando peça."', vis: print('06_autocenter_sergio'),
      p: ['Nota de fornecedor, orçamento parado e cliente que some. A IA <b>lança, cobra e lembra</b>, todo dia, sem você.'] },
    p_servico: { k: 'FEEDBACK DE CLIENTE', h: '"Tirei duas pessoas do WhatsApp e ninguém foi demitido."', vis: print('01_clinica_carla'),
      p: ['Agenda, confirmação, dúvida de preço: a IA resolve no WhatsApp <b>até de madrugada</b>, e só chama a equipe quando precisa.'] },
    p_outro: { k: 'FEEDBACK DE CLIENTE', h: '"O fechamento que levava 8 dias agora sai em 3."', vis: print('03_contabilidade_patricia'),
      p: ['Não importa o ramo: onde tem gente digitando, copiando e respondendo a mesma coisa, a IA <b>devolve horas</b> para a equipe.'] },
    p_distribuidora: { k: 'FEEDBACK DE CLIENTE', h: '"O vendedor parou de digitar e voltou a vender."', vis: print('02_distribuidora_marcelo'),
      p: ['A IA lê o pedido que chega por áudio e foto, lança no sistema e <b>só pede aprovação</b>.'] },
    p_agentes: { k: 'FEEDBACK DE CLIENTE', h: '"Instalei o agente numa tarde e ele responde melhor que o meu antigo atendente."', vis: print('08_agentes_fabio'),
      p: ['Agente de IA é o funcionário digital que <b>faz o trabalho repetitivo</b>. Quem sabe montar um vira a pessoa que todo mundo chama.'] },
    p_renata: { k: 'FEEDBACK DE CLIENTE', h: '"Nunca programei e coloquei no ar o sistema do meu negócio em um fim de semana."', vis: print('09_claude_code_renata'),
      p: ['O caminho é o mesmo para todo mundo: <b>um problema real, uma solução no ar</b>, e depois o próximo cliente.'] },
    p_daniela: { k: 'FEEDBACK DE CLIENTE', h: '"Com os prompts de financeiro eu fechei o mês em meia hora."', vis: print('07_prompts_daniela'),
      p: ['Começar pequeno e certo vale mais do que começar grande e travado. <b>Um passo por vez</b>, com resultado em cada um.'] },
    cit_carla: { k: 'DEPOIMENTO', h: '"Hoje ele responde e agenda sozinho."',
      vis: { t: 'citacao', txt: 'Minha recepção vivia afogada no WhatsApp: paciente perguntando horário, preço, convênio, e a gente respondendo na mão até de noite. Com o Lucas, montamos o atendimento automático da clínica. Hoje ele responde e agenda sozinho, e quando precisa ajustar, eu mesma ajusto.', nome: 'Carla M.', q: 'clínica · Goiânia, GO' },
      p: ['Agenda, confirmação, dúvida de preço e convênio: a IA resolve no WhatsApp <b>até de madrugada</b>, e só chama a equipe quando precisa.'] },
    cit_rafael: { k: 'DEPOIMENTO', h: '"Saí sabendo exatamente onde investir e onde não gastar um real."',
      vis: { t: 'citacao', txt: 'Eu tinha uma pilha de ideias de IA e nenhuma saía do papel. O Lucas abriu o mapa inteiro: imagem, previsão de demanda, visão computacional, e me mostrou qual resolve cada problema do meu negócio.', nome: 'Rafael T.', q: 'Curitiba, PR' },
      p: ['O erro mais caro com IA é <b>começar pelo lugar errado</b>. O Raio-X existe para isso: achar onde a IA paga a conta primeiro.'] },
    cit_juliana: { k: 'DEPOIMENTO', h: '"Foi a primeira vez que eu terminei uma automação e coloquei para rodar."',
      vis: { t: 'citacao', txt: 'Eu já estava quase desistindo porque a IA não fazia o que eu pedia. No acompanhamento, cada vez que travava eu mandava o print e o Lucas me destravava no mesmo dia.', nome: 'Juliana P.', q: 'Recife, PE' },
      p: ['Quem trava sozinho desiste. Quem tem alguém do lado <b>termina e coloca no ar</b>. Essa é a diferença inteira.'] }
  }
  // §22: prova real (números e logos vêm da API da área do aluno no build, dentro de #st-dados)
  var PROVA = (function () {
    try { var d = JSON.parse(document.getElementById('st-dados').textContent).prova; if (d && d.num) return d } catch (e) {}
    return { num: { mentorados: 61, estados: 25, empresas: 21 }, logos: [] }
  })()
  function provaImp() {
    var n = PROVA.num, dono = R.perfil === 'A'
    return { k: 'QUEM JÁ FEZ COMIGO', h: dono ? n.empresas + ' empresas já colocaram IA para trabalhar comigo. A sua pode ser a próxima.' : n.mentorados + ' pessoas em ' + n.estados + ' estados já colocaram IA para rodar comigo.',
      vis: { t: 'prova', nums: [[n.mentorados, 'mentorados'], [n.empresas, 'empresas atendidas'], [n.estados, 'estados']], logos: PROVA.logos || [] },
      p: [dono ? 'O que eu levei para dentro de <b>Bradesco, Cielo e Drogasil</b> agora cabe em empresa do seu tamanho: <b>cliente respondido na hora, orçamento cobrado, estoque que não vaza</b>.'
          : 'O que eu fiz dentro de <b>Bradesco, Cielo e Drogasil</b> eu ensino com o seu caso real: <b>salário maior, cliente próprio, sistema rodando</b>.',
        dono ? 'Você não precisa entender de IA. Precisa saber <b>quanto volta para o caixa</b>. É isso que eu te mostro no resultado.' : 'Você não precisa saber programar. Precisa de <b>um caminho testado</b> e alguém que destrave quando travar.'] }
  }
  function porte(fx) {
    var i = { ate20k: 2, ate50k: 1, ate200k: 1, ate1m: 0, '1mmais': 0 }[fx]
    if (i == null) return null
    var itens = [['Médias e grandes', 63], ['Micro e pequenas', 46], ['MEI', 42]]
    itens[i] = itens[i].concat([1])
    return { k: 'DADO REAL', h: itens[i][1] + '% das empresas do seu porte já usam IA generativa no negócio.', f: 'fgv',
      vis: { t: 'barras', tit: 'Empresas que usam IA generativa, por porte', itens: itens },
      p: ['Pesquisa do Sebrae com a FGV, com milhares de empresas: <b>quanto maior a empresa, mais ela usa</b>. O porte é o que mais pesa.',
        'Mas usar não é o mesmo que ganhar dinheiro. A diferença está em usar <b>no lugar certo</b>: onde o dinheiro escapa hoje.'] }
  }
  function perdaImp() {
    var c = contaPerda(), ano = c.total * 12, meses = Math.max(1, Math.round(ano / 3000))
    var cmp = c.chute
      ? 'Você chutou <b>' + brl(c.chute) + ' por mês</b>. Fiz a conta com o seu faturamento e a sua folha, ponto por ponto: só no que você marcou dá <b>' + brl(c.calc) + ' por mês</b>' + (c.chute > c.calc * 1.3 ? ', e o resto você sente em lugares que ainda não apareceram aqui.' : c.chute < c.calc * 0.7 ? '. Quase todo dono erra para menos: o vazamento de verdade é maior do que parece.' : '. Seu chute bate com a conta.')
      : 'Você não sabia o número, e tudo bem. Fiz a conta com o seu faturamento e a sua folha, ponto por ponto: dá <b>' + brl(c.calc) + ' por mês</b>.'
    return { k: 'SEU NÚMERO', h: 'Pelos seus números, são ' + brl(ano) + ' por ano saindo do seu caixa.',
      vis: { t: 'contador', v: brl(ano), num: ano, rot: 'por ano, se nada mudar' },
      p: [cmp, 'Esse dinheiro paga <b>' + meses + ' meses de um funcionário</b> de R$ 3.000. No resultado eu mostro <b>de onde vem cada real</b> e o plano para recuperar.'] }
  }
  // ordem de preferência por resposta; pega o primeiro que ainda não apareceu neste Raio-X
  function opcoesImp(p, vals) {
    var v = vals[0], k = p.chave, has = function (x) { return vals.indexOf(x) >= 0 }
    if (k === 'perfil') return { dono: ['br_eua'], gestor: ['mck'], func: ['ms'], ganhar: ['demanda'] }[v]
    if (k === 'ramo') return { comercio: ['p_mercado', 'br_eua'], food: ['p_food', 'hbr'], servico: ['p_servico', 'hbr'], oficina: ['p_oficina', 'hbr60'], industria: ['ind', 'p_distribuidora'], outro: ['p_outro', 'br_eua'] }[v]
    if (k === 'fatura' || k === 'fatura_empresa') return [porte(v) || 'mck', 'lucas']
    if (k === 'investe') return ['lucas', 'mck', 'cit_rafael']
    if (k === 'dores') return has('atendimento') ? ['hbr', 'cit_carla', 'hbr60', 'fecha'] : has('vendas') ? ['hbr', 'hbr60', 'fecha'] : ['fecha', 'mck', 'cit_rafael']
    if (k === 'perda') return R.perfil === 'A' ? [perdaImp()] : ['fecha', 'mck']
    if (k === 'folha') return ['mck', 'ms']
    if (k === 'objetivo') return { empresa: ['mck', 'ms'], cargo: ['pwc'], fora: ['demanda'] }[v]
    if (k === 'area') return v === 'ti' ? ['mck', 'pwc'] : v === 'vendas' || v === 'atendimento' ? ['hbr', 'pwc'] : ['pwc', 'ms', 'p_agentes']
    if (k === 'dev') return v === 'sim' ? ['producao', 'mck'] : ['p_agentes', 'pwc']
    if (k === 'trava') return ['p_renata', 'cit_juliana', 'lucas']
    if (k === 'hoje') return { clt: ['pwc', 'ms'], autonomo: ['demanda', 'br_eua'], dev: ['dev', 'pwc'], negocio: ['br_eua', 'demanda'] }[v]
    if (k === 'quer') return { aprender: ['ms', 'pwc'], producao: ['producao', 'mck'], softwarehouse: ['demanda', 'br_eua', 'mck', 'pwc'], produto: ['demanda', 'br_eua', 'mck', 'pwc'] }[v]
    if (k === 'usa_ia') return ['p_renata', 'p_agentes', 'cit_juliana', 'dev']
    if (k === 'prazo') return ['p_daniela', 'p_renata', 'lucas', 'cit_juliana']
    return []
  }
  var impVistos = {}
  function escolheImp(p, vals) {
    var l = opcoesImp(p, vals) || []
    ultImp = ''
    for (var i = 0; i < l.length; i++) {
      var x = l[i] === 'lucas' ? provaImp() : l[i], id = l[i] === 'lucas' ? 'lucas' : typeof x === 'string' ? x : x.h
      if (!impVistos[id]) { impVistos[id] = 1; ultImp = id; return typeof x === 'string' ? IMP[x] : x }
    }
    return null
  }
  function visHtml(v) {
    if (!v) return ''
    if (v.t === 'barras') return '<div class="vis barras"><p class="vis-t">' + esc(v.tit) + '</p>' + v.itens.map(function (it, i) {
      return '<div class="bar' + (it[2] ? ' eu' : '') + '"><span>' + esc(it[0]) + '</span><div class="trilho"><i style="width:' + it[1] + '%;animation-delay:' + (150 + i * 180) + 'ms"></i></div><b>' + String(it[1]).replace('.', ',') + '%</b></div>' }).join('') + '</div>'
    if (v.t === 'medidor') { var c = 2 * Math.PI * 52, off = c * (1 - v.v / 100)
      return '<div class="vis medidor"><svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="52" class="m-fundo"/><circle cx="60" cy="60" r="52" class="m-arco" style="stroke-dasharray:' + c.toFixed(1) + ';--c:' + c.toFixed(1) + ';stroke-dashoffset:' + off.toFixed(1) + '"/></svg><div class="m-num"><b data-conta="' + v.v + '">' + v.v + '%</b></div><p>' + esc(v.rot) + '</p></div>' }
    if (v.t === 'contador') return '<div class="vis contador"><b' + (v.num ? ' data-brl="' + v.num + '"' : '') + '>' + esc(v.v) + '</b><p>' + esc(v.rot) + '</p></div>'
    if (v.t === 'manchete') return '<div class="vis manchete"><div class="mc-topo"><span>' + esc(v.veic) + '</span></div><h3>' + esc(v.tit) + '</h3>' + (v.res ? '<p>' + esc(v.res) + '</p>' : '') +
      (v.barras ? '<div class="mc-barras">' + v.barras.map(function (b) { return '<div class="' + (b[2] ? 'eu' : '') + '"><i style="height:' + (b[1] * 2) + '%"></i><b>' + String(b[1]).replace('.', ',') + '%</b><span>' + b[0] + '</span></div>' }).join('') + '</div>' : '') + '</div>'
    if (v.t === 'prova') return '<div class="vis prova"><div class="pv-nums">' + v.nums.map(function (n) { return '<div><b>' + n[0] + '</b><span>' + esc(n[1]) + '</span></div>' }).join('') + '</div>' +
      (v.logos.length ? '<p class="pv-t">Já coloquei IA na operação de</p><div class="pv-logos">' + v.logos.map(function (l) { return '<span' + (l.esc ? ' class="esc"' : '') + '><img src="' + l.src + '" alt="' + esc(l.n) + '" loading="eager"></span>' }).join('') + '</div>' : '') + '</div>'
    if (v.t === 'citacao') return '<figure class="vis citacao"><span class="aspas">“</span><blockquote>' + esc(v.txt) + '</blockquote><figcaption><b>' + esc(v.nome) + '</b> · ' + esc(v.q) + '</figcaption></figure>'
    if (v.t === 'foto') return '<figure class="vis foto' + (v.print ? ' print' : '') + '"><img src="' + v.src + '" alt="' + (v.print ? 'Feedback de cliente no WhatsApp' : esc(v.leg)) + '" loading="eager">' + (v.leg ? '<figcaption>' + esc(v.leg) + '</figcaption>' : '') + '</figure>'
    return ''
  }
  function contaSobe(el) {
    if (!el) return
    var alvo = +el.getAttribute('data-brl') || +el.getAttribute('data-conta'), brlMode = el.hasAttribute('data-brl'), t0 = Date.now()
    var fmt = function (x) { return brlMode ? brl(x) : Math.round(x) + '%' }
    var passo = function () { var k = Math.min(1, (Date.now() - t0) / 1100); el.textContent = fmt(alvo * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(passo) }
    el.textContent = fmt(0); requestAnimationFrame(passo); setTimeout(function () { el.textContent = fmt(alvo) }, 1500)
  }

  var ultImp = ''
  var GUIAS = { sebrae: 'Guia da IA no pequeno negócio', hbr: 'Guia do atendimento que vende 7 vezes mais', ibge: 'Guia da IA na indústria', ibgeDemo: 'Guia para a sua empresa não fechar',
    mck: 'Guia para fazer a IA render na sua empresa', ms: 'Guia para virar referência em IA no trabalho', pwc: 'Guia para ganhar mais sabendo IA' }
  var ESTUDOS = { sebrae: 'estudo-sebrae-ia-pequenos-negocios', hbr: 'estudo-harvard-tempo-de-resposta', ibge: 'estudo-ibge-ia-na-industria',
    ibgeDemo: 'estudo-ibge-empresas-que-fecham', mck: 'estudo-mckinsey-ia-que-trava', ms: 'estudo-microsoft-linkedin-ia-no-trabalho', pwc: 'estudo-pwc-salario-de-quem-sabe-ia' }
  function estudoHtml(f) {
    if (!ESTUDOS[f]) return ''
    return '<a class="imp-pdf" id="imp-pdf" data-f="' + f + '" href="/lucas/estudos/' + ESTUDOS[f] + '.pdf" target="_blank" rel="noopener">' +
      '<span class="imp-pdf-ic">GUIA</span><span><b>Grátis: ' + GUIAS[f] + '</b><small>Guia prático: o dado explicado, 5 dicas para aplicar hoje e o caminho certo para a sua empresa</small></span></a>'
  }
  // §20/§22: toda tela de impacto fecha com O QUE EU ENTREGO (3 entregas + resultado + quem já fez). Menos eu, mais o que volta para o cliente.
  // o: promessa · b: entregas · r: resultado em dinheiro/tempo · q: case real (prints/depoimentos autorizados)
  var IMPL = { o: 'Eu coloco IA rodando dentro da sua empresa, com a minha equipe.', b: ['Atendente de IA no WhatsApp: responde em segundos e te passa só o que é venda', 'Agente que cobra orçamento, lembra cliente e recupera venda parada', 'Painel do dinheiro: onde escapa, quanto volta, toda semana'], r: 'Você só aprova. Eu meço o ganho em reais toda semana.', q: 'Patrícia, contabilidade em Aparecida: fechamento de 8 dias para 3.' }
  var REC = { o: 'Eu tenho um sistema que atende o seu WhatsApp por você.', b: ['Responde em segundos, 24 horas, até domingo de madrugada', 'Tira dúvida de preço, agenda e confirma sozinho', 'Te chama só quando é venda ou quando precisa de você'], r: 'O cliente que esperava e ia embora agora fecha com você.', q: 'Carla, clínica em Goiânia: "hoje ele responde e agenda sozinho".' }
  var GES = { o: 'Eu tenho um sistema que faz isso: o Gesthor.', b: ['Caixa, estoque, Pix e nota fiscal num lugar só, até sem internet', 'IA avisa onde o dinheiro está escapando antes de virar prejuízo', 'Sócio de IA que lança pedido e cobra cliente pelo WhatsApp'], r: 'Você enxerga o seu dinheiro todo dia, sem abrir planilha.', q: 'Rogério, mercadinho em Trindade: caixa e estoque no celular.' }
  var MEN = { o: 'Na minha mentoria você monta isso com o seu caso real.', b: ['Do zero ao primeiro sistema de IA rodando, comigo do lado', 'Agentes, automações e Claude Code no seu problema, não em exemplo de curso', 'Eu reviso o que você construir e te destravo no mesmo dia'], r: 'Você sai com algo rodando e sabendo cobrar por isso.', q: 'Fábio, assistência técnica em Uberlândia, montou os próprios agentes.' }
  var SH = { o: 'Eu te entrego o sistema pronto, com a sua marca, para vender.', b: ['Software com código-fonte, pronto para revender para empresas', 'Passo a passo para fechar a primeira empresa e cobrar mensalidade', 'Eu do lado na primeira entrega, para você não queimar o cliente'], r: 'Você vende como dono do sistema, não como freelancer por hora.', q: 'Sérgio, auto center em Goiânia, usa um desses todo dia.' }
  var DEV = { o: 'Eu ponho o seu sistema no ar do jeito certo.', b: ['Servidor, banco, login e pagamento funcionando de verdade', 'Segurança revisada antes de entrar cliente', 'Plano para transformar o sistema em venda recorrente'], r: 'Projeto parado no teste vira produto que cobra todo mês.', q: 'Renata, estúdio de pilates em Brasília: sistema no ar em um fim de semana.' }
  var SOL = {
    br_eua: { o: 'Eu coloco um ecossistema de IA na sua empresa.', b: ['Prospecção: a IA acha e aborda cliente novo', 'Atendimento: responde e vende no WhatsApp sozinha', 'Financeiro: mostra onde o dinheiro escapa'], r: 'Três frentes trabalhando juntas enquanto você cuida do negócio.', q: 'Rogério, mercadinho em Trindade: caixa e estoque no celular.' },
    demanda: SH,
    hbr: REC, cit_carla: REC, p_servico: REC,
    hbr60: { o: 'Eu coloco um agente que corre atrás de cada orçamento.', b: ['Cobra no mesmo dia, sozinho, no WhatsApp do cliente', 'Lembra de novo em 2 e 5 dias, sem parecer chato', 'Te avisa na hora em que o cliente responde'], r: 'Orçamento esquecido na gaveta vira venda fechada.', q: 'Marcelo, distribuidora em Anápolis: o vendedor parou de digitar e voltou a vender.' },
    ind: { o: 'Eu monto previsão de demanda e compras com IA nos dados que você já tem.', b: ['Quanto comprar de cada item, antes de faltar', 'Pedido de cliente lido por áudio e foto, lançado sozinho', 'Alerta de estoque parado e de margem caindo'], r: 'Menos dinheiro parado em estoque, menos venda perdida por falta.', q: 'Marcelo, distribuidora em Anápolis.' },
    mck: IMPL, cit_rafael: IMPL, p_outro: IMPL, lucas: IMPL,
    fecha: GES, p_mercado: GES, p_food: GES, p_oficina: GES,
    p_distribuidora: { o: 'O Sócio do Gesthor trabalha no seu pedido.', b: ['Lê o pedido que chega por áudio e foto', 'Confere estoque e lança no sistema', 'Cobra o cliente pelo WhatsApp e só pede a sua aprovação'], r: 'O vendedor volta a vender em vez de digitar.', q: 'Marcelo, distribuidora em Anápolis.' },
    ms: MEN, pwc: MEN, p_renata: MEN, cit_juliana: MEN,
    p_agentes: { o: 'Eu te entrego os agentes prontos para ligar.', b: ['Atendem, cadastram e respondem pelo seu time', 'Ligados no seu WhatsApp e nos seus sistemas', 'Passo a passo para instalar numa tarde'], r: 'Trabalho repetitivo sai da sua mesa no mesmo dia.', q: 'Fábio, assistência técnica em Uberlândia.' },
    p_daniela: { o: 'Eu te entrego os prompts prontos que fazem o trabalho.', b: ['Financeiro, marketing e atendimento em minutos', 'Funciona até na versão grátis do ChatGPT', 'É copiar, colar e ter o resultado'], r: 'O que levava uma tarde sai em meia hora.', q: 'Daniela, loja de roupas em Goiânia: fechou o mês em meia hora.' },
    dev: DEV, producao: DEV
  }
  function solHtml(id) {
    var x = SOL[id] || (R.perfil === 'A' ? IMPL : R.perfil === 'B' && R.objetivo !== 'fora' ? IMPL : (R.quer === 'softwarehouse' || R.quer === 'produto') ? SH : MEN)
    var n = PROVA.num
    return '<div class="imp-sol"><span class="sol-k">O QUE EU ENTREGO PARA VOCÊ</span><h3>' + esc(x.o) + '</h3><ul>' +
      x.b.map(function (t) { return '<li>' + esc(t) + '</li>' }).join('') + '</ul>' +
      '<p class="sol-r"><b>Resultado:</b> ' + esc(x.r) + '</p>' +
      (x.q ? '<small>Quem já fez comigo: ' + esc(x.q) + '</small>' : '') +
      '<div class="sol-n"><b>' + n.empresas + '</b> empresas · <b>' + n.mentorados + '</b> mentorados · <b>' + n.estados + '</b> estados</div></div>'
  }
  // faixa "analisando o seu perfil": o que a pessoa já respondeu, para a tela parecer (e ser) sobre ela
  function perfilHtml() {
    var t = []
    var quem = { dono: 'Dono ou sócio', gestor: 'Diretor ou gestor', func: 'Trabalha numa empresa', ganhar: 'Quer renda com IA' }[R.quem]
    if (quem) t.push(quem)
    if (ROT.ramo) t.push(ROT.ramo)
    if (ROT.hoje) t.push(ROT.hoje)
    if (ROT.area) t.push('Área: ' + ROT.area)
    var fx = ROT.fatura || ROT.fatura_empresa
    if (fx && fx !== 'Não sei') t.push('Fatura ' + fx.replace(/^Até/, 'até') + '/mês')
    if (Array.isArray(R.dores) && R.dores.length) t.push(R.dores.length + (R.dores.length > 1 ? ' vazamentos marcados' : ' vazamento marcado'))
    if (ROT.quer) t.push(ROT.quer)
    if (t.length < 2) return ''
    return '<div class="imp-perfil"><span>ANALISANDO O SEU PERFIL</span><div>' + t.map(function (x) { return '<i>' + esc(x) + '</i>' }).join('') + '</div></div>'
  }
  function feedback(base, f, usaIA, vals) {
    var p = atual, imp = escolheImp(p, vals || [])
    var c = contagem(), ultimo = !proxima()
    if (!imp) imp = { k: 'ANOTADO', h: base.replace(/<[^>]+>/g, ''), p: [] }
    var fonte = imp.f ? FONTES[imp.f] : null
    setTimeout(function () {
      mostra('<div class="meta"><span>' + c.feitas + ' de ' + c.total + ' respondidas</span>' + seloHtml() + '</div>' +
        '<div class="imp"><div class="fb" id="fb"><div class="av p"></div><div class="bal">' + base + '</div></div>' +
        perfilHtml() + '<span class="imp-k">' + esc(imp.k) + '</span><h2 class="imp-h">' + esc(imp.h) + '</h2>' + visHtml(imp.vis) +
        (imp.p || []).map(function (t) { return '<p class="imp-p">' + t + '</p>' }).join('') +
        (fonte ? '<p class="imp-f">Fonte: ' + esc(fonte.n) + ', ' + esc(fonte.d) + '. <a href="' + fonte.u + '" target="_blank" rel="noopener">Ver a fonte</a></p>' : '') +
        solHtml(ultImp) + estudoHtml(imp.f) +
        '</div>' +
        '<div class="seg-fixo"><button class="btn ouro" type="button" id="seg">' + (ultimo ? 'Ver meu resultado' : 'Continuar') + '</button><a href="#" id="voltar" class="voltar">voltar</a></div>')
      sobeSelo(f.selo)
      contaSobe(document.querySelector('[data-conta],[data-brl]'))
      rt('RaioXImpacto', { pergunta: p.chave, tipo: imp.vis ? imp.vis.t : 'texto' })
      $('#seg').onclick = avancar
      var pdf = $('#imp-pdf'); if (pdf) pdf.onclick = function () { rt('EstudoPdf', { estudo: pdf.getAttribute('data-f'), pergunta: p.chave }) }
      $('#voltar').onclick = function (e) { e.preventDefault(); voltar() }
      if (usaIA) {
        var bal = $('#fb .bal'), antes = bal.innerHTML
        post('/api/raiox/fala', { base: base.replace(/<[^>]+>/g, ''), contexto: ctx() }, 2600).then(function (j) {
          if (j.texto && j.texto.length > 20 && bal.isConnected && bal.innerHTML === antes) { bal.innerHTML = esc(j.texto); bal.classList.remove('aparece'); void bal.offsetWidth; bal.classList.add('aparece') }
        }).catch(function () {})
      }
    }, 380)
  }

  function avancar() {
    var id = proxima()
    if (id) return pergunta(id)
    analisando()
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
  var MEIO_FOLHA = { so: 0, ate10k: 6000, ate30k: 20000, ate100k: 60000, '100kmais': 150000 }
  // premissas por ponto de vazamento: [base, fração, rótulo, como explico a conta]
  var TAXA = {
    atendimento: ['fat', 0.05, 'Cliente que esperou no WhatsApp e comprou no concorrente', 'Quem responde em até 1 hora tem quase 7 vezes mais chance de fechar (Harvard Business Review)'],
    vendas: ['fat', 0.06, 'Orçamento e venda que ninguém cobrou', 'Orçamento sem retorno no mesmo dia esfria e vira não'],
    compras: ['fat', 0.03, 'Estoque parado ou faltando na hora da venda', 'Mercadoria parada, vencida ou em falta na hora da venda'],
    caixa: ['fat', 0.02, 'Decisão sem previsão: juros, desconto e correria', 'Juros, desconto forçado e compra de última hora'],
    manual: ['folha', 0.25, 'Hora paga em digitação, planilha e retrabalho', '1 de cada 4 horas pagas vai para tarefa que a IA já faz sozinha'],
    dados: ['folha', 0.08, 'Tempo da equipe procurando informação espalhada', 'Tempo caçando dado em planilha, caderno e WhatsApp']
  }
  function contaPerda() {
    var fat = MEIO_FAT[R.perfil === 'A' ? R.fatura : R.fatura_empresa] || 80000
    var fo = MEIO_FOLHA[R.folha], folhaMedia = fo == null, soEu = R.folha === 'so'
    if (folhaMedia) fo = Math.round(fat * 0.22 / 100) * 100 // sem resposta: folha média de 22% do faturamento
    if (soEu) fo = Math.max(3000, Math.round(fat * 0.12 / 100) * 100) // sem equipe: o tempo do dono
    var ds = (R.dores || []).length ? R.dores : ['atendimento', 'manual']
    var estoque = /comercio|food|industria/.test(R.ramo || '')
    var linhas = ds.filter(function (d) { return TAXA[d] }).map(function (d) {
      var t = TAXA[d], pct = d === 'compras' && estoque ? 0.04 : t[1], base = t[0] === 'fat' ? fat : fo
      return { d: d, rot: t[2], v: Math.round(base * pct / 50) * 50, como: Math.round(pct * 100) + '% de ' + (t[0] === 'fat' ? brl(fat) + ' de faturamento' : brl(fo) + (soEu ? ' do valor do seu tempo' : ' de folha')) + '. ' + t[3] }
    })
    var soma = linhas.reduce(function (a, l) { return a + l.v }, 0), teto = Math.round(fat * 0.3)
    if (soma > teto) linhas.forEach(function (l) { l.v = Math.round(l.v * teto / soma / 10) * 10; l.como += ' Ajustado para o total não passar de 30% do faturamento.' })
    var calc = linhas.reduce(function (a, l) { return a + l.v }, 0)
    var chute = MEIO_PERDA[R.perda] || 0
    // chute acima da conta: entra com peso de 1/3 numa linha própria (a conta pesa mais que a sensação)
    var total = chute > calc ? Math.round((calc * 2 + chute) / 3 / 50) * 50 : calc
    linhas.sort(function (a, b) { return b.v - a.v })
    if (total > calc) linhas.push({ d: 'chute', rot: 'O que você sente e ainda não entrou na conta', v: total - calc, como: 'Seu chute foi ' + brl(chute) + ' por mês. Ele entra com peso de 1/3 sobre a conta dos seus números.' })
    return { fat: fat, folha: fo, folhaMedia: folhaMedia, soEu: soEu, linhas: linhas, calc: calc, chute: chute, total: total }
  }
  function calcula() {
    if (R.perfil === 'A' || (R.perfil === 'B' && R.objetivo !== 'fora' && R.dev !== 'sim')) {
      var c = contaPerda()
      return { tipo: 'perda', v: c.total * 12, conta: c }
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
    var n = lead.nome ? esc(lead.nome.split(' ')[0]) + ', ' : ''
    return numero.tipo === 'perda'
      ? '<p class="ola">' + n + (n ? 'v' : 'V') + 'ocê está deixando de ganhar</p><div class="num perda" id="num">R$ 0</div><p class="num-sub">por ano, pelo que você me contou. Todo mês sem IA, <b>' + brl(numero.v / 12) + '</b> vão embora da sua empresa.</p>'
      : '<p class="ola">' + n + (n ? 'v' : 'V') + 'ocê está deixando na mesa</p><div class="num perda" id="num">R$ 0</div><p class="num-sub">por mês, pelo que você me contou. Esse dinheiro já está sendo faturado por quem começou antes de você.</p>'
  }

  // §19.4: a perda detalhada (por mês, semana, dia, "hoje até agora" e de onde vem)
  function porMes() { return numero.tipo === 'perda' ? numero.v / 12 : numero.v }
  function vazamentos() {
    var m = porMes()
    if (numero.conta && numero.conta.linhas.length) return numero.conta.linhas.map(function (l) { return [l.rot, l.v, l.como] })
    if (numero.tipo === 'perda') return [['Cliente que esperou e foi no concorrente', m * 0.4], ['Hora da equipe em tarefa repetida', m * 0.35], ['Decisão no chute, sem número', m * 0.25]]
    return [['Cliente que quer IA e ninguém atende', m * 0.45], ['Projeto que você não sabe cobrar', m * 0.35], ['Mês aprendendo sozinho, sem faturar', m * 0.2]]
  }
  function perdaHtml() {
    var m = porMes(), dia = m / 30, vz = vazamentos(), maior = vz[0][1]
    return '<div class="card perda-viva"><h3>Enquanto você lê isso</h3>' +
      '<div class="pv-tiles"><div><span>por mês</span><b>' + brl(m) + '</b></div><div><span>por semana</span><b>' + brl(m * 12 / 52) + '</b></div><div><span>por dia</span><b>' + brl(dia) + '</b></div></div>' +
      '<p class="pv-hoje">Só hoje, até agora, já foram <b id="pv-hoje">R$ 0,00</b></p></div>' +
      '<div class="card"><h3>De onde vem esse número</h3><div class="vaza">' + vz.map(function (v) {
        return '<div><p><span>' + esc(v[0]) + '</span><b>' + brl(v[1]) + '/mês</b></p><i style="--w:' + Math.max(8, Math.round(v[1] / maior * 100)) + '%"></i>' + (v[2] ? '<small>' + esc(v[2]) + '</small>' : '') + '</div>' }).join('') + '</div>' +
      comoHtml() +
      '<p class="vaza-fim">Se nada mudar: <b>' + brl(m * 12) + '</b> em 1 ano e <b>' + brl(m * 36) + '</b> em 3 anos.</p></div>'
  }
  function comoHtml() {
    var c = numero.conta; if (!c) return ''
    var it = ['Faturamento: <b>' + brl(c.fat) + '/mês</b> (meio da faixa que você marcou)',
      c.soEu ? 'Sem equipe: seu tempo vale <b>' + brl(c.folha) + '/mês</b>, 12% do faturamento' : 'Folha: <b>' + brl(c.folha) + '/mês</b>' + (c.folhaMedia ? ' (média de 22% do faturamento, porque você não sabia)' : ' (meio da faixa que você marcou)'),
      'Soma dos pontos que você marcou, com as premissas acima: <b>' + brl(c.calc) + '/mês</b>, limitada a 30% do faturamento']
    if (c.chute && c.total > c.calc) it.push('Seu chute: <b>' + brl(c.chute) + '/mês</b>. Entra com peso 1/3, a conta com peso 2/3: <b>' + brl(c.total) + '/mês</b>')
    else if (c.chute) it.push('Seu chute: <b>' + brl(c.chute) + '/mês</b>, abaixo da conta. Fico com a conta: quase todo dono erra para menos')
    return '<details class="como"><summary>Como eu calculei</summary><ul>' + it.map(function (t) { return '<li>' + t + '</li>' }).join('') + '</ul><p>Estimativa com premissas de mercado, não promessa. Na call eu refaço com os números reais da sua operação.</p></details>'
  }
  function tickHoje() {
    var el = $('#pv-hoje'); if (!el) return
    var dia = porMes() / 30
    function f() { if (!document.body.contains(el)) return; var d = new Date(), s = d.getHours() * 3600 + d.getMinutes() * 60 + d.getSeconds() + d.getMilliseconds() / 1000
      el.textContent = 'R$ ' + (dia * s / 86400).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); setTimeout(f, 250) }
    f()
  }

  // §19.4: prova do que está sendo vendido e o que vem dentro
  var PROVAS = {
    gesthor: ['04_mercadinho_rogerio', '05_lanchonete_aline', '06_autocenter_sergio'], recepcionista: ['01_clinica_carla', '03_contabilidade_patricia'],
    claude: ['09_claude_code_renata', '08_agentes_fabio'], mentoria: ['08_agentes_fabio', '07_prompts_daniela', '09_claude_code_renata'],
    caixai: ['06_autocenter_sergio', '04_mercadinho_rogerio', '05_lanchonete_aline'], softwarehouse: ['06_autocenter_sergio', '02_distribuidora_marcelo'],
    projeto: ['01_clinica_carla', '02_distribuidora_marcelo', '03_contabilidade_patricia'], agentes: ['02_distribuidora_marcelo', '01_clinica_carla', '03_contabilidade_patricia'],
    individual: ['08_agentes_fabio', '09_claude_code_renata'], projetoBC: ['09_claude_code_renata', '06_autocenter_sergio']
  }
  var INCLUI = {
    projeto: ['Raio-X ao vivo da sua operação, com os seus números', 'O mapa do que a IA assume primeiro e quanto volta', 'Prazo e investimento na mesa, sem enrolação'],
    agentes: ['Raio-X ao vivo de onde o dinheiro escapa', 'Quais agentes resolvem primeiro, ligados ao seu WhatsApp e sistemas', 'Prazo e retorno esperado de cada um'],
    individual: ['Conversa comigo antes, para ver se faz sentido', 'Raio-X da sua situação na própria call', 'Plano de semana a semana'],
    projetoBC: ['Escopo do sistema que você quer construir', 'Prazo e como ele começa a dar dinheiro', 'Projeto feito por mim e pela minha equipe'],
    gesthor: ['Caixa, estoque, Pix e nota fiscal nos 27 estados', 'O Sócio de IA avisando onde o dinheiro escapa', 'Funciona até sem internet', '3 dias grátis para testar'],
    recepcionista: ['Responde e agenda no seu WhatsApp 24 horas', 'Fala do jeito da sua empresa', 'Te chama só quando vale dinheiro'],
    claude: ['Instalação em 5 minutos', 'A fórmula do pedido que a IA acerta de primeira', 'Construir e publicar um sistema de verdade', 'Os 10 erros que todo iniciante comete'],
    mentoria: ['Grupo comigo e com a equipe para montar a sua IA', 'Aulas gravadas na plataforma', 'Revisão do que você construir', 'Resposta em até 1 dia útil'],
    caixai: ['Código-fonte do sistema com IA, com a sua marca', 'Instalação no seu servidor', 'O passo a passo para vender para a primeira loja'],
    softwarehouse: ['Código dos sistemas com a sua marca', 'Mentoria comigo para montar a oferta', 'Os primeiros contatos para abordar', 'Instalação no seu servidor']
  }
  var BUMPS = {}
  try { BUMPS = JSON.parse(($('#rx-bumps') || {}).textContent || '{}') } catch (e) {}

  function captura() {
    var nomeTit = R.perfil === 'C' || R.objetivo === 'fora' ? 'Seu Raio-X está pronto' : 'Seu Raio-X está pronto'
    mostra('<div class="meta"><span>Último passo</span>' + seloHtml() + '</div>' +
      '<div class="borrado"><div class="dentro">' + numeroHtml().replace('R$ 0', brl(numero.v)) + '<div class="card" style="margin-top:12px"><h3>O que eu faria no seu lugar</h3><div class="lista"><div>' + passosIA.map(esc).join('</div><div>') + '</div></div></div></div></div>' +
      '<h2 class="q" style="margin-top:0">' + nomeTit + '. Para onde eu mando?</h2>' +
      '<form id="cap" novalidate><div class="campo"><label for="c-nome">Seu nome</label><input id="c-nome" autocomplete="name" maxlength="80" required></div>' +
      '<div class="campo"><label for="c-zap">Seu WhatsApp com DDD</label><input id="c-zap" inputmode="tel" autocomplete="tel" placeholder="(62) 99999-9999" required><small>Mando o resultado e o seu guia grátis. Sem spam: quem fala com você sou eu.</small></div>' +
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
    if (R.perfil === 'A') return { url: '/lucas/materiais/ia-no-seu-ramo.pdf', t: 'Guia da IA no seu ramo: o que já dá dinheiro nas empresas como a sua' }
    if (R.perfil === 'B' && R.objetivo !== 'fora') return { url: '/lucas/materiais/7-cargos-da-ia.pdf', t: 'Guia dos 7 cargos que a IA está criando (e quanto pagam)' }
    return { url: '/lucas/materiais/5-jeitos-de-ganhar-com-ia.pdf', t: 'Guia dos 5 jeitos de ganhar dinheiro com IA em 2027' }
  }
  function zapLink() {
    var linhas = ['Oi Lucas! Fiz o Raio-X de IA no site.', 'Nome: ' + lead.nome]
    Object.keys(ROT).forEach(function (k) { linhas.push(k + ': ' + ROT[k]) })
    linhas.push('Caminho: ' + oferta.h)
    return 'https://wa.me/' + ZAP + '?text=' + encodeURIComponent(linhas.join('\n'))
  }
  function linkCheckout(slug, extras) {
    var p = new URLSearchParams({ w: lead.whatsapp, nome: lead.nome, utm_source: 'raiox', utm_content: R.perfil + '-' + oferta.k })
    if (extras && extras.length) p.set('extras', extras.join(','))
    return '/checkout/' + slug + '/?' + p.toString()
  }
  function marcados() { return [].slice.call(document.querySelectorAll('.bumps input:checked')).map(function (c) { return c.getAttribute('data-k') }) }

  function resultado() {
    var o = oferta, pdf = pdfDe(), bs = o.slug ? (BUMPS[o.slug] || []) : []
    rt('RaioXResultado', { oferta: o.k, ramo: R.perfil, valor: numero.v })
    if (o.call) volta.guarda()
    var corpoOferta
    if (o.call) {
      corpoOferta = '<div class="preco"><s>R$ 997</s><strong>R$ 0</strong><span>call de 30 min · só até ' + dataFim() + '</span></div>' +
        '<div class="acoes" style="margin-top:12px"><button class="btn ouro" type="button" id="agendar">Escolher meu horário grátis</button>' +
        '<a class="btn zap" href="' + zapLink() + '" target="_blank" rel="noopener" id="zap">Prefiro falar no WhatsApp</a></div>'
    } else {
      corpoOferta = '<div class="preco">' + (o.de ? '<s>' + o.de + '</s>' : '') + '<strong>' + o.preco + '</strong><span>' + o.unid + '</span></div>' +
        (bs.length ? '<div class="bumps"><p class="bumps-tit">Sugestão minha para acelerar o resultado</p>' + bs.map(function (b) {
          return '<label class="bump"><input type="checkbox" data-k="' + b.k + '"><span><b>Sugiro acrescentar: ' + esc(b.nome) + '</b>' + esc(b.texto) + ' <em>' + (b.de ? '<s>' + b.de + '</s> ' : '') + '+ ' + b.preco + '</em></span></label>' }).join('') + '</div>' : '') +
        (o.pos ? '<p class="num-sub" style="margin-top:8px">' + esc(o.pos) + '</p>' : '') +
        '<div class="acoes" style="margin-top:12px"><a class="btn ouro" id="comprar" href="' + (o.slug ? linkCheckout(o.slug) : o.link) + '">' + o.cta + '</a>' +
        (o.alt ? '<a class="btn sec" id="comprar-alt" href="' + linkCheckout(o.alt.slug) + '">' + esc(o.alt.t) + '</a>' : '') +
        '<a class="btn zap" href="' + zapLink() + '" target="_blank" rel="noopener" id="zap">Prefiro falar no WhatsApp</a></div>' +
        '<div class="garantia" style="margin-top:10px"><span>Pagamento seguro</span><span>Garantia de 7 dias</span>' + (o.slug ? '<span>Pix ou cartão</span>' : '') + '</div>'
    }
    var provas = (PROVAS[o.k] || []).map(function (a) { return '<img src="/funil/provas/' + a + '.webp" alt="Feedback de cliente no WhatsApp" loading="lazy">' }).join('')
    var inclui = INCLUI[o.k] ? '<ul class="inclui">' + INCLUI[o.k].map(function (t) { return '<li>' + esc(t) + '</li>' }).join('') + '</ul>' : ''
    mostra('<div class="faixa"><span>' + (o.call ? 'Raio-X grátis só até ' + dataFim() : 'Condição do Raio-X vale até ' + dataFim()) + '</span><b class="cont">--</b></div>' +
      '<div class="res"><div>' + seloHtml() + numeroHtml() + '</div>' + perdaHtml() +
      '<div class="card"><h3>O que eu faria no seu lugar</h3><div class="lista"><div>' + passosIA.map(esc).join('</div><div>') + '</div></div></div>' +
      '<p class="vira">Dá para parar de perder isso. É assim que eu faço:</p>' +
      '<div class="card oferta"><div class="of-tipo">' + esc(o.tipo) + '</div><h2>' + esc(o.h) + '</h2><p>' + esc(o.p) + '</p>' + inclui +
      (provas ? '<div class="provas-of"><span>Quem já fez comigo</span><div>' + provas + '</div></div>' : '') + corpoOferta + '</div>' +
      '<a class="pdf" href="' + pdf.url + '" target="_blank" rel="noopener" id="pdf"><span class="cap"></span><span><b>Presente: ' + esc(pdf.t) + '</b>Guia prático com exemplos reais, liberado para você</span></a>' +
      (o.call ? '<p class="apoio">Quer ler antes da call? <a href="/lucas/implantacao/" target="_blank" rel="noopener">Veja como eu trabalho</a></p>' : '') +
      '</div>')
    tic(); tickHoje()
    var alvo = numero.v, el = $('#num'), ini = performance.now()
    ;(function f(t) { var k = Math.min(1, (t - ini) / 1600), e = 1 - Math.pow(1 - k, 3); el.textContent = brl(alvo * e); if (k < 1) requestAnimationFrame(f) })(ini)
    setTimeout(function () { el.textContent = brl(alvo) }, 1700) // aba em segundo plano não roda requestAnimationFrame
    $('#pdf').onclick = function () { rt('RaioXPdf', { ramo: R.perfil }) }
    $('#zap').onclick = function () { rt('Contact', { oferta: o.k }, { servidor: true }) }
    if (o.call) $('#agendar').onclick = agenda
    var comprar = $('#comprar'), alt = $('#comprar-alt')
    ;[].slice.call(document.querySelectorAll('.bumps input')).forEach(function (c) {
      c.onchange = function () {
        var ks = marcados()
        if (comprar && o.slug) comprar.href = linkCheckout(o.slug, ks)
        if (alt) alt.href = linkCheckout(o.alt.slug, ks)
        rt(c.checked ? 'bump_marcado' : 'bump_desmarcado', { oferta: o.k, bump: c.getAttribute('data-k') })
      }
    })
    if (comprar) comprar.onclick = function () { rt('RaioXOferta', { oferta: o.k, bumps: marcados().join(',') }) }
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
    volta.marcou()
    mostra('<div class="centro" style="margin-top:20px"><div class="ok-grande"><svg viewBox="0 0 24 24" fill="none" stroke-width="2.6"><path d="M5 12l5 5 9-10"/></svg></div>' +
      '<h2 class="q" style="margin:0 0 8px">Marcado, ' + esc(lead.nome.split(' ')[0]) + '.</h2><p class="de" style="font-size:17px"><b style="color:var(--tx)">' + esc(j.quando) + '</b> (horário de Brasília)</p></div>' +
      '<div class="card" style="margin-top:20px"><h3>O que acontece agora</h3><div class="lista"><div>O convite com o link da chamada chegou no seu e-mail ' + esc(lead.email) + '</div><div>Eu já recebi as suas respostas e chego na call sabendo onde mexer</div><div>Se precisar mudar, me chama no WhatsApp</div></div></div>' +
      '<div class="acoes" style="margin-top:16px">' + (j.meet ? '<a class="btn sec" href="' + esc(j.meet) + '" target="_blank" rel="noopener">Link da chamada</a>' : '') +
      '<a class="pdf" href="' + pdf.url + '" target="_blank" rel="noopener"><span class="cap"></span><span><b>Enquanto isso: ' + esc(pdf.t) + '</b>Guia prático com exemplos reais, liberado</span></a>' +
      '<a class="btn zap" href="https://wa.me/' + ZAP + '?text=' + encodeURIComponent('Oi Lucas! Marquei meu Raio-X para ' + j.quando + '.') + '" target="_blank" rel="noopener">Falar comigo no WhatsApp</a></div>')
  }

  // ------------------------------------------------------------------ "quem é o Lucas" em stories (§18.17, motor em stories.js)
  document.addEventListener('click', function (e) {
    var g = e.target.closest('[data-gaveta]')
    if (!g || !window.rxStories) return
    e.preventDefault(); window.rxStories.abre(0); rt('RaioXGaveta', { passo: contagem().feitas })
  })

  // ------------------------------------------------------------------ rede neural discreta ao fundo (do protótipo)
  function rede(cv) {
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
    var ctx2 = cv.getContext('2d'), W, H, dpr = Math.min(2, devicePixelRatio || 1)
    function tam() { W = innerWidth; H = innerHeight; cv.width = W * dpr; cv.height = H * dpr; ctx2.setTransform(dpr, 0, 0, dpr, 0, 0) }
    tam(); addEventListener('resize', tam)
    var a = 1, rnd = function () { return (a = (a * 16807) % 2147483647) / 2147483647 }
    // cérebro: dois hemisférios (elipsoides) com um sulco no meio. Tom frio e discreto (19/12: o dourado forte atrapalhava a leitura)
    var n = innerWidth < 700 ? 90 : 170, forca = innerWidth < 700 ? 0.5 : 0.6
    var pts = []; for (var i = 0; i < n; i++) { var u = rnd() * 6.283, v = Math.acos(2 * rnd() - 1), sx = Math.sin(v) * Math.cos(u), lado = sx < 0 ? -1 : 1; pts.push({ x: sx * 1.18 + lado * 0.07, y: Math.cos(v) * 0.78 - Math.abs(sx) * 0.06, z: Math.sin(v) * Math.sin(u) * 0.95, p: rnd() * 6.28 }) }
    var links = []; pts.forEach(function (p, i) { pts.forEach(function (q2, j) { if (j > i && Math.hypot(p.x - q2.x, p.y - q2.y, p.z - q2.z) < 0.36) links.push([i, j]) }) })
    var pulsos = []
    function quadro(t) {
      if (document.hidden) return requestAnimationFrame(quadro)
      ctx2.clearRect(0, 0, W, H); var ang = t / 26000, ca = Math.cos(ang), sa = Math.sin(ang)
      var Rr = W < 700 ? W * 0.6 : Math.min(H * 0.82, W * 0.5), cx = W * 0.5, cy = W < 700 ? H * 0.62 : H * 0.5
      var halo = ctx2.createRadialGradient(cx, cy, 0, cx, cy, Rr * 1.1); halo.addColorStop(0, 'rgba(150,170,210,.05)'); halo.addColorStop(1, 'rgba(150,170,210,0)'); ctx2.fillStyle = halo; ctx2.fillRect(0, 0, W, H)
      var PP = pts.map(function (p) { var x = p.x * ca - p.z * sa, z = p.x * sa + p.z * ca, s = 1.6 / (2.6 + z); return { x: cx + x * Rr * s, y: cy + p.y * Rr * s, z: z, s: s } })
      ctx2.lineWidth = W < 700 ? 1 : 1.2
      links.forEach(function (l) { var al = (0.08 + 0.12 * (2 - PP[l[0]].z - PP[l[1]].z) / 4) * forca; ctx2.strokeStyle = 'rgba(170,185,215,' + al + ')'; ctx2.beginPath(); ctx2.moveTo(PP[l[0]].x, PP[l[0]].y); ctx2.lineTo(PP[l[1]].x, PP[l[1]].y); ctx2.stroke() })
      pts.forEach(function (p, i) { var q2 = PP[i], br = 0.35 + 0.3 * Math.sin(t / 900 + p.p); ctx2.fillStyle = 'rgba(215,225,245,' + Math.min(1, (br + 0.2) * forca) + ')'; ctx2.beginPath(); ctx2.arc(q2.x, q2.y, 2 * q2.s + 0.6, 0, 6.3); ctx2.fill() })
      if (Math.random() < 0.05 && links.length) pulsos.push({ l: links[Math.random() * links.length | 0], t: 0 })
      for (var k = pulsos.length - 1; k >= 0; k--) {
        var pu = pulsos[k]; pu.t += 0.018; if (pu.t > 1) { pulsos.splice(k, 1); continue }
        var A = PP[pu.l[0]], B = PP[pu.l[1]], x = A.x + (B.x - A.x) * pu.t, y = A.y + (B.y - A.y) * pu.t
        var g = ctx2.createRadialGradient(x, y, 0, x, y, 6); g.addColorStop(0, 'rgba(240,205,140,.55)'); g.addColorStop(1, 'rgba(240,205,140,0)'); ctx2.fillStyle = g; ctx2.beginPath(); ctx2.arc(x, y, 6, 0, 6.3); ctx2.fill()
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
