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
  ;['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'ramo', 'jornada', 'fbclid'].forEach(function (k) { if (q.get(k)) origem[k] = q.get(k).slice(0, 120) })
  // §14 (spec 114): quem chega pelo post de família ou pelo link de liberdade vê a abertura de quem quer ganhar com IA
  // spec 120: veio pelo link que o Lucas mandou no Instagram (utm_content=ig-<codigo>): o servidor ja sabe quem e
  var IG = /^ig-[A-Za-z0-9]{4,20}$/.test(origem.utm_content || '') ? origem.utm_content.slice(3) : '', CONHECIDO = null
  var LIB = q.get('jornada') === 'liberdade' || /familia|liberdade/i.test(q.get('utm_campaign') || '')
  var rt = function (n, d, o) { try { return window.rt ? window.rt(n, d, o) : '' } catch (e) { return '' } }

  // ------------------------------------------------------------------ util
  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c] }) }
  function brl(v) { return 'R$\u00a0' + Math.round(v).toLocaleString('pt-BR') }
  // escassez semanal: vale até domingo 23:59:59 e reinicia toda semana
  function fimMes() { var d = new Date(); return new Date(d.getFullYear(), d.getMonth(), d.getDate() + (7 - d.getDay()) % 7, 23, 59, 59) }
  function dataFim() { var f = fimMes(); return 'domingo, ' + String(f.getDate()).padStart(2, '0') + '/' + String(f.getMonth() + 1).padStart(2, '0') + ', à meia-noite' }
  // escassez programada (decisão do Lucas): a tela mostra poucos horários na semana, caindo até domingo; a agenda real não tem limite
  var RX = window.RX_REGRAS, livres = null, agendaPronta = null
  function buscaAgenda() {
    if (!agendaPronta) agendaPronta = fetch('/api/raiox/horarios').then(function (r) { if (!r.ok) throw new Error(); return r.json() }).then(function (j) {
      livres = (j.dias || []).reduce(function (n, d) { return n + ((d.horarios || []).length) }, 0); poeVagas(); return j
    }).catch(function (e) { agendaPronta = null; throw e })
    return agendaPronta
  }
  function txVagas() {
    var n = [2, 6, 6, 5, 4, 3, 2][new Date().getDay()]
    if (livres) n = Math.min(n, livres)
    return n === 1 ? 'Resta só 1 horário nesta semana' : 'Restam só ' + n + ' horários nesta semana'
  }
  function poeVagas() { document.querySelectorAll('.vagas').forEach(function (e) { e.textContent = txVagas() }) }
  function espera(ms) { return new Promise(function (r) { setTimeout(r, ms) }) }
  function post(url, corpo, ms) {
    var ctl = window.AbortController ? new AbortController() : null
    var t = ctl ? setTimeout(function () { ctl.abort() }, ms || 8000) : 0
    return fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo), signal: ctl ? ctl.signal : undefined })
      .then(function (r) { clearTimeout(t); return r.json().catch(function () { return {} }).then(function (j) { if (!r.ok) { var e = new Error(j.detail || 'erro'); e.status = r.status; throw e } return j }) })
  }
  // contador até domingo à meia-noite
  function tic() {
    var s = Math.max(0, (fimMes() - new Date()) / 1000 | 0), D = s / 86400 | 0; s %= 86400
    var h = s / 3600 | 0; s %= 3600; var m = s / 60 | 0; s %= 60
    var t = D + 'd ' + String(h).padStart(2, '0') + 'h ' + String(m).padStart(2, '0') + 'm ' + String(s).padStart(2, '0') + 's'
    document.querySelectorAll('.cont').forEach(function (e) { e.textContent = t })
  }
  setInterval(tic, 1000)
  function ctx() { return { ig: IG, nome: (lead.nome || (CONHECIDO && CONHECIDO.primeiro_nome) || '').split(' ')[0], perfil: ramoNome(), ramo: ROT.ramo || ROT.area || '', objetivo: ROT.objetivo || ROT.quer || '', respostas: ROT } }
  function ramoNome() { return { A: 'dono ou gestor de empresa', B: 'trabalha numa empresa', C: 'quer ganhar dinheiro com IA' }[R.perfil] || '' }

  // ------------------------------------------------------------------ perguntas e falas prontas (§18.3 e §18.5)
  var INVESTE_A = [
    ['ate1k', 'Até R$ 1.000', 'Faixa de quem quer resultado rápido e sem risco. <b>É onde a maioria começa.</b>'],
    ['ate6k', 'Até R$ 6.000', 'Isso já resolve <b>uma dor inteira</b> da empresa, do começo ao fim.'],
    ['ate15k', 'Até R$ 15.000', 'Com isso dá para fazer <b>sob medida</b>, do jeito da sua operação.', 'Pronto para escalar'],
    ['15kmais', 'R$ 15 mil ou mais', 'Você trata IA como <b>investimento, não como gasto</b>. É assim que ela rende.', 'Perfil de projeto', 'PERFIL DE PROJETO']
  ]
  var INVESTE_BC = [['ate100', 'Até R$ 100', 'Começar pequeno é inteligente. <b>Eu comecei assim também.</b>'],
    ['ate400', 'Até R$ 400', 'Dá para começar de verdade sem apertar o mês. <b>É a faixa de quem é CLT e quer sair do lugar.</b>']].concat([
    ['ate1k', 'Até R$ 1.000', 'Faixa de quem quer resultado rápido e sem risco. <b>É onde a maioria começa.</b>'],
    ['ate6k', 'Até R$ 6.000', 'Com isso você já sai do básico e <b>monta algo de verdade</b>.'],
    ['ate15k', 'Até R$ 15.000', 'Com isso dá para ter <b>atenção individual</b> e ir bem mais rápido.', 'Perfil de alto nível'],
    ['15kmais', 'R$ 15 mil ou mais', 'Você trata IA como <b>investimento, não como gasto</b>. É assim que ela rende.', 'Perfil de projeto', 'PERFIL DE PROJETO']
  ])
  var DORES = [
    ['prospeccao', 'Falta cliente novo chegando'],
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
    sonho: { q: 'O que você quer conquistar com IA?', ops: [
      { v: 'extra', t: 'Uma renda extra pra respirar no fim do mês', fb: 'Começa assim mesmo. <b>Os primeiros R$ 2 mil por fora</b> mudam o mês inteiro da casa.', selo: 'Rumo à renda extra' },
      { v: 'familia', t: 'Mais tempo com a minha família', fb: 'Esse é o meu motivo também. <b>A IA faz o repetitivo</b> e eu janto com os meus filhos.', selo: 'Dono do próprio tempo', chip: 'O MESMO MOTIVO QUE O MEU' },
      { v: 'largar', t: 'Largar o emprego e ser dono do meu tempo', fb: 'Dá, e sem pular no escuro: <b>primeiro a renda por fora passa o salário</b>, depois você sai.', selo: 'Rumo à liberdade' },
      { v: 'recomeco', t: 'Recomeçar: estou sem trabalho agora', fb: 'Respira. Recomeço é a hora em que <b>aprender IA rende mais rápido</b>. Eu te mostro por onde.', selo: 'Recomeço com IA' }] },
    hoje: { q: 'Hoje você é:', ops: [
      { v: 'clt', t: 'CLT', fb: 'Muita gente que vende IA hoje começou CLT. <b>O salário banca o começo</b>, sem risco.' },
      { v: 'autonomo', t: 'Autônomo ou freela', fb: 'Autônomo que usa IA <b>atende mais cliente</b> no mesmo tempo.' },
      { v: 'dev', t: 'Dev ou agência', fb: 'Dev com IA hoje <b>entrega em dias o que levava meses</b>. Você está no lugar certo.', selo: 'Construtor' },
      { v: 'negocio', t: 'Tenho um negócio', fb: 'Ótimo. Quem já tem negócio <b>vende IA para a própria base</b> de clientes primeiro.' }] },
    quer: { q: 'O que você quer?', ops: [
      { v: 'descobrir', t: 'Ainda não sei. Quero descobrir o melhor caminho pra mim', fb: 'Perfeito. Escolher o caminho certo vale mais que <b>sair correndo para o errado</b>.' },
      { v: 'aprender', t: 'Aprender a fazer', fb: 'Aprender do jeito certo economiza <b>meses de tentativa e erro</b>.' },
      { v: 'producao', t: 'Já fiz um sistema com IA e quero pôr no ar', fb: 'A maior parte dos projetos de IA <b>para no teste</b> e nunca vai para o ar. Você já passou da parte mais difícil.', selo: 'Construtor', chip: 'PARTE DIFÍCIL FEITA' },
      { v: 'softwarehouse', t: 'Ter minha software house', fb: 'Você pensa como empresário. Quem vende software com IA hoje <b>cobra recorrência, não hora</b>.', selo: 'Dono de software house' },
      { v: 'produto', t: 'Ter um produto pronto para vender já', fb: 'Produto pronto é o atalho: você <b>pula a parte de construir</b> e vai direto para a venda.', selo: 'Empreendedor de IA' },
      { v: 'conteudo', t: 'Criar vídeo e conteúdo com IA', fb: 'Quem posta todo dia ganha. <b>A IA tira de você a parte chata</b>: cortar, legendar e editar.', selo: 'Criador com IA' }] },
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
    var c = R.perfil === 'B' ? ['perfil', 'objetivo', 'sonho'] : ['perfil', 'sonho'].concat(R.sonho === 'recomeco' ? [] : ['hoje'])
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
  function contagem() { 
    var s = seq(), n = 0; s.forEach(function (id) { if (respondida(id)) n++ })
    // enquanto o caminho não está definido, conta o mais longo
    var aberto = !R.perfil || (R.perfil === 'B' && (!R.objetivo || (R.objetivo !== 'fora' && (!R.area || (R.area === 'ti' && !R.dev)))))
    var tot = aberto ? 7 : s.length
    return { feitas: n, total: tot, resta: tot - n }
  }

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
      try { var d = JSON.parse(localStorage.getItem(this.K) || 'null'); if (d && d.R && d.R.investe && Date.now() - d.t < 8 * 864e5) { d.k = RX.principal(d.R); if (RX.CALL[d.k]) return d } } catch (e) {}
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
      oferta = montaOferta(d.k); passosIA = d.passos || passosPadrao(d.k)
      rt('RaioXVoltou', { oferta: d.k, dias: Math.round((Date.now() - d.t) / 864e5) }, { servidor: true })
      resultado()
    }
  }
  function abertura() {
    var LG = ['bradesco.png', 'cielo.png', 'drogasil.svg', 'totvs.svg', 'sem-parar.svg']
    var T = LIB ? { at: 'Enquanto você lê isso, gente como você já ganha com IA', h: 'Descubra o seu caminho para ganhar dinheiro com IA e ter <em>tempo</em> para quem você ama.',
      sub: 'Sem largar o emprego agora. Sem saber programar. <b>Em 2 minutos eu te mostro por onde começar e quantos clientes faltam para o seu objetivo.</b>', cta: 'Quero descobrir o meu caminho',
      fala: '<b>Essa conversa é com a minha IA.</b> Eu coloquei a IA para trabalhar por mim e ganhei tempo com a minha família. Ela vai te mostrar como.' }
      : { at: 'Enquanto você lê isso, seu concorrente já usa IA', h: 'Descubra quanto dinheiro você está <em>perdendo</em>.',
        sub: 'Cliente indo pro concorrente. Hora jogada no lixo. Salário parado. <b>Em 2 minutos eu te mostro, em reais, quanto isso já te custou.</b>', cta: 'Quero saber quanto eu perco',
        fala: '<b>Essa conversa é com a minha IA.</b> Treinei ela pra falar igual eu. Se ela te convence em 2 minutos, imagina o que faz na sua empresa.' }
    var CN = CONHECIDO && CONHECIDO.primeiro_nome ? esc(CONHECIDO.primeiro_nome) : '', CU = CONHECIDO && CONHECIDO.usuario ? esc(CONHECIDO.usuario) : ''
    if (CONHECIDO) {
      if (CU) T.at = 'Feito pra você, @' + CU
      if (CN) T.h = CN + ', ' + T.h.charAt(0).toLowerCase() + T.h.slice(1)
      T.fala = '<b>Que bom que você veio' + (CN ? ', ' + CN : '') + '!</b> Continuando o nosso papo do Instagram: essa conversa é com a minha IA, e ela já sabe o que a gente falou por lá.'
    }
    mostra(volta.faixa() + '<div class="ab-hero" role="img" aria-label="Lucas Rangel"><span class="ab-ataque"><i></i>' + T.at + '</span></div>' +
      '<div class="ab-tx"><h1>' + T.h + '</h1>' +
      '<p class="ab-sub">' + T.sub + '</p></div>' +
      '<div class="oferta"><span class="of-k">Raio-X + call de diagnóstico comigo</span>' +
      '<div class="of-preco"><s>R$ 997</s><b>R$ 0</b></div>' +
      '<div class="of-fim">Só até ' + dataFim() + '. Depois volta pra R$ 997. <span>Acaba em <b class="cont">--</b></span></div></div>' +
      '<div class="ab-acao"><button class="btn ouro grande" id="comecar" type="button">' + T.cta + ' &#8594;</button><p class="mini">7 perguntas · sem cadastro · resultado na hora</p></div>' +
      '<div class="ab-aut"><p>12 anos com dados e IA. Já passou por:</p><div class="ab-lg">' + LG.map(function (f) { return '<span><img src="/lucas/logos/' + f + '" alt=""></span>' }).join('') + '</div>' +
      '<p><b>61 mentorados</b> em 25 estados.</p></div>' +
      '<div class="fala"><button class="av p" type="button" data-gaveta aria-label="Quem é o Lucas"></button><p>' + T.fala + '</p></div>')
    tic()
    var vb = $('#rx-volta-b'); if (vb) vb.onclick = function () { volta.restaura() }
    $('#comecar').onclick = function () { rt('StartQuiz', { origem: origem.utm_source || origem.ref || 'direto' }, { servidor: true }); pergunta('perfil') }
  }

  var atual = null
  function pergunta(id, pre) {
    atual = P[id]
    var marcado = pre !== undefined ? pre : R[atual.chave]
    var c = contagem(), pct = Math.round(c.feitas / c.total * 100)
    var fraseTopo = c.feitas === 0 ? 'Bora lá. Primeiro, me conta:' : (R.perfil && c.resta === 1 ? 'Última antes do resultado:' : ['Agora me fala uma coisa:', 'Boa. Próxima:', 'Continua comigo:', 'Isso me ajuda muito. Agora:'][c.feitas % 4])
    var lista = LIB && atual.id === 'perfil' ? atual.ops.slice(3).concat(atual.ops.slice(0, 3)) : atual.ops
    var opsHtml = lista.map(function (o) {
      var sel = atual.multi ? (marcado || []).indexOf(o.v) >= 0 : marcado === o.v
      var tx = LIB && o.v === 'ganhar' ? 'Quero ganhar dinheiro com IA e ter mais liberdade' : o.t
      return '<button type="button" class="op' + (sel ? ' sel' : '') + '" data-v="' + o.v + '">' + esc(tx) + '</button>'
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
    if (ultPv) { delete pvVistas[ultPv]; ultPv = '' }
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
    feedback(textoIA || f.fb, f, !!textoIA, vals)
  }

  // ------------------------------------------------------------------ tela de resposta (spec 111 §23.2): UMA tela de celular.
  // número/título da pessoa → uma linha do porquê → como eu resolvo → prova grande do que já existe → guia em PDF (o conteúdo longo) → botão
  var FONTES = {
    sebrae: { n: 'Sebrae, Transformação Digital nos Pequenos Negócios', d: '17/08/2026', u: 'https://agenciasebrae.com.br/dados/pequenos-negocios-do-brasil-usam-mais-ia-que-os-norte-americanos-aponta-sebrae/' },
    fgv: { n: 'Sebrae e FGV IBRE, Uso de IA nos negócios', d: '27/11/2025', u: 'https://blogdoibre.fgv.br/posts/uso-de-ia-nos-negocios-no-brasil-0' },
    ibge: { n: 'IBGE, PINTEC Semestral', d: '24/09/2025', u: 'https://agenciadenoticias.ibge.gov.br/agencia-noticias/2012-agencia-noticias/noticias/44551-de-2022-a-2024-percentual-de-empresas-industriais-utilizando-inteligencia-artificial-subiu-de-16-9-para-41-9' },
    ibgeDemo: { n: 'IBGE, Demografia das Empresas', d: '17/10/2019', u: 'https://agenciadenoticias.ibge.gov.br/agencia-noticias/2012-agencia-de-noticias/noticias/25739-seis-em-cada-dez-empresas-abertas-em-2012-encerraram-atividades-em-cinco-anos' },
    hbr: { n: 'Harvard Business Review, The Short Life of Online Sales Leads', d: 'março de 2011', u: 'https://hbr.org/2011/03/the-short-life-of-online-sales-leads' },
    mck: { n: 'McKinsey, The State of AI in 2026', d: 'agosto de 2026', u: 'https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-state-of-ai' },
    pwc: { n: 'PwC, Global AI Jobs Barometer', d: 'junho de 2025', u: 'https://www.pwc.com/gx/en/news-room/press-releases/2025/ai-linked-to-a-fourfold-increase-in-productivity-growth.html' },
    abrappe: { n: 'KPMG e Abrappe, Pesquisa de Perdas no Varejo Brasileiro', d: 'janeiro de 2026', u: 'https://kpmg.com/br/pt/insights/2026/01/pesquisa-abrappe.html' },
    smart: { n: 'Smartsheet, Automation in the Workplace', d: '2017', u: 'https://www.smartsheet.com/content-center/product-news/automation/workers-waste-quarter-work-week-manual-repetitive-tasks' },
    gs: { n: 'Goldman Sachs Research, The creator economy', d: 'abril de 2023', u: 'https://www.goldmansachs.com/insights/articles/the-creator-economy-could-approach-half-a-trillion-dollars-by-2027' },
    ms: { n: 'Microsoft e LinkedIn, Work Trend Index', d: '08/05/2024', u: 'https://blogs.microsoft.com/blog/2024/05/08/microsoft-and-linkedin-release-the-2024-work-trend-index-on-the-state-of-ai-at-work/' }
  }
  // o que os dados mostram (mesmo peso de tela que o "como eu resolvo"): gráfico, explicação e fonte clara
  var DADO = {
    br_eua: { k: 'O QUE OS DADOS MOSTRAM', h: 'Pequeno negócio brasileiro usa mais IA que o americano.', f: 'sebrae',
      vis: { t: 'barras', tit: 'Pequenos negócios que usaram IA nas últimas 2 semanas', itens: [['Brasil', 52, 1], ['Estados Unidos', 21]] },
      p: 'O Sebrae ouviu milhares de donos: <b>52% usaram IA</b> nas duas semanas antes da pesquisa. Nos Estados Unidos, só <b>21%</b>. Quem organiza isso primeiro fica com o cliente de quem demorar.' },
    demanda: { k: 'O MERCADO ESTÁ COMPRANDO', h: '6 em cada 10 donos de pequeno negócio vão investir em IA nos próximos meses.', f: 'sebrae',
      vis: { t: 'medidor', v: 60, rot: 'pretendem adotar ou ampliar IA no próximo semestre' },
      p: 'Padaria, clínica, oficina, loja, escritório: <b>todo mundo quer</b>, e quase ninguém sabe fazer funcionar. Quem entrega IA que resolve <b>não precisa caçar cliente</b>.' },
    hbr: { k: 'NOTÍCIA', h: 'Responder em até 1 hora dá quase 7 vezes mais chance de fechar.', f: 'hbr',
      vis: { t: 'manchete', veic: 'Harvard Business Review', tit: 'The Short Life of Online Sales Leads', res: 'Estudo com 1,25 milhão de contatos de clientes em 42 empresas.', barras: [['Em até 1 hora', 7, 1], ['Depois de 1 hora', 1]], x: 1 },
      p: 'Comparado com quem responde uma hora depois. Contra quem demora um dia, a diferença passa de <b>60 vezes</b>. No WhatsApp é igual: cliente que espera <b>vai no concorrente</b>.' },
    hbr60: { k: 'O QUE OS DADOS MOSTRAM', h: 'Responder no mesmo dia vale 60 vezes mais do que responder amanhã.', f: 'hbr',
      vis: { t: 'contador', v: '60×', rot: 'mais chance de fechar respondendo em até 1 hora do que depois de 24 horas' },
      p: 'A Harvard Business Review analisou <b>1,25 milhão de contatos</b> de clientes. Orçamento mandado na sexta e cobrado na terça já é <b>cliente perdido</b>.' },
    ind: { k: 'NOTÍCIA', h: 'O uso de IA mais que dobrou na indústria em dois anos.', f: 'ibge',
      vis: { t: 'manchete', veic: 'Agência IBGE Notícias', tit: 'De 2022 a 2024, percentual de empresas industriais utilizando inteligência artificial subiu de 16,9% para 41,9%', barras: [['2022', 16.9], ['2024', 41.9, 1]] },
      p: 'Foi a tecnologia que mais cresceu na pesquisa do IBGE. E onde ela mais entra é na <b>administração, compras e venda</b>, não só na fábrica.' },
    mck: { k: 'O QUE OS DADOS MOSTRAM', h: 'Quase toda empresa usa IA. Menos da metade fez ela render na empresa inteira.', f: 'mck',
      vis: { t: 'medidor', v: 44, rot: 'das empresas levaram a IA para a operação inteira' },
      p: 'A McKinsey ouviu empresas do mundo todo: quase <b>9 em cada 10</b> já usam IA em alguma área. A maioria ainda está no teste. O que falta é <b>alguém que leve a IA para a operação</b>.' },
    ms: { k: 'O QUE OS DADOS MOSTRAM', h: '3 em cada 4 profissionais usam IA no trabalho. Só 39% aprenderam com a empresa.', f: 'ms',
      vis: { t: 'barras', tit: 'Profissionais em 31 países', itens: [['Usam IA no trabalho', 75], ['Levam a própria ferramenta', 78], ['Foram treinados pela empresa', 39, 1]] },
      p: '<b>Quase todo mundo está improvisando</b>, do jeito que dá. Quem aprende do jeito certo e mostra resultado <b>vira a referência do time</b>.' },
    pwc: { k: 'O QUE OS DADOS MOSTRAM', h: 'Quem sabe usar IA ganha 56% a mais no mesmo cargo.', f: 'pwc',
      vis: { t: 'barras', tit: 'Diferença de salário para quem tem habilidade com IA', itens: [['Um ano antes', 25], ['Agora', 56, 1]], pct: '+' },
      p: 'A PwC analisou quase <b>1 bilhão de vagas</b> em seis continentes. Em todos os setores a empresa paga mais para quem sabe usar IA, e <b>a diferença está subindo rápido</b>.' },
    perdas: { k: 'O QUE OS DADOS MOSTRAM', h: 'O varejo brasileiro perdeu R$ 36,5 bilhões em um ano em mercadoria.', f: 'abrappe',
      vis: { t: 'contador', v: 'R$ 36,5 bi', rot: 'em quebra, furto e erro de estoque' },
      p: 'São <b>1,51% do faturamento</b>, e 95% das empresas ouvidas já têm gente cuidando disso. Loja que compra no chute <b>não tem quem veja o furo</b>.' },
    horas: { k: 'O QUE OS DADOS MOSTRAM', h: '4 em cada 10 pessoas gastam um quarto da semana em tarefa repetida.', f: 'smart',
      vis: { t: 'medidor', v: 40, rot: 'perdem pelo menos 1/4 da semana com e-mail, coleta de dado e digitação' },
      p: 'É <b>mais de um dia por semana</b> para copiar e colar. A pesquisa ouviu cerca de mil profissionais nos Estados Unidos.' },
    criador: { k: 'O MERCADO ESTÁ CRESCENDO', h: 'O mercado de quem cria conteúdo pode quase dobrar até 2027.', f: 'gs',
      vis: { t: 'barras', un: ' bi', tit: 'Mercado mundial de criadores, em bilhões de dólares', itens: [['2023', 250], ['2027 (previsão)', 480, 1]] },
      p: 'O Goldman Sachs prevê que publicidade em <b>vídeo curto</b> puxe esse crescimento. Quem consegue publicar toda semana <b>entra nessa conta</b>.' },
    fecha: { k: 'NOTÍCIA', h: '6 em cada 10 empresas fecham antes de completar 5 anos.', f: 'ibgeDemo',
      vis: { t: 'manchete', veic: 'Agência IBGE Notícias', tit: 'Seis em cada dez empresas abertas em 2012 encerraram atividades em cinco anos', barras: [['Fecharam', 60, 1], ['Continuaram', 40]] },
      p: 'A empresa que fica é a que <b>enxerga o próprio dinheiro</b>: sabe o que vende, o que sobra e onde vaza. A IA mostra o vazamento <b>antes de virar prejuízo</b>.' }
  }
  function dadoPorte(fx) {
    var i = { ate20k: 2, ate50k: 1, ate200k: 1, ate1m: 0, '1mmais': 0 }[fx]
    if (i == null) return null
    var itens = [['Médias e grandes', 63], ['Micro e pequenas', 46], ['MEI', 42]]
    itens[i] = itens[i].concat([1])
    return { k: 'O QUE OS DADOS MOSTRAM', h: itens[i][1] + '% das empresas do seu porte já usam IA generativa.', f: 'fgv', id: 'porte',
      vis: { t: 'barras', tit: 'Empresas que usam IA generativa, por porte', itens: itens },
      p: 'Pesquisa do Sebrae com a FGV: <b>quanto maior a empresa, mais ela usa</b>. Mas usar não é ganhar dinheiro: a diferença está em usar <b>onde o dinheiro escapa hoje</b>.' }
  }
  var dadoVistos = {}
  function escolheDado(x) {
    // o que serve para quem está do outro lado: dono não vê salário de empregado, empregado não vê conta de dono
    var p = RX.perfil(R)
    var l = (x.d || []).concat(p === 'A' ? ['mck', 'horas', 'hbr', 'fecha', 'br_eua', 'hbr60'] : p === 'B' ? ['pwc', 'ms', 'mck', 'horas', 'br_eua', 'fecha', 'hbr'] : ['demanda', 'pwc', 'br_eua', 'ms', 'horas', 'mck'])
    for (var i = 0; i < l.length; i++) {
      var d = typeof l[i] === 'string' ? DADO[l[i]] : l[i], id = typeof l[i] === 'string' ? l[i] : l[i].id
      if (d && !dadoVistos[id]) { dadoVistos[id] = 1; return d }
    }
    return DADO[l[0]] || DADO.mck
  }
  function visHtml(v) {
    if (!v) return ''
    if (v.t === 'barras') {
      return '<div class="vis barras"><p class="vis-t">' + esc(v.tit) + '</p>' + v.itens.map(function (it, i) {
        return '<div class="bar' + (it[2] ? ' eu' : '') + '"><span>' + esc(it[0]) + '</span><div class="trilho"><i style="width:' + Math.min(100, v.un ? it[1] / 5 : it[1]) + '%;animation-delay:' + (150 + i * 180) + 'ms"></i></div><b>' + (v.pct || '') + String(it[1]).replace('.', ',') + (v.un || '%') + '</b></div>' }).join('') + '</div>' }
    if (v.t === 'medidor') { var c = 2 * Math.PI * 52, off = c * (1 - v.v / 100)
      return '<div class="vis medidor"><svg viewBox="0 0 120 120" aria-hidden="true"><circle cx="60" cy="60" r="52" class="m-fundo"/><circle cx="60" cy="60" r="52" class="m-arco" style="stroke-dasharray:' + c.toFixed(1) + ';--c:' + c.toFixed(1) + ';stroke-dashoffset:' + off.toFixed(1) + '"/></svg><div class="m-num"><b>' + v.v + '%</b></div><p>' + esc(v.rot) + '</p></div>' }
    if (v.t === 'contador') return '<div class="vis contador"><b>' + esc(v.v) + '</b><p>' + esc(v.rot) + '</p></div>'
    if (v.t === 'manchete') { var bm = v.barras ? Math.max.apply(null, v.barras.map(function (b) { return b[1] })) : 1
      return '<div class="vis manchete"><div class="mc-topo"><span>' + esc(v.veic) + '</span></div><h3>' + esc(v.tit) + '</h3>' + (v.res ? '<p>' + esc(v.res) + '</p>' : '') +
        (v.barras ? '<div class="mc-barras">' + v.barras.map(function (b) { return '<div class="' + (b[2] ? 'eu' : '') + '"><i style="height:' + Math.max(6, Math.round(b[1] / bm * 70)) + '%"></i><b>' + (v.x ? String(b[1]) + '×' : String(b[1]).replace('.', ',') + '%') + '</b><span>' + b[0] + '</span></div>' }).join('') + '</div>' : '') + '</div>' }
    return ''
  }
  function dadoHtml(d) {
    var f = FONTES[d.f]
    return '<section class="imp-dado"><span>' + esc(d.k) + '</span><h3>' + esc(d.h) + '</h3>' + visHtml(d.vis) + '<p>' + d.p + '</p>' +
      (f ? '<p class="imp-f">Fonte: ' + esc(f.n) + ', ' + esc(f.d) + '. <a href="' + f.u + '" target="_blank" rel="noopener">Ver a fonte</a></p>' : '') + '</section>'
  }
  // guia de cada tela: é nele que fica o conteúdo longo
  var EST = '/lucas/estudos/', MAT = '/lucas/materiais/'
  var GUIAS = {
    sebrae: ['Guia da IA no pequeno negócio', EST + 'estudo-sebrae-ia-pequenos-negocios.pdf'],
    hbr: ['Guia do atendimento que vende mais', EST + 'estudo-harvard-tempo-de-resposta.pdf'],
    ibge: ['Guia da IA na indústria', EST + 'estudo-ibge-ia-na-industria.pdf'],
    ibgeDemo: ['Guia para a sua empresa não fechar', EST + 'estudo-ibge-empresas-que-fecham.pdf'],
    mck: ['Guia para fazer a IA render na empresa', EST + 'estudo-mckinsey-ia-que-trava.pdf'],
    ms: ['Guia para virar referência em IA', EST + 'estudo-microsoft-linkedin-ia-no-trabalho.pdf'],
    pwc: ['Guia para ganhar mais sabendo IA', EST + 'estudo-pwc-salario-de-quem-sabe-ia.pdf'],
    processos: ['Os 7 processos que a IA já assume', '/7-processos/7-processos-ia-lucas-rangel.pdf'],
    ramo: ['Guia da IA no seu ramo', MAT + 'ia-no-seu-ramo.pdf'],
    cargos: ['Guia dos 7 cargos que a IA está criando', MAT + '7-cargos-da-ia.pdf'],
    jeitos: ['Guia dos 5 jeitos de ganhar com IA', MAT + '5-jeitos-de-ganhar-com-ia.pdf']
  }
  // provas: só o que existe. Números e logos vêm da API da área do aluno no build (#st-dados); depoimentos são os da API.
  var PROVA = (function () {
    try { var d = JSON.parse(document.getElementById('st-dados').textContent).prova; if (d && d.num) return d } catch (e) {}
    return { num: { mentorados: 61, estados: 25, empresas: 21 }, logos: [] }
  })()
  var PV = '/diagnostico/provas/'
  var PROVAS = {
    pdv: { img: PV + 'pdv2.webp', t: 'Gesthor: o caixa que eu criei', s: 'Vende até sem internet e emite nota nos 27 estados' },
    estoque: { img: PV + 'estoque.webp', t: 'Estoque que avisa antes de faltar', s: 'Tela do Gesthor, o meu sistema para loja' },
    cozinha: { img: PV + 'cozinha.webp', t: 'O pedido cai na cozinha na hora', s: 'Gesthor em loja de demonstração: chapa, bar e fritadeira' },
    relatorio: { img: PV + 'relatorio.webp', t: 'O mês numa tela: quanto entrou e de onde', s: 'Relatório do Gesthor em loja de demonstração' },
    receber: { img: PV + 'receber.webp', t: 'Lembra o cliente de pagar, sozinho', s: '3 dias antes, no dia e depois, por WhatsApp e e-mail' },
    socio: { img: PV + 'socio.webp', t: 'Você escreve, a IA lança', s: 'O Sócio: a IA que eu coloquei dentro do Gesthor' },
    oficina: { img: PV + 'socio.webp', t: 'Já emite nota num auto center de Goiânia', s: 'Gesthor com o Sócio, a IA que lança por você' },
    conversa: { img: PV + 'conversa2.webp', nat: 1, t: 'A minha IA atendendo às 23h54', s: 'Não inventa o que não sabe e chama o dono' },
    previsao: { img: PV + 'previsao.webp', t: 'Erro da previsão: de 64% para 28%', s: 'Projeto meu, contra repetir a venda do ano passado' },
    bi: { img: PV + 'bi.webp', t: '189 mil estabelecimentos num painel só', s: 'Projeto meu com dados públicos do agro de São Paulo' },
    risco: { img: PV + 'risco.webp', t: 'Motor que diz até onde dá para aprovar crédito', s: 'Projeto meu de risco, medido em lucro' },
    cameras: { img: '/loja/img/evid-cam-poster.webp', video: '/loja/img/evid-cam.mp4', t: 'As câmeras contando gente sozinhas', s: 'Meu sistema rodando em vídeo público de teste' },
    prospeccao: { img: '/loja/img/evid-prospeccao-cel.webp', t: '2.121 empresas ativas achadas em 2 minutos', s: 'Busca real minha em Goiânia. Contatos cobertos aqui' },
    videos: { img: PV + 'videos.webp', t: 'Cortaí: cortes de vídeo prontos para postar', s: 'Outro sistema que eu criei e está no ar' },
    treino: { img: PV + 'treino.webp', t: 'Shape: treino e dieta com IA', s: 'Outro sistema que eu criei e está no ar' },
    carla: { cit: 'Montamos o atendimento automático da clínica. Hoje ele responde e agenda sozinho.', t: 'Carla M.', s: 'clínica · Goiânia, GO' },
    rafael: { cit: 'O Lucas abriu o mapa inteiro. Saí sabendo exatamente onde investir e onde não gastar um real.', t: 'Rafael T.', s: 'Curitiba, PR' },
    juliana: { cit: 'Cada vez que travava eu mandava o print e o Lucas me destravava no mesmo dia. Foi a primeira vez que eu terminei uma automação.', t: 'Juliana P.', s: 'Recife, PE' },
    numeros: { nums: 1 },
    z_carla: { zap: '01_clinica_carla', t: 'Carla · clínica', s: 'Cliente meu, no WhatsApp' },
    z_marcelo: { zap: '02_distribuidora_marcelo', t: 'Marcelo · distribuidora', s: 'Cliente meu, no WhatsApp' },
    z_patricia: { zap: '03_contabilidade_patricia', t: 'Patrícia · contabilidade', s: 'Cliente minha, no WhatsApp' },
    z_rogerio: { zap: '04_mercadinho_rogerio', t: 'Rogério · mercadinho', s: 'Cliente do Gesthor, no WhatsApp' },
    z_aline: { zap: '05_lanchonete_aline', t: 'Aline · lanchonete', s: 'Cliente do Gesthor, no WhatsApp' },
    z_sergio: { zap: '06_autocenter_sergio', t: 'Sérgio · auto center', s: 'Cliente do Gesthor, no WhatsApp' },
    z_daniela: { zap: '07_prompts_daniela', t: 'Daniela', s: 'Aluna, no WhatsApp' },
    z_fabio: { zap: '08_agentes_fabio', t: 'Fábio', s: 'Aluno, no WhatsApp' },
    z_renata: { zap: '09_claude_code_renata', t: 'Renata', s: 'Aluna, no WhatsApp' }
  }
  function provaHtml(id) {
    var x = PROVAS[id], n = PROVA.num
    if (x.nums) return '<div class="pv pv-n"><div class="pv-nums"><div><b>' + n.empresas + '</b><span>empresas</span></div><div><b>' + n.mentorados + '</b><span>mentorados</span></div><div><b>' + n.estados + '</b><span>estados</span></div></div>' +
      (PROVA.logos && PROVA.logos.length ? '<div class="pv-logos">' + PROVA.logos.slice(0, 6).map(function (l) { return '<span' + (l.esc ? ' class="esc"' : '') + '><img src="' + l.src + '" alt="' + esc(l.n) + '"></span>' }).join('') + '</div>' : '') +
      '<p class="pv-cap"><b>Quem já fez comigo e por onde eu passei</b></p></div>'
    if (x.zap) return '<figure class="pv pv-z"><div class="pv-f"><img src="/funil/provas/' + x.zap + '.webp" alt="Conversa no WhatsApp com ' + esc(x.t) + '">' +
      '<span class="pv-k">CASE REAL</span></div><figcaption class="pv-cap"><b>' + esc(x.t) + '</b><small>' + esc(x.s) + '</small></figcaption></figure>'
    if (x.cit) return '<figure class="pv pv-c"><blockquote>“' + esc(x.cit) + '”</blockquote><figcaption class="pv-cap"><b>' + esc(x.t) + '</b><small>' + esc(x.s) + '</small></figcaption></figure>'
    return '<figure class="pv"><div class="pv-f' + (x.nat ? ' nat' : '') + '">' + (x.video ? '<video src="' + x.video + '" poster="' + x.img + '" muted loop autoplay playsinline></video>' : '<img src="' + x.img + '" alt="' + esc(x.t) + '">') +
      '<span class="pv-k">JÁ FIZ ISSO</span></div><figcaption class="pv-cap"><b>' + esc(x.t) + '</b><small>' + esc(x.s) + '</small></figcaption></figure>'
  }

  // como chamar a empresa da pessoa: "na sua loja", "do seu restaurante"...
  function emp(prep) {
    var f = { comercio: 'a sua loja', food: 'o seu restaurante', oficina: 'a sua oficina', industria: 'a sua empresa', servico: 'a sua empresa', outro: 'a sua empresa' }[R.ramo] || 'a sua empresa'
    if (R.perfil === 'B') f = 'a empresa onde você trabalha'
    return prep === 'n' ? 'n' + f : prep === 'd' ? 'd' + f : f
  }
  function fatMes() { return MEIO_FAT[R.perfil === 'A' ? R.fatura : R.fatura_empresa] || MEIO_FAT.naosei }
  // como eu fecho cada vazamento, em poucas palavras, e a prova dele
  var FECHO = {
    prospeccao: ['Agente acha empresas na região e traz o contato', 'prospeccao'],
    atendimento: ['IA responde em segundos, até de madrugada', 'conversa'],
    vendas: ['Agente cobra cada orçamento no mesmo dia', 'receber'],
    compras: ['O sistema avisa o que falta e o que está parado', 'estoque'],
    caixa: ['Você vê o mês antes de ele acabar', 'relatorio'],
    manual: ['Agente digita, confere e lança sozinho', 'socio'],
    dados: ['Você pergunta em português e a IA responde', 'bi']
  }
  var CURTO = { prospeccao: 'Cliente novo que não chega', atendimento: 'WhatsApp sem resposta', vendas: 'Venda sem retorno', compras: 'Compra no chute', caixa: 'Mês sem previsão', manual: 'Digitação e retrabalho', dados: 'Informação espalhada' }

  // {n: número em reais ou texto, h: título, p: porquê, f: fonte, eu: como resolvo, pv: provas na ordem de preferência, g: guia, l: linhas}
  function resposta(p, vals) {
    var v = vals[0], k = p.chave, dono = R.perfil === 'A', B = R.perfil === 'B'
    if (k === 'perfil') return {
      dono: { h: 'Quem põe IA antes do concorrente fica com o cliente dele.', p: '52% dos pequenos negócios do Brasil já usam. Nos Estados Unidos, 21%.', f: 'sebrae', eu: 'Eu coloco a IA para atender, cobrar e vender dentro da sua empresa. Você só aprova.', pv: ['numeros'], g: 'sebrae' },
      gestor: { h: 'Quem leva a IA para dentro vira a peça que a empresa não larga.', p: 'Só 44% das empresas conseguiram levar a IA para a operação inteira.', f: 'mck', eu: 'Eu monto com você e te deixo com o resultado na mão para mostrar à diretoria.', pv: ['numeros'], g: 'mck' },
      func: { h: 'Quase todo mundo no seu trabalho está improvisando com IA.', p: '3 em cada 4 já usam. Só 39% aprenderam com a empresa.', f: 'ms', eu: 'Eu te ensino com o seu trabalho de verdade, até ter algo rodando que o seu chefe vê.', pv: ['juliana'], g: 'ms' },
      ganhar: { h: 'O cliente já está procurando. Falta quem entregue.', p: '6 em cada 10 donos de pequeno negócio vão investir em IA nos próximos meses.', f: 'sebrae', eu: 'Eu te entrego o sistema pronto com a sua marca ou te ensino a montar. Você escolhe.', pv: ['pdv'], g: 'jeitos' } }[v]
    if (k === 'ramo') return {
      comercio: { h: 'Loja perde dinheiro em três lugares: estoque, caixa e WhatsApp.', eu: 'Um sistema só para os três, com uma IA que avisa o que está acabando e o que está parado.', pv: ['z_rogerio', 'pdv'], g: 'ramo' },
      food: { h: 'No sábado lotado, pedido perdido é margem que não volta.', eu: 'WhatsApp, mesa e delivery caem na mesma tela. E o caixa vende até sem internet.', pv: ['z_aline', 'cozinha'], g: 'ramo' },
      servico: { h: 'Em serviço, quem responde primeiro leva o contrato.', p: 'Responder em até 1 hora dá quase 7 vezes mais chance de fechar.', f: 'hbr', eu: 'A IA tira dúvida de preço e agenda no WhatsApp em segundos, até de madrugada.', pv: ['z_carla', 'conversa'], g: 'hbr' },
      oficina: { h: 'Orçamento que ninguém cobra vira serviço no concorrente.', eu: 'A IA cobra cada orçamento, lança a nota do fornecedor no estoque e te avisa quem respondeu.', pv: ['z_sergio', 'oficina'], g: 'ramo' },
      industria: { h: 'Comprar no chute custa duas vezes: sobra o que não vende e falta o que vende.', p: 'O uso de IA na indústria foi de 16,9% para 41,9% em dois anos.', f: 'ibge', eu: 'Eu uso os dados que você já tem para dizer quanto comprar, de quê e quando.', pv: ['z_marcelo', 'previsao'], g: 'ibge' },
      outro: { h: 'Onde tem gente copiando e colando, tem dinheiro indo embora.', eu: 'Eu acho a tarefa que mais repete e ponho um agente para fazer. A equipe volta a produzir.', pv: ['z_patricia', 'socio'], g: 'processos' } }[v]
    if (k === 'fatura' || k === 'fatura_empresa') {
      var pt = { ate20k: 42, ate50k: 46, ate200k: 46, ate1m: 63, '1mmais': 63 }[v]
      var porR = { comercio: 'pdv', food: 'relatorio', servico: 'conversa', oficina: 'receber', industria: 'relatorio', outro: 'numeros' }[R.ramo] || 'numeros'
      return { n: fatMes() * 0.05, h: 'por mês: é o que 5% de venda perdida tira ' + emp('d') + '.', p: pt ? pt + '% das empresas desse porte já usam IA.' : 'Usei um porte médio, porque você não sabe o número.', f: pt ? 'fgv' : '',
        eu: B ? 'Eu te ajudo a achar esse dinheiro e a levar a conta pronta para quem decide.' : 'Eu ataco primeiro o ponto que devolve mais rápido e meço em reais toda semana.', pv: [porR, 'numeros', 'rafael'], g: v === 'ate20k' || v === 'ate50k' ? 'sebrae' : 'mck' }
    }
    if (k === 'folha') {
      var c = contaPerda(), so = v === 'so'
      return { n: c.folha * 0.25, h: so ? 'por mês do seu tempo indo em tarefa que a IA já faz.' : 'por mês pagos para gente digitar, copiar e conferir.',
        p: 'Estimativa: 1 de cada 4 horas ' + (so ? 'suas' : 'da equipe') + ' em tarefa repetida.' + (v === 'naosei' ? ' Folha média do seu porte.' : ''),
        eu: so ? 'O agente digita, responde e lança. Você fica com o que só você faz.' : 'O agente digita, confere e lança. A sua equipe só aprova e volta a produzir.', pv: ['socio', 'z_patricia', 'receber'], g: 'processos' }
    }
    if (k === 'investe' && dono) return {
      ate1k: { h: 'Até R$ 1.000 já fecha um vazamento ainda este mês.', p: 'Só 5% de venda perdida somam ' + brl(fatMes() * 0.05) + ' por mês ' + emp('n') + '.', eu: 'A gente começa pelo que paga o resto. O primeiro ponto banca o segundo.', pv: ['rafael', 'numeros'], g: 'sebrae' },
      ate6k: { h: 'Até R$ 6.000 resolve uma dor inteira, do começo ao fim.', p: 'Só 5% de venda perdida somam ' + brl(fatMes() * 0.05) + ' por mês ' + emp('n') + '.', eu: 'Um agente sob medida na dor que devolve primeiro. Eu instalo, ligo no seu WhatsApp e deixo rodando.', pv: ['rafael', 'numeros'], g: 'mck' },
      ate15k: { h: 'Com até R$ 15 mil, a IA é feita do jeito ' + emp('d') + '.', p: 'Só 5% de venda perdida somam ' + brl(fatMes() * 0.6) + ' por ano.', eu: 'Em 90 dias eu coloco a IA para rodar na sua operação, ligada ao seu WhatsApp e ao sistema que você já usa. A conta vem antes.', pv: ['rafael', 'numeros'], g: 'mck' },
      '15kmais': { h: 'Você trata IA como investimento. É assim que ela rende.', p: 'Só 5% de venda perdida somam ' + brl(fatMes() * 0.6) + ' por ano.', eu: 'Seis meses comigo e com a minha equipe dentro da operação, uma frente de cada vez. A conta vem antes.', pv: ['numeros', 'rafael'], g: 'mck' } }[v]
    if (k === 'investe') {
      var vende = R.quer === 'softwarehouse' || R.quer === 'produto', C = R.quer === 'conteudo', alvo = RX.principal(Object.assign({}, R, { investe: v }))
      return {
        ate100: C ? { h: 'Menos de R$ 100 já tira a edição das suas costas.', eu: 'Eu te dou o passo a passo que eu uso para fazer vídeo e imagem com IA.', pv: ['videos', 'juliana'], g: 'jeitos' }
          : RX.perfil(R) === 'B' && R.area !== 'ti' ? { h: 'Menos de R$ 100 já tira a tarefa mais chata da sua semana.', eu: 'Eu te dou o robô e o passo a passo. Ele faz, e o tempo volta para você.', pv: R.area === 'vendas' || R.area === 'atendimento' ? ['z_fabio', 'juliana'] : ['z_daniela', 'juliana'], g: 'cargos' }
          : { h: 'Menos de R$ 100 já coloca o seu primeiro sistema no ar.', eu: 'Eu te dou o passo a passo que eu uso, do primeiro comando ao sistema funcionando.', pv: ['z_renata', 'juliana', 'videos', 'numeros'], g: 'jeitos' },
        ate400: C ? { h: 'Até R$ 400 já te coloca para produzir conteúdo com IA.', eu: 'Vídeo, imagem e voz com IA, do jeito que eu faço. Você publica todo dia sem passar a noite editando.', pv: ['videos', 'juliana'], g: 'jeitos' }
          : RX.perfil(R) === 'B' ? { h: 'Até R$ 400 resolve a tarefa que mais te prende no trabalho.', eu: 'Material pronto da sua área para usar já na semana que vem e mostrar resultado.', pv: R.area === 'vendas' || R.area === 'atendimento' ? ['conversa', 'z_fabio'] : ['z_daniela', 'juliana'], g: 'cargos' }
            : { h: 'Até R$ 400 já te ensina a montar o serviço que você vai cobrar todo mês.', eu: 'Uma IA atendendo o WhatsApp de um negócio do seu bairro. Eu te mostro como montar, e o primeiro cliente paga o que você investiu.', pv: ['conversa', 'z_fabio'], g: 'jeitos' },
        ate1k: { h: vende ? 'Um cliente só já pode pagar o que você investir agora.' : 'É o preço de parar de tentar sozinho.', eu: 'Você monta com o seu caso real, comigo no WhatsApp. Travou, manda o print, eu destravo.', pv: ['juliana', 'numeros'], g: B ? 'cargos' : 'jeitos' },
        ate6k: { h: vende ? 'Com até R$ 6.000 você já vende um sistema com a sua marca.' : 'Com até R$ 6.000 você sai com algo grande rodando.', eu: vende ? 'Código do sistema, instalação e o caminho para fechar a primeira empresa.' : 'Plano semana a semana, comigo revisando o que você construir.', pv: [vende ? 'pdv' : C ? 'videos' : 'juliana', 'treino', 'numeros'], g: B ? 'cargos' : 'jeitos' },
        ate15k: { h: vende ? 'Com até R$ 15 mil a sua software house começa pronta.' : alvo === 'projetoBC' ? 'Com até R$ 15 mil eu termino o seu sistema e coloco no ar.' : alvo === 'agentes' ? 'Com até R$ 15 mil a sua área ganha um agente feito por mim.' : 'Com até R$ 15 mil você tem seis meses da minha atenção individual.',
          eu: vende ? 'Vários sistemas com a sua marca e eu do lado na primeira venda.' : alvo === 'projetoBC' ? 'Escopo e prazo fechados: eu e a minha equipe terminamos o que travou.' : alvo === 'agentes' ? 'Eu monto o agente que tira o trabalho repetido da sua área e deixo rodando.' : 'Eu olho o seu caso, monto o plano e acompanho até o resultado aparecer.', pv: [vende ? 'videos' : 'rafael', 'numeros'], g: B ? 'cargos' : 'jeitos' },
        '15kmais': { h: 'Isso é orçamento de quem quer produto, não teste.', eu: 'Eu e a minha equipe construímos o seu sistema sob medida e colocamos no ar.', pv: ['numeros', 'treino'], g: B ? 'mck' : 'jeitos' } }[v]
    }
    if (k === 'dores') {
      var ct = contaPerda(), ls = ct.linhas.filter(function (l) { return FECHO[l.d] }), maior = ls[0].d
      return { n: ct.calc, h: vals.length > 1 ? 'por mês escapando em ' + vals.length + ' lugares ' + emp('n') + '.' : 'por mês escapando só nisso ' + emp('n') + '.', p: 'Estimativa com o que você me contou.', chip: 'ACHEI ONDE MEXER',
        eu: vals.length > 1 ? '' : FECHO[maior][0] + '. Eu instalo e deixo rodando.', l: vals.length > 1 ? ls : null, pv: [FECHO[maior][1]].concat(ls.slice(1).map(function (l) { return FECHO[l.d][1] })), repete: 1,
        g: maior === 'atendimento' || maior === 'vendas' ? 'hbr' : maior === 'manual' ? 'processos' : maior === 'prospeccao' ? 'ramo' : 'ibgeDemo' }
    }
    if (k === 'perda') {
      var cp = contaPerda(), ano = cp.total * 12, dif = cp.chute > cp.calc * 1.3 ? 'Você sente mais do que aparece na conta.' : cp.chute < cp.calc * 0.7 ? 'Você chutou ' + brl(cp.chute) + ' por mês. O vazamento parece maior.' : 'O seu chute bate com a conta.'
      return { n: ano, h: 'por ano saindo do caixa ' + emp('d') + '.', p: cp.chute ? dif : 'Quase nenhum dono sabe esse número. Agora você tem uma estimativa.', eu: 'No resultado eu mostro de onde vem cada real e o que eu faria primeiro no seu lugar.', pv: ['rafael', 'z_marcelo', 'z_patricia', 'numeros'], g: 'ibgeDemo' }
    }
    if (k === 'objetivo') return {
      empresa: { h: 'Quem resolve problema de dono deixa de ser só mais um na equipe.', p: 'Só 44% das empresas fizeram a IA funcionar na operação inteira.', f: 'mck', eu: 'Eu te ajudo a escolher um problema caro da empresa e a aparecer com ele resolvido.', pv: ['bi', 'socio'], g: 'mck' },
      cargo: { n: '+56%', h: 'de salário no mesmo cargo, para quem sabe usar IA.', p: 'Um ano antes, a diferença era de 25%.', f: 'pwc', eu: 'Você aprende no seu trabalho real e chega na conversa de aumento com resultado na mão.', pv: ['bi', 'socio'], g: 'pwc' },
      fora: { h: 'Dá para começar à noite, sem largar o emprego.', p: '6 em cada 10 donos de pequeno negócio vão investir em IA.', f: 'sebrae', eu: 'Você começa com um sistema pronto ou monta o seu comigo. O primeiro cliente pode ser do seu bairro.', pv: ['pdv', 'conversa'], g: 'jeitos' } }[v]
    if (k === 'area') return {
      vendas: { h: 'Na venda, quem responde primeiro bate a meta.', p: 'Até 1 hora: quase 7 vezes mais chance de fechar.', f: 'hbr', eu: 'Um agente que cobra cada orçamento seu e te avisa quando o cliente responde.', pv: ['conversa'], g: 'hbr' },
      financeiro: { h: 'Fechamento na mão come os seus melhores dias do mês.', eu: 'O agente lança, confere e cobra. Você analisa e leva a resposta pronta.', pv: ['z_patricia', 'receber'], g: 'cargos' },
      operacao: { h: 'Operação no chute compra errado e entrega atrasado.', eu: 'Previsão de demanda com os dados da empresa: quanto, de quê e quando.', pv: ['previsao'], g: 'cargos' },
      ti: { h: 'É a TI que decide se a IA vai para o ar ou fica no PowerPoint.', p: 'Só 44% das empresas chegaram à operação inteira.', f: 'mck', eu: 'Eu te passo o método que eu uso para colocar IA em produção sem susto.', pv: ['cameras'], g: 'mck' },
      atendimento: { h: 'Você responde a mesma pergunta o dia inteiro.', eu: 'A IA responde as repetidas e te passa só a conversa que precisa de gente.', pv: ['conversa'], g: 'hbr' },
      outra: { h: 'Toda área tem uma tarefa que ninguém aguenta mais fazer.', eu: 'É por ela que a gente começa: um agente faz e você vira quem resolveu.', pv: ['z_fabio', 'socio'], g: 'cargos' } }[v]
    if (k === 'dev') return v === 'sim' ? { h: 'Você já passou da parte em que a maioria para.', p: 'Só 44% das empresas tiraram a IA do teste.', f: 'mck', eu: 'Falta servidor, login, pagamento e segurança. Eu faço isso todo dia e te mostro como.', pv: ['videos'], g: 'mck' }
      : { h: 'Um problema real resolvido vale mais que dez cursos.', eu: 'Você escolhe o problema, eu te guio até o sistema rodar.', pv: ['z_fabio', 'cameras', 'treino'], g: 'pwc' }
    if (k === 'trava') return {
      deploy: { h: 'O seu sistema está pronto. Só não tem casa.', eu: 'Servidor, domínio e publicação com volta automática se algo quebrar.', pv: ['z_renata', 'treino'], g: 'jeitos' },
      banco: { h: 'Login e banco errados são onde o projeto morre.', eu: 'Banco que aguenta crescer, login seguro e backup que volta de verdade.', pv: ['z_renata', 'treino'], g: 'jeitos' },
      pagamento: { h: 'Sem cobrar na hora, o cliente esfria.', eu: 'Pix e cartão ligados, com o acesso liberado sozinho depois do pagamento.', pv: ['videos', 'treino'], g: 'jeitos' },
      seguranca: { h: 'Um furo de segurança pode custar mais que o sistema inteiro.', eu: 'Eu reviso os 14 furos mais comuns de sistema feito com IA antes de entrar cliente.', pv: ['treino', 'videos'], g: 'jeitos' },
      ninguem: { h: 'Sistema sem usuário não é problema de código. É de oferta.', eu: 'Eu te ajudo a achar quem tem a dor e a cobrar por ela. A IA busca os contatos.', pv: ['prospeccao', 'numeros'], g: 'jeitos' } }[v]
    if (k === 'sonho') {
      var nc = Math.ceil((META[v] || 3000) / TICKET)
      return {
        extra: { n: nc + ' clientes', h: 'pagando R$ 500 por mês já são R$ 2.000 a mais todo mês.', p: '6 em cada 10 donos de pequeno negócio vão investir em IA nos próximos meses.', f: 'sebrae', eu: 'Você monta uma IA que atende o WhatsApp de um negócio do seu bairro e cobra todo mês. Eu te mostro o passo a passo.', pv: ['conversa', 'z_fabio'], g: 'jeitos' },
        familia: { h: 'Trabalhar para viver, não viver para trabalhar.', p: '4 em cada 10 pessoas gastam um quarto da semana em tarefa repetida.', f: 'smart', eu: 'Foi o que eu fiz: coloquei a IA no repetitivo e ganhei as noites com os meus três filhos. Te mostro como fazer o mesmo.', pv: ['numeros', 'juliana'], g: 'jeitos' },
        largar: { n: nc + ' clientes', h: 'pagando R$ 500 por mês somam R$ 6.000. É aí que o emprego vira opção.', eu: 'Você começa por fora, no seu horário, e só sai quando a renda da IA passar o salário. Sem pular no escuro.', pv: ['z_fabio', 'numeros'], g: 'jeitos' },
        recomeco: { h: 'Recomeçar com IA é recomeçar na frente.', p: 'Quem sabe usar IA ganha 56% a mais no mesmo cargo.', f: 'pwc', eu: 'Do zero, com o que você tem hoje. Primeiro o primeiro cliente, depois o resto.', pv: ['z_renata', 'juliana'], g: 'jeitos' } }[v]
    }
    if (k === 'hoje') return {
      clt: { h: 'O salário banca o começo. Você não precisa pular no escuro.', p: 'Quem sabe IA já ganha 56% a mais no mesmo cargo.', f: 'pwc', eu: 'Poucas horas por semana, com um projeto que dá para vender ou mostrar ao chefe.', pv: ['juliana'], g: 'jeitos' },
      autonomo: { h: 'Você vende hora, e a hora acabou.', eu: 'A IA faz a parte repetida e você atende mais gente no mesmo dia.', pv: ['conversa'], g: 'jeitos' },
      dev: { h: 'Você programa. Agora falta cobrar todo mês.', p: 'Quem sabe IA ganha 56% a mais no mesmo cargo.', f: 'pwc', eu: 'Você pega um sistema pronto, põe a sua marca e vende assinatura em vez de hora.', pv: ['treino'], g: 'jeitos' },
      negocio: { h: 'A sua base de clientes é o seu primeiro mercado de IA.', p: '6 em cada 10 donos vão investir em IA.', f: 'sebrae', eu: 'A gente resolve no seu negócio primeiro e depois vende a mesma solução para os seus clientes.', pv: ['socio'], g: 'sebrae' } }[v]
    if (k === 'quer') return {
      descobrir: { h: 'Quem escolhe o caminho certo chega antes de quem sai correndo.', eu: 'No resultado eu te mostro o caminho mais curto para o seu caso: o que vender, para quem e quanto cobrar.', pv: ['z_fabio', 'juliana'], g: 'jeitos' },
      aprender: { h: 'Aprender sozinho custa meses. E muita gente para no meio.', eu: 'Você aprende fazendo o seu projeto, comigo revisando cada passo.', pv: ['juliana', 'z_renata', 'cameras'], g: 'cargos' },
      producao: { h: 'Você já passou da parte em que a maioria para.', p: 'Só 44% das empresas tiraram a IA do teste.', f: 'mck', eu: 'Eu ponho o seu sistema no ar: servidor, login, pagamento e segurança.', pv: ['videos'], g: 'mck' },
      softwarehouse: { h: 'Software house cobra mensalidade, não hora.', eu: 'Eu te entrego os sistemas com a sua marca e te ajudo a achar as empresas para ligar.', pv: ['prospeccao'], g: 'jeitos' },
      produto: { h: 'Produto pronto pula a parte de construir. Você já começa vendendo.', eu: 'Código, instalação e a sua marca em até 5 dias úteis.', pv: ['pdv', 'treino'], g: 'jeitos' },
      conteudo: { h: 'Quem posta todo dia ganha. E ninguém aguenta editar todo dia.', eu: 'A IA corta, legenda e monta o vídeo. Você só escolhe e posta.', pv: ['videos'], g: 'jeitos' } }[v]
    if (k === 'usa_ia') return {
      nunca: { h: 'Melhor assim: você começa do jeito certo, sem vício.', eu: 'Do zero mesmo. Você pede em português, e eu te mostro como pedir.', pv: ['z_renata', 'juliana', 'cameras'], g: 'jeitos' },
      pouco: { h: 'Você já tem a base. Falta virar dinheiro.', eu: 'A gente pega o que você já faz e transforma em algo que alguém paga todo mês.', pv: ['z_fabio', 'cameras'], g: 'jeitos' },
      bastante: { h: 'Você não precisa de mais ferramenta. Precisa de cliente.', eu: 'Oferta, preço e a lista de empresas para abordar. O técnico você já tem.', pv: ['prospeccao', 'cameras'], g: 'jeitos' } }[v]
    if (k === 'prazo') return {
      '30d': { h: 'Em 30 dias, só dá tempo de vender o que já está pronto.', eu: 'Então a gente começa por produto pronto e por uma lista de empresas da sua região.', pv: ['prospeccao', 'conversa'], g: 'jeitos' },
      '90d': { h: 'Em 90 dias dá para montar, mostrar e cobrar.', eu: 'Primeiro mês montando, segundo mostrando, terceiro cobrando. Comigo do lado.', pv: ['conversa', 'numeros'], g: 'jeitos' },
      sempressa: { h: 'Sem pressa funciona. Sem começar, não.', eu: 'Um passo por semana, no seu ritmo, com algo rodando no fim de cada um.', pv: ['juliana', 'conversa'], g: 'jeitos' } }[v]
    return null
  }

  // qual dado mostrar em cada resposta (ordem de preferência; não repete no mesmo Raio-X)
  function dadoDe(p, vals) {
    var v = vals[0], k = p.chave, has = function (x) { return vals.indexOf(x) >= 0 }
    if (k === 'perfil') return [{ dono: 'br_eua', gestor: 'mck', func: 'ms', ganhar: 'demanda' }[v]]
    if (k === 'ramo') return { comercio: ['perdas'], food: ['hbr'], servico: ['hbr'], oficina: ['hbr60', 'hbr'], industria: ['ind'], outro: ['horas'] }[v]
    if (k === 'fatura' || k === 'fatura_empresa') return [dadoPorte(v) || 'mck', 'mck']
    if (k === 'folha') return ['horas', 'mck']
    if (k === 'investe') return R.perfil === 'A' ? ['fecha', 'mck', 'br_eua'] : RX.perfil(R) === 'B' ? ['pwc', 'ms', 'br_eua'] : ['pwc', 'demanda', 'horas']
    if (k === 'dores') return has('atendimento') || has('vendas') || has('prospeccao') ? ['hbr', 'hbr60', 'mck'] : has('compras') && /comercio|food|oficina|industria/.test(R.ramo || '') ? ['perdas', 'mck'] : has('manual') || has('dados') ? ['horas', 'mck'] : ['mck', 'hbr60']
    if (k === 'perda') return ['fecha', 'hbr60', 'mck']
    if (k === 'objetivo') return [{ empresa: 'mck', cargo: 'pwc', fora: 'demanda' }[v], 'ms']
    if (k === 'area') return v === 'vendas' || v === 'atendimento' ? ['hbr', 'hbr60'] : v === 'ti' ? ['mck', 'pwc'] : ['horas', 'pwc']
    if (k === 'dev') return v === 'sim' ? ['mck', 'pwc'] : ['pwc', 'ms']
    if (k === 'trava') return ['mck', 'pwc', 'demanda']
    if (k === 'sonho') return [{ extra: 'demanda', familia: 'horas', largar: 'demanda', recomeco: 'pwc' }[v], 'demanda']
    if (k === 'hoje') return [{ clt: 'pwc', autonomo: 'demanda', dev: 'pwc', negocio: 'br_eua' }[v], 'demanda']
    if (k === 'quer') return [{ descobrir: 'demanda', aprender: 'ms', producao: 'mck', softwarehouse: 'demanda', produto: 'demanda', conteudo: 'criador' }[v], 'br_eua']
    if (k === 'usa_ia') return ['ms', 'pwc']
    if (k === 'prazo') return ['demanda', 'pwc', 'br_eua']
    return []
  }

  var pvVistas = {}, ultPv = ''
  function escolhePv(x) {
    var l = (x.pv || []).concat(['numeros', 'rafael', 'cameras'])
    for (var i = 0; i < l.length; i++) if (!pvVistas[l[i]] || (x.repete && !i)) { ultPv = pvVistas[l[i]] ? '' : l[i]; pvVistas[l[i]] = 1; return l[i] }
    ultPv = ''; return l[0]
  }
  function contaSobe(el) {
    if (!el) return
    var alvo = +el.getAttribute('data-brl'), t0 = Date.now()
    var passo = function () { var k = Math.min(1, (Date.now() - t0) / 1100); el.textContent = brl(alvo * (1 - Math.pow(1 - k, 3))); if (k < 1) requestAnimationFrame(passo) }
    el.textContent = brl(0); requestAnimationFrame(passo); setTimeout(function () { el.textContent = brl(alvo) }, 1500)
  }
  // uma linha só: o que a pessoa já contou
  function perfilHtml() {
    var t = [], fx = ROT.fatura || ROT.fatura_empresa
    var quem = { dono: 'Dono', gestor: 'Gestor', func: 'Empregado', ganhar: 'Renda com IA' }[R.quem]
    if (quem) t.push(quem)
    if (R.ramo && R.ramo !== 'outro') t.push({ comercio: 'Comércio', food: 'Food', servico: 'Serviços', oficina: 'Oficina', industria: 'Indústria' }[R.ramo])
    if (ROT.hoje) t.push(ROT.hoje)
    if (ROT.area) t.push(ROT.area)
    if (fx && fx !== 'Não sei') t.push(fx + '/mês')
    if (R.quer) t.push({ aprender: 'Aprender', producao: 'Pôr no ar', softwarehouse: 'Software house', produto: 'Vender pronto', conteudo: 'Conteúdo' }[R.quer])
    return t.length > 1 ? '<p class="imp-perfil">' + t.map(esc).join(' · ') + '</p>' : ''
  }
  function feedback(base, f, daIA, vals) {
    var p = atual, x = resposta(p, vals || []) || { h: base.replace(/<[^>]+>/g, ''), eu: 'No resultado eu mostro como isso entra no seu plano.', pv: ['numeros'], g: 'processos' }
    x.d = x.d || dadoDe(p, vals || [])
    var c = contagem(), ultimo = !proxima(), dado = escolheDado(x), g = GUIAS[x.g || 'processos'], pv = escolhePv(x), chip = x.chip || f.chip
    setTimeout(function () {
      mostra('<div class="meta"><span>' + c.feitas + ' de ' + c.total + ' respondidas</span>' + seloHtml() + '</div>' +
        '<div class="imp' + (x.l ? ' cheia' : '') + '">' + (daIA ? '<div class="fb" id="fb"><div class="av p"></div><div class="bal">' + base + '</div></div>' : perfilHtml()) +
        (chip ? '<span class="imp-k">' + esc(chip) + '</span>' : '') +
        (x.n ? '<div class="imp-n"' + (typeof x.n === 'number' ? ' data-brl="' + Math.round(x.n / 10) * 10 + '"' : '') + '>' + (typeof x.n === 'number' ? brl(x.n) : esc(x.n)) + '</div>' : '') +
        '<h2 class="imp-h' + (x.n ? ' com-n' : '') + '">' + esc(x.h) + '</h2>' +
        (x.p && !x.f ? '<p class="imp-p">' + esc(x.p) + '</p>' : '') +
        dadoHtml(dado) +
        '<div class="imp-eu"><span>COMO EU RESOLVO</span>' + (x.eu ? '<p>' + esc(x.eu) + '</p>' : '') +
        (x.l ? '<ul>' + x.l.slice(0, 3).map(function (l) { return '<li><b>' + esc(CURTO[l.d]) + '</b><em>' + brl(l.v) + '</em><small>' + esc(FECHO[l.d][0]) + '</small></li>' }).join('') + (x.l.length > 3 ? '<li class="mais">e mais ' + (x.l.length - 3) + ', no seu resultado</li>' : '') + '</ul>' : '') + '</div>' +
        provaHtml(pv) +
        '<a class="imp-pdf" id="imp-pdf" data-f="' + (x.g || 'processos') + '" href="' + g[1] + '" target="_blank" rel="noopener"><span class="imp-pdf-ic">PDF</span><span><b>' + esc(g[0]) + '</b><small>Grátis, para ler com calma depois</small></span></a>' +
        '</div>' +
        '<div class="seg-fixo"><button class="btn ouro" type="button" id="seg">' + (ultimo ? 'Ver meu resultado' : 'Continuar') + '</button><a href="#" id="voltar" class="voltar">voltar</a></div>')
      sobeSelo(f.selo)
      contaSobe(document.querySelector('.imp-n[data-brl]'))
      rt('RaioXImpacto', { pergunta: p.chave, tipo: pv })
      $('#seg').onclick = avancar
      var pdf = $('#imp-pdf'); pdf.onclick = function () { rt('EstudoPdf', { estudo: pdf.getAttribute('data-f'), pergunta: p.chave }) }
      $('#voltar').onclick = function (e) { e.preventDefault(); voltar() }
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

  // ------------------------------------------------------------------ ofertas (spec 114). Quem vê o quê está em regras.js; aqui só o texto.
  // Principal e segunda opção nunca passam do orçamento marcado. Só o upsell, depois da compra, pode passar.
  var LOJA = {}
  try { LOJA = JSON.parse(($('#rx-loja') || {}).textContent || '{}') } catch (e) {}
  var PLANOS = { 'gesthor-essencial': ['Essencial', '1 loja, 1 caixa e 3 usuários'], 'gesthor-pro': ['Pro', '1 loja, 3 caixas e 10 usuários'], 'gesthor-avancado': ['Avançado', '2 lojas, 5 caixas e 30 usuários'], 'gesthor-empresa': ['Empresa', '2 lojas, 10 caixas e usuários sem limite'] }
  var OF = {
    projeto: { tipo: 'Implantação acompanhada', h: 'Eu coloco a IA para rodar na sua empresa em 90 dias', p: 'Na call de 30 minutos eu faço o Raio-X ao vivo e te mostro o plano: o que a IA assume primeiro, em quanto tempo e quanto volta.', inv: 'Implantação de 90 dias a partir de R$ 14.997, em até 12x. Depois, a operação mensal cuida de tudo. Você decide depois da call.' },
    'implantacao-6m': { tipo: 'Implantação completa', h: 'IA na operação inteira, comigo do lado por 6 meses', p: 'Na call eu faço o Raio-X ao vivo e te mostro as frentes: vendas, atendimento, compras, caixa e números, uma depois da outra.', inv: 'Implantação de 6 meses a partir de R$ 29.997, em até 12x. Operações maiores são orçadas na call. Você decide depois.' },
    agentes: { tipo: 'Agente sob medida', h: 'Um agente de IA resolvendo a dor que mais te custa', p: 'Na call eu te mostro qual agente resolve primeiro onde o dinheiro escapa, com prazo e retorno.', inv: 'A partir de R$ 5.997, em até 12x, com a operação mensal a partir de R$ 997. Você decide depois da call.' },
    individual: { tipo: 'Mentoria individual', h: 'Mentoria individual comigo, por 3 meses', p: 'Eu e você, no seu caso. Antes eu converso com você para ver se faz sentido, e a call já é o Raio-X da sua situação.', inv: '3 meses por R$ 4.997, em até 12x. Quer ir mais longe? 6 meses por R$ 9.997. Você decide depois da call.' },
    'individual-6m': { tipo: 'Mentoria individual', h: 'Mentoria individual comigo, por 6 meses', p: 'Eu e você, no seu caso, até o resultado aparecer. Antes eu converso com você para ver se faz sentido, e a call já é o Raio-X da sua situação.', inv: '6 meses por R$ 9.997, em até 12x. Você decide depois da call.' },
    projetoBC: { tipo: 'Projeto de escopo fechado', h: 'Eu construo o seu sistema, com escopo e prazo fechados', p: 'Na call eu entendo o que você quer construir e te mostro o projeto: escopo, prazo e como ele começa a dar dinheiro.', inv: 'Projetos de escopo fechado a partir de R$ 9.997, em até 12x. Você decide depois da call.' },
    gesthor: { tipo: 'Sistema com IA para a sua empresa', p: 'O sistema que eu criei para comércio: vende, controla o estoque, emite nota e a IA te avisa onde o dinheiro escapa.', cta: 'Começar meus 3 dias grátis' },
    'mentoria-whatsapp': { tipo: 'Mentoria no WhatsApp', h: 'Mentoria comigo no WhatsApp, por 3 meses', p: 'Você monta a sua IA comigo, no seu caso real. Travou, manda o print, eu destravo. A comunidade inteira vem junto.', de: 1497, cta: 'Quero a mentoria' },
    'mentoria-grupo': { tipo: 'Mentoria em grupo', h: 'Mentoria comigo em grupo, por 6 meses', p: 'Seis meses montando a sua IA com o meu método, no seu caso real. Travou, manda o print, eu destravo. A comunidade inteira vem liberada.', de: 2997, cta: 'Quero a mentoria' },
    'claude-code': { tipo: 'Comece hoje', h: 'Claude Code: do zero ao sistema no ar', p: 'O passo a passo que eu uso para construir sistema com IA, do primeiro comando até o sistema funcionando.', de: 297, cta: 'Quero o Claude Code' },
    'atendimento-omnicanal-ia': { tipo: 'Comece hoje', h: 'Monte uma IA que atende o WhatsApp de um negócio', p: 'O passo a passo para colocar uma IA atendendo no WhatsApp com as regras do negócio, e gente assumindo quando precisa. É o serviço que você vende todo mês.', cta: 'Quero aprender a montar' },
    'pack-agentes': { tipo: 'Comece hoje', h: '9 agentes de IA prontos para dividir o trabalho', p: 'Atendente, vendedor, financeiro, contratos, recrutador e mais quatro: as instruções prontas para colar no Claude ou no ChatGPT.', cta: 'Quero os 9 agentes' },
    'kit-criador': { tipo: 'Comece hoje', h: 'Kit Criador: vídeo, imagem e voz com IA', cta: 'Quero o Kit Criador' },
    'kit-agentes': { tipo: 'Comece hoje', h: '3 agentes de IA prontos para o seu trabalho', p: 'Você cola, troca os dados da empresa e a IA já trabalha no tom certo.', cta: 'Quero os 3 agentes' },
    'automacao-de-navegador-ia': { tipo: 'Comece hoje', h: 'A IA usa os seus sistemas por você', p: 'Ela abre o site, preenche, copia, baixa e confere, como uma pessoa faria. A tarefa mais chata da sua semana sai da sua mão.', cta: 'Quero automatizar' },
    'producao-de-midia-ia': { tipo: 'Comece hoje', h: 'Produção de imagem e vídeo com IA', p: 'O passo a passo para criar imagem, vídeo e voz com IA e postar todo dia sem passar a noite editando.', cta: 'Quero produzir com IA' },
    caixai: { tipo: 'Produto pronto para vender', h: 'Um sistema de gestão com a sua marca', p: 'O código do sistema com IA que já roda em loja de verdade, instalado, para você vender como seu.', cta: 'Quero o código' },
    'software-house': { tipo: 'Software house pronta', h: 'Sua software house pronta para vender', p: 'Código dos sistemas, a sua marca, mentoria comigo e os primeiros contatos para você começar a vender.', cta: 'Quero minha software house' }
  }
  // por que a segunda opção faz sentido para esta pessoa
  var POR_QUE = {
    'mentoria-whatsapp': 'Você faz, eu te guio no WhatsApp por 3 meses.', 'mentoria-grupo': 'Você faz, eu te guio por 6 meses, com a comunidade inteira liberada.', 'kit-dono-de-negocio': 'Tudo pronto para você mesmo colocar a IA para rodar na empresa.', 'prospeccao-ia': 'O agente que acha empresa na sua região e traz o contato.',
    'colecao-completa': 'As 19 áreas de uma vez, para você aprender no seu ritmo.', 'caixai-sem-ia': 'O mesmo sistema, sem a IA, para começar a vender gastando menos.', cortai: 'O sistema de cortes de vídeo com a sua marca, para usar ou vender.'
  }
  function precos() { var p = {}, k; for (k in LOJA) p[k] = LOJA[k].v; for (k in RX.PRECO) p[k] = RX.PRECO[k]; return p }
  function reais(v) { return 'R$\u00a0' + v.toLocaleString('pt-BR', { minimumFractionDigits: v % 1 ? 2 : 0, maximumFractionDigits: 2 }) }
  function montaOferta(k) {
    var g = PLANOS[k], l = LOJA[k] || {}, o = Object.assign({}, g ? OF.gesthor : OF[k] || {}), v = precos()[k]
    o.k = k; o.call = !!RX.CALL[k]; o.gesthor = !!g; o.valor = v; o.slug = g ? k + '-teste' : k
    if (g) { o.h = 'Gesthor ' + g[0] + ': caixa, estoque, nota e IA'; o.preco = '3 dias grátis'; o.unid = 'depois ' + reais(v) + ' por mês · ' + g[1] }
    o.tipo = o.tipo || 'Produto pronto'; o.h = o.h || l.n; o.p = o.p || l.c || ''; o.preco = o.preco || reais(v); o.de = o.de ? reais(o.de) : ''
    o.unid = o.unid || (v >= 100 ? 'ou 12x de ' + reais(Math.round(v * 10.329) / 100) : 'pagamento único')
    o.cta = o.cta || 'Quero este'
    return o
  }
  function rotear() { return RX.principal(R) }
  // §14 conta da liberdade (quem quer renda): meta por mês pelo sonho, R$ 500 por cliente por mês
  var TICKET = 500, META = { extra: 2000, recomeco: 3000, familia: 4000, largar: 6000 }
  var META_POR = { extra: 'a renda extra que você marcou', recomeco: 'para recomeçar com folga', familia: 'para trabalhar menos e ficar com a família', largar: 'para passar um salário e sair com segurança' }
  var META_FIM = { extra: '', recomeco: ' e recomeçar com o pé direito', familia: ' e mais tempo com quem você ama', largar: ' e o emprego virar opção' }
  function numTx(v) { if (numero && numero.tipo === 'meta') { var n = Math.round(v); return n + (n === 1 ? ' cliente' : ' clientes') } return brl(v) }

  // número do resultado (§18.7): A/B perda por ano; C quanto pode faturar por mês
  var MEIO_FAT = { ate20k: 15000, ate50k: 35000, ate200k: 110000, ate1m: 450000, '1mmais': 1500000, naosei: 80000 }
  var MEIO_PERDA = { ate2k: 1500, ate10k: 6000, ate50k: 25000, '50kmais': 60000 }
  var MEIO_FOLHA = { so: 0, ate10k: 6000, ate30k: 20000, ate100k: 60000, '100kmais': 150000 }
  // premissas por ponto de vazamento: [base, fração, rótulo, como explico a conta]
  var TAXA = {
    prospeccao: ['fat', 0.08, 'Cliente novo da sua região que nunca ouviu falar de você', 'Vaga de cliente novo que fica vazia por falta de contato, por mês'],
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
    if (RX.perfil(R) === 'C') {
      var meta = META[R.sonho] || 3000, cl = Math.ceil(meta / TICKET)
      return { tipo: 'meta', v: cl, meta: meta, ticket: TICKET, horas: Math.max(4, cl * 2) }
    }
    // dev de empresa que já tem sistema pronto: quanto a empresa pode faturar com ele
    var base = { aprender: 4000, producao: 6000, softwarehouse: 15000, produto: 8000, conteudo: 4000 }[R.quer] || 5000
    base *= { nunca: 0.6, pouco: 1, bastante: 1.4 }[R.usa_ia] || 1.1
    base *= { ate100: 0.5, ate400: 0.65, ate1k: 0.8, ate6k: 1, ate15k: 1.3, '15kmais': 2 }[R.investe] || 1
    return { tipo: 'ganho', v: Math.max(2500, Math.round(base / 100) * 100) }
  }
  function passosPadrao(k) {
    var g = ['Colocar caixa, estoque e nota num lugar só', 'Deixar a IA avisar o que está parado e o que está faltando', 'Usar os números do sistema para comprar e vender melhor']
    var d = {
      projeto: ['Mapear onde o dinheiro escapa, com os números da sua operação', 'Colocar a IA no processo que mais perde, medindo o ganho toda semana', 'Expandir para as outras áreas com o que já se pagou'],
      agentes: ['Escolher o processo que mais perde dinheiro hoje', 'Colocar um agente nele, ligado aos seus sistemas e ao WhatsApp', 'Medir o ganho no primeiro mês e só então ampliar'],
      individual: ['Entender exatamente onde você está e aonde quer chegar', 'Montar um plano individual, com o que fazer em cada semana', 'Executar com acompanhamento direto comigo'],
      'individual-6m': ['Entender exatamente onde você está e aonde quer chegar', 'Montar um plano individual, com o que fazer em cada semana', 'Executar comigo até o resultado aparecer'],
      'implantacao-6m': ['Mapear onde o dinheiro escapa em cada área', 'Colocar a IA na frente que mais perde e medir o ganho', 'Ir para a próxima frente todo mês, com o que já se pagou'],
      'mentoria-grupo': ['Escolher um problema real para resolver com IA', 'Montar a solução comigo, passo a passo, no grupo', 'Colocar para rodar, mostrar o resultado e cobrar'],
      projetoBC: ['Desenhar o sistema e o que ele precisa fazer para dar dinheiro', 'Construir com a minha equipe, com entregas semanais', 'Colocar no ar e te ensinar a operar e vender'],
      'mentoria-whatsapp': ['Escolher um problema real para resolver com IA', 'Montar a solução comigo, passo a passo, no WhatsApp', 'Colocar para rodar e mostrar o resultado'],
      'claude-code': ['Instalar o Claude Code e fazer o primeiro sistema simples', 'Resolver um problema real seu ou da empresa com ele', 'Mostrar o resultado e cobrar por isso'],
      'atendimento-omnicanal-ia': ['Montar a sua primeira IA de atendimento no WhatsApp', 'Testar com as regras de um negócio do seu bairro', 'Cobrar todo mês e partir para o próximo cliente'],
      'pack-agentes': ['Colar os agentes no Claude ou no ChatGPT e testar no seu dia', 'Usar os que mais poupam tempo para atender e vender', 'Oferecer o mesmo para um negócio que precisa'],
      'kit-criador': ['Escolher um formato de vídeo que funciona no seu nicho', 'Produzir com IA: roteiro, imagem, voz e corte', 'Publicar toda semana e repetir o que deu resultado'],
      'kit-agentes': ['Colar o agente de atendimento e trocar os dados da empresa', 'Deixar ele responder as perguntas que se repetem', 'Ligar o vendedor de follow-up e mostrar o resultado'],
      'automacao-de-navegador-ia': ['Escolher a tarefa que mais se repete na sua semana', 'Ensinar a IA a fazer essa tarefa no sistema que você já usa', 'Mostrar o tempo que voltou e partir para a próxima'],
      'producao-de-midia-ia': ['Escolher um formato de vídeo que funciona no seu nicho', 'Montar a produção com IA: roteiro, imagem, voz e corte', 'Publicar todo dia e repetir o que deu resultado'],
      caixai: ['Pegar o sistema pronto, com a sua marca', 'Instalar no primeiro cliente com o meu passo a passo', 'Vender para a próxima loja com a mesma receita'],
      'software-house': ['Começar com a software house montada e a sua marca', 'Fechar os primeiros clientes com os contatos que vêm junto', 'Crescer com recorrência mensal, não com hora']
    }
    return PLANOS[k] ? g : d[k] || d['mentoria-whatsapp']
  }

  function analisando() {
    var k = rotear(); oferta = montaOferta(k)
    var n = calcula(); numero = n
    rt('RaioXAnalise', { ramo: R.perfil, oferta: k })
    post('/api/raiox/progresso', { sessao: sessao, passo: 99, perfil: R.perfil, respostas: R, oferta: k, origem: origem, concluiu: true }, 6000).catch(function () {})
    var pIA = post('/api/raiox/resultado', { contexto: ctx(), oferta: oferta.tipo + ': ' + oferta.h + (oferta.call ? ' (call grátis de 30 minutos comigo)' : ' (compra direta no site, sem call)') }, 10000).then(function (j) { return j.passos || [] }).catch(function () { return [] })
    var linhas = R.perfil === 'A' ? ['Lendo seu faturamento', 'Comparando com empresas do seu ramo', 'Somando onde o dinheiro escapa', 'Montando o que eu faria no seu lugar']
      : R.perfil === 'B' && R.objetivo !== 'fora' ? ['Lendo o seu momento', 'Comparando com quem já sobe com IA', 'Calculando quanto a empresa deixa na mesa', 'Montando o que eu faria no seu lugar']
        : ['Lendo o seu momento', 'Comparando com quem já ganha com IA', 'Calculando quantos clientes faltam para o seu objetivo', 'Montando o seu caminho']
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

  function numeroHtml(fim) {
    var n = lead.nome ? esc(lead.nome.split(' ')[0]) + ', ' : ''
    if (numero.tipo === 'meta') return '<p class="ola">' + n + (n ? 'f' : 'F') + 'altam só</p><div class="num ganho" id="num">' + numTx(fim ? numero.v : 0) + '</div><p class="num-sub meta-sub">pagando ' + brl(numero.ticket) + ' por mês para você ter <b>' + brl(numero.meta) + ' a mais todo mês</b>' + (META_FIM[R.sonho] || '') + '.</p>'
    return numero.tipo === 'perda'
      ? '<p class="ola">' + n + (n ? 'v' : 'V') + 'ocê está deixando de ganhar</p><div class="num perda" id="num">R$ 0</div><p class="num-sub">por ano, pelo que você me contou. Todo mês sem IA, <b>' + brl(numero.v / 12) + '</b> vão embora ' + emp('d') + '.</p>'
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
    var m = porMes(), vz = vazamentos(), maior = vz[0][1]
    return '<div class="card perda-viva"><div class="pv-tiles"><div><span>por mês</span><b>' + brl(m) + '</b></div><div><span>por semana</span><b>' + brl(m * 12 / 52) + '</b></div><div><span>por dia</span><b>' + brl(m / 30) + '</b></div></div>' +
      '<p class="pv-hoje">Só hoje, até agora: <b id="pv-hoje">R$ 0,00</b></p>' +
      '<details class="como"><summary>De onde vem esse número</summary><div class="vaza">' + vz.map(function (v) {
        return '<div><p><span>' + esc(v[0]) + '</span><b>' + brl(v[1]) + '/mês</b></p><i style="--w:' + Math.max(8, Math.round(v[1] / maior * 100)) + '%"></i>' + (v[2] ? '<small>' + esc(v[2]) + '</small>' : '') + '</div>' }).join('') + '</div>' + comoHtml() +
      '<p class="vaza-fim">Se nada mudar: <b>' + brl(m * 12) + '</b> em 1 ano e <b>' + brl(m * 36) + '</b> em 3 anos.</p></details></div>'
  }
  function metaHtml() {
    var cl = numero.v, ser = R.quer === 'conteudo' ? 'cuidando do conteúdo de um pequeno negócio com IA' : 'com uma IA atendendo o WhatsApp de um pequeno negócio'
    var pz = { '30d': ['Semanas 1 e 2: montar a sua primeira IA, comigo do lado', 'Semana 3: mostrar para 10 negócios do seu bairro', 'Semana 4: o primeiro cliente pagando'],
      '90d': ['Mês 1: montar e testar a sua primeira IA', 'Mês 2: o primeiro cliente pagando', 'Mês 3: ' + cl + ' clientes e a meta batida'],
      sempressa: ['Um passo por semana, no seu horário', 'O primeiro cliente quando a IA estiver redonda', cl + ' clientes no seu ritmo, sem largar nada antes da hora'] }[R.prazo] ||
      ['Mês 1: montar e testar a sua primeira IA', 'Mês 2: o primeiro cliente pagando', 'Mês 3: ' + cl + ' clientes e a meta batida']
    return '<div class="card meta-viva"><div class="pv-tiles"><div><span>meta por mês</span><b>' + brl(numero.meta) + '</b></div><div><span>clientes</span><b>' + cl + '</b></div><div><span>horas por semana</span><b>~' + numero.horas + ' h</b></div></div>' +
      '<div class="caminho"><h4>O seu caminho</h4><ol>' + pz.map(function (x) { return '<li>' + esc(x) + '</li>' }).join('') + '</ol></div>' +
      '<details class="como"><summary>Como eu calculei</summary><ul><li>Meta: <b>' + brl(numero.meta) + ' por mês</b>, ' + (META_POR[R.sonho] || 'uma meta média para começar') + '</li>' +
      '<li>Cada cliente: <b>' + brl(numero.ticket) + ' por mês</b>, ' + ser + '. É o valor que eu uso como ponto de partida</li>' +
      '<li>' + brl(numero.meta) + ' ÷ ' + brl(numero.ticket) + ' = <b>' + numTx(cl) + '</b></li><li>Cerca de 2 horas por semana para cada cliente, depois que a IA está montada</li></ul>' +
      '<p>Estimativa, não promessa. O que muda o jogo é começar.</p></details></div>'
  }
  function comoHtml() {
    var c = numero.conta; if (!c) return ''
    var it = ['Faturamento: <b>' + brl(c.fat) + '/mês</b> (meio da faixa que você marcou)',
      c.soEu ? 'Sem equipe: seu tempo vale <b>' + brl(c.folha) + '/mês</b>, 12% do faturamento' : 'Folha: <b>' + brl(c.folha) + '/mês</b>' + (c.folhaMedia ? ' (média de 22% do faturamento, porque você não sabia)' : ' (meio da faixa que você marcou)'),
      'Soma dos pontos que você marcou, com as premissas acima: <b>' + brl(c.calc) + '/mês</b>, limitada a 30% do faturamento']
    if (c.chute && c.total > c.calc) it.push('Seu chute: <b>' + brl(c.chute) + '/mês</b>. Entra com peso 1/3, a conta com peso 2/3: <b>' + brl(c.total) + '/mês</b>')
    else if (c.chute) it.push('Seu chute: <b>' + brl(c.chute) + '/mês</b>, abaixo da conta. Fico com a conta: quase todo dono erra para menos')
    return '<h4>Como eu calculei</h4><ul>' + it.map(function (t) { return '<li>' + t + '</li>' }).join('') + '</ul><p>Estimativa com premissas de mercado, não promessa. Na call eu refaço com os números reais da sua operação.</p>'
  }
  function tickHoje() {
    var el = $('#pv-hoje'); if (!el) return
    var dia = porMes() / 30
    function f() { if (!document.body.contains(el)) return; var d = new Date(), s = d.getHours() * 3600 + d.getMinutes() * 60 + d.getSeconds() + d.getMilliseconds() / 1000
      el.textContent = 'R$ ' + (dia * s / 86400).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }); setTimeout(f, 250) }
    f()
  }

  // prova do que está sendo vendido: cada lista só tem o que combina com a oferta (nada de prova de um produto vendendo outro)
  var PROVAS_OF = {
    gesthor: ['pdv', 'socio', 'estoque'], 'mentoria-whatsapp': ['rafael', 'juliana', 'numeros'], individual: ['rafael', 'juliana', 'numeros'],
    'individual-6m': ['rafael', 'juliana', 'numeros'], 'mentoria-grupo': ['rafael', 'juliana', 'numeros'], 'implantacao-6m': ['z_marcelo', 'z_patricia', 'numeros'],
    agentes: ['socio', 'conversa', 'z_patricia', 'numeros'], projeto: ['z_marcelo', 'z_patricia', 'numeros'], projetoBC: ['videos', 'treino', 'pdv', 'numeros'],
    'claude-code': ['z_renata', 'juliana', 'treino'], 'kit-agentes': ['z_fabio', 'conversa'],
    'atendimento-omnicanal-ia': ['conversa', 'z_carla', 'numeros'], 'pack-agentes': ['z_fabio', 'numeros'], 'kit-criador': ['videos', 'numeros'],
    'kit-dados': ['bi', 'previsao', 'numeros'], 'engenharia-de-ia': ['cameras', 'z_renata', 'numeros'],
    'publicacao-apps-lojas': ['treino', 'z_renata'], 'bancos-de-dados-rag': ['z_renata', 'treino'], 'pix-boleto-api-bancaria': ['receber', 'treino'], 'engenharia-software-ia': ['z_renata', 'treino'], 'automacao-de-navegador-ia': ['juliana', 'numeros'], 'producao-de-midia-ia': ['videos', 'numeros'],
    caixai: ['pdv', 'z_sergio', 'z_rogerio', 'socio'], 'software-house': ['pdv', 'videos', 'treino', 'z_sergio']
  }
  // dono: o caso do mesmo ramo vai na frente, se for do mesmo tipo de oferta (sistema para loja ou IA feita por mim)
  var CASO = { comercio: 'z_rogerio', food: 'z_aline', oficina: 'z_sergio', servico: 'z_carla', industria: 'z_marcelo', outro: 'z_patricia' }
  function provasDaOferta(o) {
    var l = (PROVAS_OF[o.gesthor ? 'gesthor' : o.k] || ['numeros']).slice(), z = CASO[R.ramo]
    if (R.perfil === 'A' && z) {
      if (o.gesthor === /z_rogerio|z_aline|z_sergio/.test(z)) l.unshift(z)
      if (o.gesthor && R.ramo === 'food') l.splice(2, 0, 'cozinha')
    }
    if (R.perfil !== 'A' && /mentoria|individual/.test(o.k)) {
      if (R.quer === 'conteudo') l.unshift('videos')
      else if (R.quer === 'aprender' || R.trava === 'deploy') l.unshift('z_renata')
    }
    return l.filter(function (x, i) { return l.indexOf(x) === i }).slice(0, 3)
  }
  var INCLUI = {
    projeto: ['Raio-X ao vivo, com os números da sua operação', 'O mapa do que a IA assume primeiro e quanto volta', 'Prazo e investimento na mesa'],
    agentes: ['Quais agentes resolvem primeiro onde o dinheiro escapa', 'Ligados ao seu WhatsApp e aos sistemas que você já usa', 'Prazo e retorno esperado de cada um'],
    individual: ['Plano semana a semana, feito para o seu caso', 'Eu reviso o que você construir', 'Você sai da call com o próximo passo, feche ou não'],
    'individual-6m': ['Plano semana a semana, feito para o seu caso', 'Eu reviso o que você construir, por 6 meses', 'Você sai da call com o próximo passo, feche ou não'],
    'implantacao-6m': ['Raio-X ao vivo, com os números da sua operação', 'O mapa das frentes, mês a mês, e quanto cada uma volta', 'Prazo e investimento na mesa'],
    'mentoria-grupo': ['6 meses de grupo comigo e com a equipe', 'A comunidade inteira liberada: skills, guias e aulas', 'Resposta em até 1 dia útil'],
    projetoBC: ['Escopo do sistema que você quer construir', 'Prazo e como ele começa a dar dinheiro', 'Projeto feito por mim e pela minha equipe'],
    gesthor: ['Caixa, estoque, Pix e nota fiscal nos 27 estados', 'O Sócio de IA avisando onde o dinheiro escapa', 'Vende até sem internet'],
    'claude-code': ['Instalação em 5 minutos', 'A fórmula do pedido que a IA acerta de primeira', 'Do primeiro sistema até publicar de verdade'],
    'mentoria-whatsapp': ['Grupo comigo e com a equipe, por 3 meses', 'A comunidade liberada enquanto durar a mentoria', 'Resposta em até 1 dia útil'],
    'atendimento-omnicanal-ia': ['IA atendendo no WhatsApp, Instagram e Messenger', 'Regras do negócio em português e gente assumindo quando precisa', 'Os cuidados para o número não ser bloqueado'],
    'pack-agentes': ['Atendente, vendedor, financeiro, contratos, recrutador e mais quatro', 'Instruções prontas para colar no Claude, ChatGPT ou Gemini', 'Acesso na hora, no e-mail'],
    'kit-agentes': ['Atendente de WhatsApp, vendedor de follow-up e criador de conteúdo', 'Texto pronto: você só troca o que está entre colchetes'],
    'automacao-de-navegador-ia': ['Passo a passo para a IA usar site e sistema', 'Funciona no sistema que a empresa já tem'],
    'producao-de-midia-ia': ['Imagem, vídeo e voz com IA', 'O passo a passo que eu uso'],
    caixai: ['Código-fonte com IA e com a sua marca', 'Instalação no seu servidor', 'O passo a passo para vender para a primeira loja'],
    'software-house': ['Código dos sistemas com a sua marca', 'Mentoria comigo para montar a oferta', 'Os primeiros contatos para abordar']
  }
  function prontosHtml() {
    var l = RX.prontos(R, precos())
    if (!l.length) return ''
    return '<details class="card prontos"><summary>Prefere fazer sozinho? ' + l.length + ' prontos para o seu caso</summary><div class="pr-l">' + l.map(function (s) {
      var x = LOJA[s]
      return '<a class="pr" href="/loja/' + s + '/?utm_source=raiox&amp;utm_medium=resultado" data-s="' + s + '"><img src="' + x.i + '" alt="" loading="lazy" width="120" height="80">' +
        '<span><b>' + esc(x.n) + '</b><small>' + esc(x.c) + '</small><em>' + brl(x.v) + '</em></span></a>' }).join('') + '</div></details>'
  }
  // segunda opção: uma só, com botão direto para o checkout
  function planoBHtml() {
    var k = RX.planoB(R), b = montaOferta(k), x = LOJA[k.indexOf('gesthor') === 0 ? 'gesthor-essencial' : k] || (k === 'mentoria-whatsapp' ? { i: '/lucas/img/lucas-rosto.webp' } : {})
    return '<div class="card plano-b"><h3>' + (oferta.call ? 'Quer começar hoje, sem esperar a call?' : 'Prefere outro caminho?') + '</h3><div class="pb">' + (x.i ? '<img src="' + x.i + '" alt="" width="120" height="80">' : '') +
      '<div><b>' + esc(b.gesthor ? 'Gesthor ' + PLANOS[k][0] : x.n || b.h) + '</b><p>' + esc(POR_QUE[k] || (b.gesthor ? 'Caixa, estoque, nota e a IA avisando onde o dinheiro escapa.' : x.c || b.p)) + '</p></div></div>' +
      '<a class="btn sec" id="plano-b" data-s="' + k + '" href="' + linkCheckout(b.slug, k) + '">' + (b.gesthor ? '3 dias grátis, depois ' + reais(b.valor) + '/mês' : 'Quero este por ' + b.preco) + '</a></div>'
  }

  function captura() {
    var nomeTit = R.perfil === 'C' || R.objetivo === 'fora' ? 'Seu Raio-X está pronto' : 'Seu Raio-X está pronto'
    mostra('<div class="meta"><span>Último passo</span>' + seloHtml() + '</div>' +
      '<div class="borrado"><div class="dentro">' + numeroHtml(true).replace('R$ 0', brl(numero.v)) + '<div class="card" style="margin-top:12px"><h3>O que eu faria no seu lugar</h3><div class="lista"><div>' + passosIA.map(esc).join('</div><div>') + '</div></div></div></div></div>' +
      '<h2 class="q" style="margin-top:0">' + nomeTit + '. Para onde eu mando?</h2>' +
      '<form id="cap" novalidate><div class="campo"><label for="c-nome">Seu nome</label><input id="c-nome" autocomplete="name" maxlength="80" required></div>' +
      '<div class="campo"><label for="c-zap">Seu WhatsApp com DDD</label><input id="c-zap" inputmode="tel" autocomplete="tel" placeholder="(62) 99999-9999" required><small>Mando o resultado e o seu guia grátis. Sem spam: quem fala com você sou eu.</small></div>' +
      '<div id="c-erro"></div><button class="btn ouro" id="c-ok">Ver meu resultado</button></form>' +
      '<p class="priv">Seus dados ficam com a Rangel Tech e não vão para mais ninguém. <a href="/privacidade/" target="_blank" rel="noopener">Privacidade</a></p>')
    if (CONHECIDO && CONHECIDO.primeiro_nome && !$('#c-nome').value) $('#c-nome').value = CONHECIDO.primeiro_nome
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
  // leva para o checkout o que oferecer depois da compra (upsell, downsell e recorrência), escolhido pelas respostas
  function linkCheckout(slug, k) {
    var p = new URLSearchParams({ w: lead.whatsapp, nome: lead.nome, utm_source: 'raiox', utm_content: R.perfil + '-' + oferta.k, pos: RX.pos(R, k, precos()).join(',') }), rec = RX.rec(R, k)
    if (rec) p.set('rec', rec)
    return '/checkout/' + slug + '/?' + p.toString()
  }

  var vigia = null
  function resultado() {
    var o = oferta, pdf = pdfDe(), extra = !o.call && RX.callExtra(R)
    rt('RaioXResultado', { oferta: o.k, ramo: R.perfil, valor: numero.v })
    if (o.call) volta.guarda()
    var corpo
    if (o.call) {
      corpo = '<div class="preco"><s>R$ 997</s><strong>R$ 0</strong><span>call de 30 min · só até ' + dataFim() + '</span></div><p class="vagas-l"><i></i><span class="vagas">' + txVagas() + '</span></p>' +
        '<div class="acoes"><button class="btn ouro" type="button" id="agendar">Escolher meu horário grátis</button></div><p class="inv">' + esc(o.inv) + '</p>'
    } else {
      corpo = '<div class="preco">' + (o.de ? '<s>' + o.de + '</s>' : '') + '<strong>' + o.preco + '</strong><span>' + o.unid + '</span></div>' +
        '<div class="acoes"><a class="btn ouro" id="comprar" href="' + linkCheckout(o.slug, o.k) + '">' + o.cta + '</a>' +
        (extra ? '<button class="btn sec" type="button" id="agendar">Falar comigo antes, 30 min grátis</button>' : '') + '</div>' +
        '<div class="garantia"><span>Garantia de 7 dias</span><span>' + (o.gesthor ? 'Cancele quando quiser' : 'Pix ou cartão') + '</span></div>'
    }
    var provas = provasDaOferta(o).map(provaHtml).join(''), inc = INCLUI[o.gesthor ? 'gesthor' : o.k]
    mostra('<div class="faixa"><span>' + (o.call ? 'Raio-X grátis só até ' + dataFim() : 'Condição do Raio-X vale até ' + dataFim()) + '</span><b class="cont">--</b></div>' +
      '<div class="res"><div>' + seloHtml() + numeroHtml() + '</div>' + (numero.tipo === 'meta' ? metaHtml() : perdaHtml()) +
      '<div class="card oferta"><div class="of-tipo">' + esc(o.tipo) + '</div><h2>' + esc(o.h) + '</h2><p>' + esc(o.p) + '</p>' +
      (inc ? '<ul class="inclui">' + inc.map(function (x) { return '<li>' + esc(x) + '</li>' }).join('') + '</ul>' : '') + corpo + '</div>' +
      '<div class="card"><h3>O que eu faria no seu lugar</h3><div class="lista"><div>' + passosIA.map(esc).join('</div><div>') + '</div></div></div>' +
      '<div class="provas-of"><span>O que eu já fiz</span><div>' + provas + '</div></div>' +
      planoBHtml() + prontosHtml() +
      '<a class="pdf" href="' + pdf.url + '" target="_blank" rel="noopener" id="pdf"><span class="cap"></span><span><b>Presente: ' + esc(pdf.t) + '</b>Guia prático com exemplos reais, liberado para você</span></a>' +
      '<p class="apoio">Ficou com dúvida? <a href="' + zapLink() + '" target="_blank" rel="noopener" id="zap">Fala comigo no WhatsApp</a></p></div>' +
      '<div class="compra-fixa" id="fixa" hidden><span><small>' + esc(o.call ? 'Call de 30 min comigo' : o.gesthor ? 'Gesthor' : o.tipo) + '</small><b>' + (o.call ? 'Grátis' : o.preco) + '</b></span><button class="btn ouro" type="button">' + esc(o.call ? 'Escolher horário' : o.cta) + '</button></div>')
    if (o.call || extra) buscaAgenda().catch(function () {})
    tic(); tickHoje()
    var alvo = numero.v, el = $('#num'), ini = performance.now()
    ;(function f(t) { var k = Math.min(1, (t - ini) / 1600), e = 1 - Math.pow(1 - k, 3); el.textContent = numTx(alvo * e); if (k < 1) requestAnimationFrame(f) })(ini)
    setTimeout(function () { el.textContent = numTx(alvo) }, 1700) // aba em segundo plano não roda requestAnimationFrame
    $('#pdf').onclick = function () { rt('RaioXPdf', { ramo: R.perfil }) }
    ;[].slice.call(document.querySelectorAll('.prontos .pr')).forEach(function (a) { a.onclick = function () { rt('RaioXPronto', { oferta: o.k, produto: a.getAttribute('data-s') }) } })
    $('#zap').onclick = function () { rt('Contact', { oferta: o.k }, { servidor: true }) }
    $('#plano-b').onclick = function () { rt('RaioXPlanoB', { oferta: o.k, produto: this.getAttribute('data-s') }) }
    var ag = $('#agendar'), comprar = $('#comprar'), alvoB = comprar || ag, fixa = $('#fixa')
    if (ag) ag.onclick = agenda
    if (comprar) comprar.onclick = function () { rt('RaioXOferta', { oferta: o.k }) }
    // o botão acompanha a rolagem: aparece quando o principal sai da tela
    fixa.querySelector('button').onclick = function () { alvoB.click() }
    if (vigia) vigia.disconnect()
    if (window.IntersectionObserver) { vigia = new IntersectionObserver(function (e) { fixa.hidden = e[0].isIntersecting }); vigia.observe(alvoB) }
  }

  // ------------------------------------------------------------------ agenda dentro do chat (API, sem sair do site)
  var dias = null, diaSel = 0, horaSel = null
  function agenda() {
    rt('RaioXAgenda', { oferta: oferta.k })
    mostra('<div class="meta"><span>Marcar o seu Raio-X</span>' + seloHtml() + '</div>' +
      '<div class="fala" style="margin:14px 0"><div class="av p"></div><div class="bal">Escolhe o melhor horário. São 30 minutos por vídeo, comigo.</div></div><p class="vagas-l"><i></i><span class="vagas">' + txVagas() + '</span></p>' +
      '<div id="ag"><p class="carregando">Buscando os horários livres...</p></div>' +
      '<p class="mini" style="margin-top:14px"><a href="#" id="volta-res">voltar ao resultado</a></p>')
    $('#volta-res').onclick = function (e) { e.preventDefault(); resultado() }
    var pr = buscaAgenda()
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
      post('/api/raiox/agendar', { nome: lead.nome, whatsapp: lead.whatsapp, email: email, inicio: horaSel, respostas: Object.assign({}, R), rotulos: ROT, oferta: oferta.k + ' · ' + oferta.h, sessao: sessao, event_id: ev, url: location.href, fbp: rt.cookie ? rt.cookie('_fbp') : '', fbc: rt.cookie ? rt.cookie('_fbc') : '', origem: origem }, 20000)
        .then(function (j) { marcado(j) })
        .catch(function (er) {
          if (er.status === 409) { dias = null; agendaPronta = null; $('#ag-erro').innerHTML = '<div class="erro">' + esc(er.message) + ' Escolhe outro, por favor.</div>'; setTimeout(agenda, 1800); return }
          b.disabled = false; b.textContent = 'Tentar de novo'
          $('#ag-erro').innerHTML = '<div class="erro">' + esc(er.message && er.message !== 'erro' ? er.message : 'Não consegui marcar agora.') + '</div><a class="btn zap" href="' + zapLink() + '" target="_blank" rel="noopener">Marcar pelo WhatsApp</a>'
        })
    }
  }
  function marcado(j) {
    var pdf = pdfDe()
    volta.marcou(); agendaPronta = null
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
  if (IG) {
    // quem veio pelo Instagram: pergunta ao servidor so o primeiro nome e o @ (no maximo 1,5 s; falhou, abre normal)
    var feito = false, abre = function () { if (!feito) { feito = true; abertura() } }
    setTimeout(abre, 1500)
    fetch('/api/raiox/conhecido?ig=' + encodeURIComponent(IG)).then(function (r) { return r.ok ? r.json() : null })
      .then(function (j) { if (j && !feito) CONHECIDO = j; abre() }).catch(abre)
  } else abertura()
  window.__raiox = { get R() { return R }, set R(v) { R = v }, regras: RX, precos: precos, provas: PROVAS, provasDe: provasDaOferta, monta: montaOferta, get oferta() { return oferta } } // para o teste por CDP
})()
