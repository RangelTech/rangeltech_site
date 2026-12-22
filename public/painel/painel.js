/* Painel do funil (spec 116). Só fala com /api/painel/*; todo texto que vem de lead passa por h() antes de virar HTML. */
(function () {
  'use strict'
  var $ = function (s, el) { return (el || document).querySelector(s) }
  var $$ = function (s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)) }
  var S = { dias: 7, aba: 'hoje', filtro: 'todos', q: '', rot: null, zapTimer: 0, conv: '' }
  var PERFIL = { A: 'Dono ou gestor', B: 'Trabalha numa empresa', C: 'Quer ganhar dinheiro com IA' }
  var CHAVE = { investeA: 'investe', investeBC: 'investe', doresB: 'dores' }
  var NOMES_ABAS = { hoje: 'Hoje', funil: 'Funil', pessoas: 'Pessoas', vendas: 'Vendas', agenda: 'Agenda', metricas: 'Métricas', zap: 'WhatsApp', produtos: 'Produtos' }

  function h(v) {
    return String(v == null ? '' : v).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c] })
  }
  function brl(v) { return (Number(v) || 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: Number(v) % 1 ? 2 : 0 }) }
  function num(v) { return (Number(v) || 0).toLocaleString('pt-BR') }
  function pct(a, b) { return b ? Math.round(a * 100 / b) + '%' : '—' }
  function data(v, so) {
    if (!v) return ''
    var d = new Date(v)
    if (isNaN(d)) return h(v)
    var o = so === 'dia' ? { day: '2-digit', month: '2-digit' } : so === 'hora' ? { hour: '2-digit', minute: '2-digit' } : { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }
    return d.toLocaleString('pt-BR', Object.assign({ timeZone: 'America/Sao_Paulo' }, o))
  }
  function quando(v) {
    var d = new Date(v), s = (Date.now() - d) / 1000
    if (isNaN(d)) return ''
    if (s < 60) return 'agora'
    if (s < 3600) return Math.floor(s / 60) + ' min'
    if (s < 86400) return Math.floor(s / 3600) + ' h'
    return Math.floor(s / 86400) + ' d'
  }
  function telFmt(t) {
    var d = String(t || '').replace(/\D/g, '')
    if (d.length >= 12 && d.indexOf('55') === 0) d = d.slice(2)
    if (d.length === 11) return '(' + d.slice(0, 2) + ') ' + d.slice(2, 7) + '-' + d.slice(7)
    if (d.length === 10) return '(' + d.slice(0, 2) + ') ' + d.slice(2, 6) + '-' + d.slice(6)
    return t || ''
  }
  function toast(t) {
    var el = document.createElement('div'); el.className = 'toast'; el.textContent = t
    document.body.appendChild(el); setTimeout(function () { el.remove() }, 3200)
  }

  // ---------------------------------------------------------------- API
  function api(caminho, corpo) {
    var o = { credentials: 'same-origin', headers: {} }
    if (corpo !== undefined) { o.method = 'POST'; o.headers['x-painel'] = '1'; o.headers['content-type'] = 'application/json'; o.body = JSON.stringify(corpo) }
    return fetch('/api/painel/' + caminho, o).then(function (r) {
      if (r.status === 401 && caminho !== 'entrar') { mostrarEntrar(); throw new Error('sessao') }
      return r.json().catch(function () { return {} }).then(function (j) {
        if (!r.ok) { var e = new Error(j.detail || ('Erro ' + r.status)); e.status = r.status; throw e }
        return j
      })
    })
  }

  // ---------------------------------------------------------------- entrar
  function mostrarEntrar() {
    clearInterval(S.zapTimer)
    $('#app').hidden = true; $('#gaveta').hidden = true; $('#entrar').hidden = false
    setTimeout(function () { $('#senha').focus() }, 50)
  }
  function mostrarApp() {
    $('#entrar').hidden = true; $('#app').hidden = false; abrir(S.aba)
    if (S.aba !== 'zap') api('zap').then(function (z) { pontoZap(z.estado) }).catch(function () {})
  }
  $('#f-entrar').addEventListener('submit', function (e) {
    e.preventDefault()
    var b = $('#f-entrar button'), er = $('#erro-entrar')
    b.disabled = true; er.textContent = ''
    api('entrar', { senha: $('#senha').value }).then(function () { $('#senha').value = ''; mostrarApp() })
      .catch(function (x) { er.textContent = x.status === 429 ? 'Muitas tentativas. Espere 15 minutos.' : x.status === 401 ? 'Senha incorreta.' : x.message })
      .then(function () { b.disabled = false })
  })
  $('#sair').addEventListener('click', function () { api('sair', {}).catch(function () {}).then(mostrarEntrar) })

  // ---------------------------------------------------------------- navegação
  $$('#abas button').forEach(function (b) { b.addEventListener('click', function () { abrir(b.dataset.aba) }) })
  $$('.periodo button').forEach(function (b) {
    b.addEventListener('click', function () {
      $$('.periodo button').forEach(function (x) { x.classList.toggle('on', x === b) })
      S.dias = Number(b.dataset.dias); abrir(S.aba)
    })
  })
  function abrir(aba) {
    S.aba = aba
    clearInterval(S.zapTimer)
    $$('#abas button').forEach(function (b) { b.classList.toggle('on', b.dataset.aba === aba) })
    history.replaceState(null, '', '#' + aba)
    document.title = NOMES_ABAS[aba] + ' · Painel do funil'
    var t = $('#tela'); t.innerHTML = '<div class="carregando">Carregando…</div>'
    var f = { hoje: telaHoje, funil: telaFunil, pessoas: telaPessoas, vendas: telaVendas, agenda: telaAgenda, metricas: telaMetricas, zap: telaZap, produtos: telaProdutos }[aba]
    Promise.resolve().then(f).catch(function (e) {
      if (e.message !== 'sessao' && S.aba === aba) t.innerHTML = '<div class="aviso ruim">' + h(e.message) + '</div>'
    })
  }

  // ---------------------------------------------------------------- respostas do Raio-X
  function rot() { return S.rot || { rotulos: {}, valores: { perguntas: {}, valores: {} } } }
  function pergunta(k) { var r = rot(); return (r.valores.perguntas || {})[k] || r.rotulos[k] || k }
  function valor(k, v) {
    if (k === 'perfil') return PERFIL[v] || v
    var m = ((rot().valores.valores || {})[k === 'quem' ? 'perfil' : k]) || {}
    if (Array.isArray(v)) return v.map(function (x) { return m[x] || x }).join(', ')
    return m[v] || v
  }
  function seq(R) {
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
  function chaveDe(id) { return CHAVE[id] || id }
  function ondeParou(x) {
    var R = x.respostas || {}
    if (x.concluiu || x.passo === 99) return { fim: true, texto: x.whatsapp ? 'Viu o resultado' : 'Parou no contato, antes do resultado', n: 7, total: 7 }
    var s = seq(R), feitas = 0, prox = null
    for (var i = 0; i < s.length; i++) {
      var v = R[chaveDe(s[i])]
      if (v != null && !(Array.isArray(v) && !v.length)) feitas++
      else if (!prox) prox = s[i]
    }
    if (!prox) return { fim: false, texto: 'Respondeu tudo', n: s.length, total: s.length }
    return { fim: false, texto: 'Parou em: ' + pergunta(chaveDe(prox)), n: feitas, total: s.length }
  }
  function passosHtml(x) {
    var p = ondeParou(x), out = '<span class="passos" title="' + h(p.texto) + '">'
    for (var i = 0; i < 7; i++) out += '<i class="' + (p.fim ? 'fim' : i < p.n ? 'on' : '') + '"></i>'
    return out + '</span>'
  }
  function respostasHtml(R) {
    R = R || {}
    var linhas = Object.keys(R).filter(function (k) { return R[k] != null && R[k] !== '' && ['quem'].indexOf(k) < 0 })
    var ordem = seq(R).map(chaveDe)
    linhas.sort(function (a, b) { var ia = ordem.indexOf(a), ib = ordem.indexOf(b); return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib) })
    if (!linhas.length) return '<p class="vazio">Sem respostas.</p>'
    return '<dl class="resp">' + linhas.map(function (k) {
      var v = k === 'perfil' && R.quem ? valor('quem', R.quem) : valor(k, R[k])
      return '<dt>' + h(pergunta(k)) + '</dt><dd>' + h(typeof v === 'object' ? JSON.stringify(v) : v) + '</dd>'
    }).join('') + '</dl>'
  }
  function origemTxt(o) {
    o = o || {}
    var src = o.utm_source || (o.ref ? (String(o.ref).match(/:\/\/(?:www\.|m\.|l\.)?([^/]+)/) || [])[1] : '') || 'direto'
    var p = [src]
    if (o.utm_campaign) p.push(o.utm_campaign)
    if (o.utm_content) p.push(o.utm_content)
    if (o.aparelho) p.push(o.aparelho)
    return p.join(' · ')
  }

  // ---------------------------------------------------------------- Hoje
  function telaHoje() {
    return api('resumo?dias=' + S.dias).then(function (r) {
      if (S.aba !== 'hoje') return
      var hj = r.hoje, f = r.funil, v = r.visitas
      var calls = hj.calls || []
      $('#tela').innerHTML =
        '<div class="kpis">' +
        kpi('Visitas no diagnóstico', v ? num(v.diagnostico) : '—', v ? num(v.pessoas) + ' pessoas no site' : 'Umami sem credencial', '', 'metricas') +
        kpi('Começaram o Raio-X', num(f.comecou), pct(f.resultado, f.comecou) + ' terminaram as perguntas', '', 'funil') +
        kpi('Deixaram contato', num(f.contato), num(hj.contatos_24h) + ' nas últimas 24 h', 'ouro', 'pessoas') +
        kpi('Pararam no meio (24 h)', num(hj.parou_24h), 'para chamar no WhatsApp', '', 'pessoas:parou') +
        kpi('Calls marcadas', num(f.agendou), calls.length + ' nos próximos 7 dias', '', 'agenda') +
        kpi('Vendas', num(f.comprou), brl(f.faturado), 'verde', 'vendas') +
        kpi('Vendas hoje', num(hj.vendas_hoje.n), brl(hj.vendas_hoje.total), 'verde', 'vendas') +
        kpi('Mensagens recebidas (24 h)', num(hj.msgs_novas), 'no WhatsApp do painel', '', 'zap') +
        '</div>' +
        '<section class="bloco"><header><h2>Próximas calls</h2><span class="sub">Hoje até 7 dias</span></header>' +
        (calls.length ? '<div class="tab-wrap"><table><thead><tr><th>Quando</th><th>Quem</th><th>WhatsApp</th><th>Meet</th></tr></thead><tbody>' +
          calls.map(function (c) {
            return '<tr><td>' + data(c.inicio) + '</td><td>' + h(c.nome) + '<div class="sub">' + h(c.email || '') + '</div></td><td>' + linkZap(c.whatsapp) + '</td><td>' + (c.meet ? '<a href="' + h(c.meet) + '" target="_blank" rel="noopener">abrir</a>' : '') + '</td></tr>'
          }).join('') + '</tbody></table></div>' : '<p class="vazio">Nenhuma call marcada.</p>') + '</section>' +
        '<section class="bloco"><header><h2>Funil do período</h2><span class="sub">' + periodoTxt() + '</span></header>' + funilHtml(f, v) + '</section>'
      ligarKpis()
    })
  }
  function kpi(rot, val, sub, cls, destino) {
    return '<div class="kpi ' + (cls || '') + (destino ? ' clica' : '') + '"' + (destino ? ' data-ir="' + destino + '"' : '') + '><span>' + h(rot) + '</span><b>' + val + '</b><small>' + h(sub) + '</small></div>'
  }
  function ligarKpis() {
    $$('.kpi[data-ir]').forEach(function (k) {
      k.addEventListener('click', function () {
        var p = k.dataset.ir.split(':')
        if (p[1]) S.filtro = p[1]
        abrir(p[0])
      })
    })
  }
  function periodoTxt() { return S.dias === 1 ? 'últimas 24 h' : 'últimos ' + S.dias + ' dias' }
  function linkZap(t) {
    var d = String(t || '').replace(/\D/g, '')
    if (!d) return ''
    return '<a href="#" data-zap="' + h(d) + '">' + h(telFmt(t)) + '</a>'
  }
  function funilHtml(f, v) {
    var base = Math.max(f.comecou, 1)
    var etapas = []
    if (v) etapas.push(['Visitaram o diagnóstico', v.diagnostico, 'a'])
    etapas.push(['Começaram', f.comecou], ['1ª pergunta', f.p1], ['2ª pergunta', f.p2], ['3ª pergunta', f.p3], ['4ª pergunta', f.p4], ['5ª pergunta', f.p5],
      ['6ª pergunta', f.p6], ['7ª pergunta', f.p7], ['Terminaram as perguntas', f.resultado], ['Deixaram contato e viram o resultado', f.contato], ['Marcaram call', f.agendou, 'a'], ['Compraram', f.comprou, 'v'])
    var topo = Math.max.apply(null, etapas.map(function (e) { return e[1] || 0 }).concat([1]))
    var ant = null
    return '<div class="funil">' + etapas.map(function (e) {
      var n = e[1] || 0, perda = ant != null && ant > n ? '−' + (ant - n) : ''
      ant = e[2] === 'a' && e[0].indexOf('Visit') === 0 ? null : n
      return '<div class="f-lin"><div class="f-rot">' + h(e[0]) + '</div><div class="f-barra"><i class="' + (e[2] || '') + '" style="width:' + (n * 100 / topo) + '%"></i></div>' +
        '<div class="f-num">' + num(n) + (e[0].indexOf('Visit') === 0 ? '' : '<small>' + pct(n, base) + '</small>') + (perda ? '<span class="f-perda">' + perda + '</span>' : '') + '</div></div>'
    }).join('') + '</div>'
  }

  // ---------------------------------------------------------------- Funil
  function telaFunil() {
    return api('resumo?dias=' + S.dias).then(function (r) {
      if (S.aba !== 'funil') return
      var f = r.funil
      $('#tela').innerHTML =
        '<section class="bloco"><header><h2>Quantos passaram em cada parte <small>' + periodoTxt() + '</small></h2><span class="sub">% sobre quem começou o Raio-X</span></header>' + funilHtml(f, r.visitas) + '</section>' +
        '<div class="grade2">' +
        tabela('De onde vieram', ['Origem', 'Sessões', 'Terminaram', 'Contato'], r.origens.map(function (o) { return [h(o.origem), num(o.sessoes), num(o.resultado), num(o.contato)] }), [0, 1, 1, 1]) +
        tabela('Perfil', ['Perfil', 'Sessões', 'Terminaram'], r.perfis.map(function (o) { return [h(PERFIL[o.perfil] || o.perfil), num(o.n), num(o.resultado)] }), [0, 1, 1]) +
        '</div><div class="grade2">' +
        tabela('Campanhas (UTM)', ['Campanha', 'Anúncio', 'Sessões', 'Terminaram'], r.campanhas.map(function (o) { return [h(o.campanha), h(o.anuncio), num(o.sessoes), num(o.resultado)] }), [0, 0, 1, 1]) +
        tabela('Aparelho', ['Aparelho', 'Sessões'], r.aparelhos.map(function (o) { return [h(o.aparelho), num(o.n)] }), [0, 1]) +
        '</div>' +
        '<section class="bloco"><header><h2>Rastreamento ligado</h2></header><p class="sub" style="font-size:14px;color:var(--tx2)">Cada resposta do Raio-X grava o passo no banco (por isso o funil acima mostra onde cada pessoa parou). Umami conta visitas, cliques e eventos; Meta Pixel e API de Conversões recebem RaioXPasso, Lead, Schedule, InitiateCheckout e Purchase. UTMs e fbclid ficam salvos na sessão.</p></section>'
    })
  }
  function tabela(titulo, cab, linhas, nums) {
    return '<section class="bloco"><header><h2>' + h(titulo) + '</h2></header>' + (linhas.length ? '<div class="tab-wrap"><table><thead><tr>' +
      cab.map(function (c, i) { return '<th' + (nums[i] ? ' class="n"' : '') + '>' + h(c) + '</th>' }).join('') + '</tr></thead><tbody>' +
      linhas.map(function (l) { return '<tr>' + l.map(function (c, i) { return '<td' + (nums[i] ? ' class="n"' : '') + '>' + c + '</td>' }).join('') + '</tr>' }).join('') +
      '</tbody></table></div>' : '<p class="vazio">Nada no período.</p>') + '</section>'
  }

  // ---------------------------------------------------------------- Pessoas
  var pessoasCache = []
  function telaPessoas() {
    var filtros = [['todos', 'Todos com contato'], ['parou', 'Pararam (sem call, sem compra)'], ['agendou', 'Marcaram call'], ['comprou', 'Compraram'], ['anonimos', 'Sem contato']]
    $('#tela').innerHTML = '<div class="filtros">' + filtros.map(function (f) { return '<button class="chip' + (S.filtro === f[0] ? ' on' : '') + '" data-f="' + f[0] + '">' + f[1] + '</button>' }).join('') +
      '<input type="search" id="busca" placeholder="Buscar nome, e-mail ou telefone" value="' + h(S.q) + '"></div><div id="lista" class="lista"><div class="carregando">Carregando…</div></div>'
    $$('.chip[data-f]').forEach(function (b) { b.addEventListener('click', function () { S.filtro = b.dataset.f; telaPessoas() }) })
    var t = 0
    $('#busca').addEventListener('input', function (e) { clearTimeout(t); t = setTimeout(function () { S.q = e.target.value; carregarPessoas() }, 300) })
    return carregarPessoas()
  }
  function carregarPessoas() {
    return api('pessoas?dias=' + S.dias + '&filtro=' + S.filtro + '&q=' + encodeURIComponent(S.q)).then(function (r) {
      S.rot = { rotulos: r.rotulos || {}, valores: r.valores || {} }
      var el = $('#lista')
      if (!el || S.aba !== 'pessoas') return
      pessoasCache = r.pessoas || []
      if (!pessoasCache.length) { el.innerHTML = '<p class="vazio">Ninguém neste filtro em ' + periodoTxt() + '.</p>'; return }
      el.innerHTML = '<p class="sub">' + num(pessoasCache.length) + ' ' + (pessoasCache.length === 1 ? 'pessoa' : 'pessoas') + ' · ' + periodoTxt() + '</p>' +
        pessoasCache.map(function (x, i) {
          var anon = S.filtro === 'anonimos', p = ondeParou(x), tags = []
          if (x.comprou) tags.push('<span class="tag verde">comprou</span>')
          if (x.agendou) tags.push('<span class="tag azul">call</span>')
          if (!anon && x.parou) tags.push('<span class="tag ' + (p.fim ? 'ouro' : 'verm') + '">' + (p.fim ? 'viu resultado' : 'parou') + '</span>')
          if (x.msgs) tags.push('<span class="tag">' + x.msgs + ' msg</span>')
          var R = x.respostas || {}
          return '<div class="pessoa" data-i="' + i + '"><div><div class="nm">' + (anon ? 'Anônimo · ' + h(PERFIL[x.perfil] || 'sem perfil') : h(x.nome || '(sem nome)')) + '</div><div class="ct">' +
            (anon ? h(origemTxt(x.origem)) : h(telFmt(x.whatsapp)) + (x.email ? ' · ' + h(x.email) : '')) + '</div></div>' +
            '<div class="meio"><div>' + passosHtml(x) + ' ' + h(p.texto) + '</div><div class="sub">' + h(valor('fatura', R.fatura || R.fatura_empresa || '') || valor('investe', R.investe || '')) + ' · ' + quando(x.atualizado || x.criado) + '</div></div>' +
            '<div class="tags">' + tags.join('') + '</div></div>'
        }).join('')
      $$('.pessoa', el).forEach(function (d) { d.addEventListener('click', function () { abrirPessoa(pessoasCache[Number(d.dataset.i)]) }) })
    })
  }
  var MODELOS = [
    ['Parou no Raio-X', 'Oi, {nome}! Aqui é o Lucas, da Rangel Tech. Vi que você começou o Raio-X de IA e parou no meio. Ficou alguma dúvida? Se quiser, te mostro o resultado por aqui mesmo.'],
    ['Viu o resultado', 'Oi, {nome}! Lucas aqui, da Rangel Tech. Vi seu Raio-X de IA. Quer que eu te explique em 15 minutos o que eu faria primeiro no seu caso?'],
    ['Pós-compra', 'Oi, {nome}! Lucas aqui. Obrigado pela compra! O acesso está em user.rangeltech.net. Qualquer dúvida, me chama por aqui.'],
    ['Lembrete da call', 'Oi, {nome}! Lucas aqui. Passando para lembrar da nossa call. Te espero no link do convite.']
  ]
  function abrirPessoa(x) {
    var R = x.respostas || {}, p = ondeParou(x), anon = !x.whatsapp
    var html = '<div class="g-cab"><h3 id="g-titulo">' + (anon ? 'Anônimo' : h(x.nome || '(sem nome)')) + '</h3><p>' + (anon ? '' : h(telFmt(x.whatsapp)) + (x.email ? ' · ' + h(x.email) : '')) + '</p>' +
      '<p>' + passosHtml(x) + ' ' + h(p.texto) + '</p></div>' +
      '<div class="g-sec"><h4>Respostas do Raio-X</h4>' + respostasHtml(R) + '</div>' +
      '<div class="g-sec"><h4>Origem</h4><p>' + h(origemTxt(x.origem)) + '</p><p class="sub">Começou ' + data(x.criado) + (x.oferta || x.oferta_sessao ? ' · oferta mostrada: ' + h(x.oferta || x.oferta_sessao) : '') + '</p></div>'
    if (x.calls && x.calls.length) html += '<div class="g-sec"><h4>Calls</h4>' + x.calls.map(function (c) { return '<p>' + data(c.inicio) + (c.meet ? ' · <a href="' + h(c.meet) + '" target="_blank" rel="noopener">Meet</a>' : '') + '</p>' }).join('') + '</div>'
    if (x.compras && x.compras.length) html += '<div class="g-sec"><h4>Compras</h4>' + x.compras.map(function (c) { return '<p>' + data(c.criado) + ' · ' + h(c.slug) + ' · <b>' + brl(c.valor) + '</b></p>' }).join('') + '</div>'
    if (x.regua && x.regua.length) html += '<div class="g-sec"><h4>Régua automática (e-mail)</h4><p>' + x.regua.map(h).join(', ') + '</p></div>'
    if (x.nota) html += '<div class="g-sec"><h4>Nota</h4><p>' + h(x.nota) + '</p></div>'
    if (!anon) html += blocoEnvio(x.whatsapp, x.nome)
    gaveta(html)
    if (!anon) ligarEnvio(x.whatsapp, x.nome)
  }
  function blocoEnvio(tel, nome) {
    return '<div class="g-sec"><h4>WhatsApp</h4><div class="conversa" id="g-conv"><p class="vazio">Carregando conversa…</p></div>' +
      '<div class="modelos">' + MODELOS.map(function (m, i) { return '<button class="chip" data-m="' + i + '">' + h(m[0]) + '</button>' }).join('') + '</div>' +
      '<div class="envio"><textarea id="g-texto" placeholder="Mensagem"></textarea><div class="linha"><span>Sai do WhatsApp corporativo conectado na aba WhatsApp.</span>' +
      '<div style="display:flex;gap:8px"><a class="btn sec pq" target="_blank" rel="noopener" href="https://wa.me/' + h(waNum(tel)) + '">Abrir no app</a><button class="btn zap pq" id="g-enviar">Enviar</button></div></div></div></div>'
  }
  function waNum(t) { var d = String(t || '').replace(/\D/g, ''); return d.length === 10 || d.length === 11 ? '55' + d : d }
  function primeiroNome(n) { return String(n || '').trim().split(/\s+/)[0] || '' }
  function ligarEnvio(tel, nome) {
    $$('[data-m]').forEach(function (b) { b.addEventListener('click', function () { $('#g-texto').value = MODELOS[Number(b.dataset.m)][1].replace('{nome}', primeiroNome(nome)); $('#g-texto').focus() }) })
    var chave = 'p' + Date.now() + Math.random().toString(36).slice(2, 8)
    $('#g-enviar').addEventListener('click', function () {
      var t = $('#g-texto').value.trim(), b = $('#g-enviar')
      if (!t) return
      b.disabled = true
      api('zap/enviar', { telefone: tel, texto: t, nome: nome || '', chave: chave }).then(function () {
        toast('Mensagem enviada'); $('#g-texto').value = ''; chave = 'p' + Date.now() + Math.random().toString(36).slice(2, 8); carregarConversa(tel, '#g-conv')
      }).catch(function (e) { toast(e.message) }).then(function () { b.disabled = false })
    })
    carregarConversa(tel, '#g-conv')
  }
  function carregarConversa(tel, alvo) {
    return api('zap/conversas?tel=' + encodeURIComponent(waNum(tel))).then(function (r) {
      var el = $(alvo); if (!el) return
      var m = r.mensagens || []
      el.innerHTML = m.length ? m.map(function (x) { return '<div class="msg ' + (x.direcao === 'out' ? 'out' : 'in') + '">' + h(x.texto) + '<small>' + data(x.criado) + '</small></div>' }).join('') : '<p class="vazio">Nenhuma mensagem com esta pessoa ainda.</p>'
      el.scrollTop = el.scrollHeight
    }).catch(function () {})
  }
  function gaveta(html) {
    $('#g-conteudo').innerHTML = html
    $('#gaveta').hidden = false
    document.body.style.overflow = 'hidden'
  }
  function fecharGaveta() { $('#gaveta').hidden = true; document.body.style.overflow = '' }
  $$('[data-fechar]').forEach(function (b) { b.addEventListener('click', fecharGaveta) })
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !$('#gaveta').hidden) fecharGaveta() })
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[data-zap]')
    if (!a) return
    e.preventDefault()
    var tel = a.dataset.zap
    gaveta('<div class="g-cab"><h3 id="g-titulo">' + h(telFmt(tel)) + '</h3></div>' + blocoEnvio(tel, ''))
    ligarEnvio(tel, '')
  })

  // ---------------------------------------------------------------- Vendas
  function telaVendas() {
    return api('vendas?dias=' + S.dias).then(function (r) {
      if (S.aba !== 'vendas') return
      var v = r.vendas || []
      $('#tela').innerHTML = '<div class="kpis">' + kpi('Vendas', num(v.length), periodoTxt(), 'verde') + kpi('Faturado', brl(r.total), 'valor bruto aprovado', 'verde') +
        kpi('Ticket médio', v.length ? brl(r.total / v.length) : '—', '', '') + '</div>' +
        '<section class="bloco"><header><h2>Compras aprovadas</h2></header>' + (v.length ? '<div class="tab-wrap"><table><thead><tr><th>Quando</th><th>Produto</th><th>Cliente</th><th>WhatsApp</th><th class="n">Valor</th></tr></thead><tbody>' +
          v.map(function (x) {
            return '<tr><td>' + data(x.criado) + '</td><td>' + h(x.produto) + '</td><td>' + h(x.nome || '') + '<div class="sub">' + h(x.email || '') + '</div></td><td>' + linkZap(x.telefone) + '</td><td class="n">' + brl(x.valor) + '</td></tr>'
          }).join('') + '</tbody></table></div>' : '<p class="vazio">Nenhuma venda em ' + periodoTxt() + '.</p>') + '</section>'
    })
  }

  // ---------------------------------------------------------------- Agenda
  function telaAgenda() {
    return api('agenda').then(function (r) {
      if (S.aba !== 'agenda') return
      S.rot = S.rot || { rotulos: r.rotulos || {}, valores: r.valores || {} }
      var agora = Date.now(), prox = r.calls.filter(function (c) { return new Date(c.inicio) >= agora - 3600e3 }), ant = r.calls.filter(function (c) { return new Date(c.inicio) < agora - 3600e3 })
      var dias = r.livres && r.livres.dias ? r.livres.dias : (Array.isArray(r.livres) ? r.livres : [])
      $('#tela').innerHTML =
        '<section class="bloco"><header><h2>Calls marcadas</h2><span class="sub">' + prox.length + ' a partir de agora</span></header>' + listaCalls(prox, 'Nenhuma call marcada.') + '</section>' +
        '<section class="bloco"><header><h2>Horários livres na agenda</h2><span class="sub">o que o Raio-X oferece agora</span></header>' +
        (r.erro ? '<div class="aviso ruim">' + h(r.erro) + '</div>' : dias.length ? '<div class="dias-livres">' + dias.map(function (d) {
          var hs = d.horarios || d.livres || d.h || []
          return '<div class="dia"><b>' + h(d.rotulo || d.data || '') + '</b>' + (Array.isArray(hs) ? hs.map(function (x) { return h(x.hora || x) }).join(' · ') : h(hs)) + '</div>'
        }).join('') + '</div>' : '<p class="vazio">Sem horário livre ou agenda desligada.</p>') + '</section>' +
        (ant.length ? '<section class="bloco"><header><h2>Últimos 7 dias</h2></header>' + listaCalls(ant, '') + '</section>' : '')
      $$('tr[data-c]').forEach(function (tr) {
        tr.addEventListener('click', function (e) {
          if (e.target.closest('a')) return
          var c = r.calls[Number(tr.dataset.c)]
          gaveta('<div class="g-cab"><h3 id="g-titulo">' + h(c.nome) + '</h3><p>' + data(c.inicio) + ' · ' + h(telFmt(c.whatsapp)) + (c.email ? ' · ' + h(c.email) : '') + '</p>' +
            (c.meet ? '<p><a href="' + h(c.meet) + '" target="_blank" rel="noopener">Abrir Meet</a></p>' : '') + '</div>' +
            (c.nota ? '<div class="g-sec"><h4>Nota</h4><p>' + h(c.nota) + '</p></div>' : '') +
            '<div class="g-sec"><h4>Respostas do Raio-X</h4>' + respostasHtml(c.respostas) + '</div>' + blocoEnvio(c.whatsapp, c.nome))
          ligarEnvio(c.whatsapp, c.nome)
        })
      })
      function listaCalls(lst, vazio) {
        if (!lst.length) return '<p class="vazio">' + vazio + '</p>'
        return '<div class="tab-wrap"><table><thead><tr><th>Quando</th><th>Quem</th><th>WhatsApp</th><th>Oferta</th><th>Meet</th></tr></thead><tbody>' + lst.map(function (c) {
          return '<tr class="clica" data-c="' + r.calls.indexOf(c) + '"><td>' + data(c.inicio) + '</td><td>' + h(c.nome) + '<div class="sub">' + h(c.email || '') + '</div></td><td>' + linkZap(c.whatsapp) + '</td><td>' + h(c.oferta || '') + '</td><td>' +
            (c.meet ? '<a href="' + h(c.meet) + '" target="_blank" rel="noopener">abrir</a>' : '') + '</td></tr>'
        }).join('') + '</tbody></table></div>'
      }
    })
  }

  // ---------------------------------------------------------------- Métricas (Umami)
  function telaMetricas() {
    return api('metricas?dias=' + S.dias).then(function (r) {
      if (S.aba !== 'metricas') return
      var st = r.stats || {}
      function v(k) { return (st[k] || {}).value || 0 }
      var tempo = v('visits') ? Math.round(v('totaltime') / v('visits')) : 0
      var rejeicao = v('visits') ? Math.round(v('bounces') * 100 / v('visits')) : 0
      $('#tela').innerHTML = '<div class="kpis">' + kpi('Pessoas', num(v('visitors')), periodoTxt(), 'ouro') + kpi('Visitas', num(v('visits')), '') + kpi('Páginas vistas', num(v('pageviews')), '') +
        kpi('Saíram na 1ª página', rejeicao + '%', 'rejeição') + kpi('Tempo médio', tempo >= 60 ? Math.floor(tempo / 60) + ' min ' + (tempo % 60) + ' s' : tempo + ' s', 'por visita') + '</div>' +
        '<section class="bloco"><header><h2>Visitas no tempo</h2></header>' + serieHtml(r.serie) + '</section>' +
        '<div class="grade2">' + metr('Páginas', r.url) + metr('De onde vieram', r.referrer) + '</div>' +
        '<div class="grade2">' + metr('Eventos (cliques, passos do Raio-X)', r.event) + metr('Cidades', r.city) + '</div>' +
        '<div class="grade3">' + metr('Aparelho', r.device) + metr('Sistema', r.os) + metr('Navegador', r.browser) + '</div>' +
        '<div class="grade2">' + metr('País', r.country) + '<section class="bloco"><header><h2>Umami completo</h2></header><p class="sub" style="font-size:14px">Mapa de calor de cliques e jornadas ficam no próprio Umami.</p><p style="margin-top:12px"><a class="btn sec pq" href="https://metricas.rangeltech.net" target="_blank" rel="noopener">Abrir metricas.rangeltech.net</a></p></section></div>'
    }).catch(function (e) {
      if (e.message === 'sessao') throw e
      $('#tela').innerHTML = '<div class="aviso ruim">' + h(e.message) + '</div>'
    })
  }
  function metr(titulo, lst) {
    lst = Array.isArray(lst) ? lst : []
    var topo = Math.max.apply(null, lst.map(function (x) { return x.y || 0 }).concat([1]))
    return tabela(titulo, ['', 'Qtd.'], lst.map(function (x) { return [h(x.x || '(direto)'), num(x.y) + '<span class="mini-barra" style="width:' + Math.round((x.y || 0) * 48 / topo) + 'px"></span>'] }), [0, 1])
  }
  function serieHtml(s) {
    var pv = (s && s.pageviews) || [], ss = (s && s.sessions) || []
    if (!pv.length) return '<p class="vazio">Sem visitas no período.</p>'
    var W = 800, H = 150, n = pv.length, bw = W / n, topo = Math.max.apply(null, pv.map(function (x) { return x.y || 0 }).concat([1]))
    var sm = {}; ss.forEach(function (x) { sm[x.x] = x.y })
    var passo = Math.ceil(n / 8), out = '<svg class="serie" viewBox="0 0 ' + W + ' ' + (H + 16) + '" preserveAspectRatio="none" role="img" aria-label="Visitas por período">'
    pv.forEach(function (x, i) {
      var a = (x.y || 0) * (H - 6) / topo, b = (sm[x.x] || 0) * (H - 6) / topo
      out += '<rect x="' + (i * bw + bw * 0.12) + '" y="' + (H - a) + '" width="' + (bw * 0.38) + '" height="' + a + '"><title>' + h(x.x) + ': ' + x.y + ' páginas</title></rect>'
      out += '<rect class="s" x="' + (i * bw + bw * 0.5) + '" y="' + (H - b) + '" width="' + (bw * 0.38) + '" height="' + b + '"><title>' + h(x.x) + ': ' + (sm[x.x] || 0) + ' visitas</title></rect>'
      if (i % passo === 0) out += '<text x="' + (i * bw + 2) + '" y="' + (H + 13) + '">' + h(String(x.x).slice(5, S.dias <= 1 ? 16 : 10).replace('T', ' ')) + '</text>'
    })
    return out + '</svg><div class="legenda"><span><i style="background:var(--ouro)"></i>Páginas vistas</span><span><i style="background:var(--azul)"></i>Visitas</span></div>'
  }

  // ---------------------------------------------------------------- WhatsApp
  var ESTADOS = { connected: 'Conectado', degraded: 'Conectado com instabilidade', pending_auth: 'Esperando leitura do QR', connecting: 'Conectando', authenticating: 'Conectando',
    disconnected: 'Desconectado', desligado: 'Desconectado', error: 'Erro na conexão', expired: 'QR expirou' }
  function pontoZap(e) { var p = $('#zap-ponto'); p.className = 'zap-ponto' + (e === 'connected' || e === 'degraded' ? ' ok' : e && e !== 'desligado' && e !== 'disconnected' ? ' pend' : '') }
  function telaZap(pre) {
    return (pre && pre.estado ? Promise.resolve(pre) : api('zap')).then(function (z) {
      if (S.aba !== 'zap') return
      pontoZap(z.estado)
      var ok = z.estado === 'connected' || z.estado === 'degraded'
      var qr = z.qr_svg || (z.qr_img ? '<img alt="QR do WhatsApp" src="' + h(z.qr_img) + '">' : '')
      var esperando = !ok && z.estado !== 'desligado' && z.estado !== 'disconnected' && z.estado !== 'error'
      $('#tela').innerHTML =
        (!z.ligado ? '<div class="aviso ruim">O servidor ainda não tem o token do rt-canais. Sem ele não dá para conectar.</div>' : '') +
        '<section class="bloco"><header><h2>WhatsApp corporativo</h2><span class="sub">pelo Matrix (rt-canais)</span></header><div class="zap-cartao">' +
        (esperando && qr ? '<div class="qr">' + qr + '</div>' : '') +
        '<div class="zap-estado"><span class="sub">Estado</span><b>' + h(ESTADOS[z.estado] || z.estado) + '</b>' + (z.numero ? '<span>Número: ' + h(telFmt(z.numero)) + '</span>' : '') +
        (z.codigo ? '<span>Código de pareamento: <b>' + h(z.codigo) + '</b></span>' : '') +
        (esperando && qr ? '<p class="sub" style="font-size:14px;color:var(--tx2)">No celular do número final 1998: WhatsApp &gt; Configurações &gt; Aparelhos conectados &gt; Conectar aparelho, e aponte para o QR.</p>' : '') +
        '<div class="acoes">' + (ok ? '<button class="btn sec" id="z-desc">Desconectar</button>' : '<button class="btn zap" id="z-con"' + (z.ligado ? '' : ' disabled') + '>' + (esperando ? 'Gerar novo QR' : 'Conectar WhatsApp') + '</button>') + '</div></div></div></section>' +
        '<section class="bloco"><header><h2>Conversas</h2><span class="sub">mensagens que passaram pelo painel</span></header><div class="conversas"><div class="conv-lista" id="z-lista"><p class="vazio">Carregando…</p></div><div id="z-conv"></div></div></section>'
      var c = $('#z-con'), d = $('#z-desc')
      if (c) c.addEventListener('click', function () {
        c.disabled = true; c.textContent = 'Gerando QR…'
        api('zap/conectar', {}).then(function (z) { clearInterval(S.zapTimer); return telaZap(z) }).catch(function (e) { toast(e.message); c.disabled = false; c.textContent = 'Conectar WhatsApp' })
      })
      if (d) d.addEventListener('click', function () {
        if (!confirm('Desconectar o WhatsApp do painel?')) return
        api('zap/desconectar', {}).then(telaZap).catch(function (e) { toast(e.message) })
      })
      if (esperando) S.zapTimer = setInterval(function () {
        api('zap').then(function (n) { if (n.estado !== z.estado || (n.qr_svg || n.qr_img) !== (z.qr_svg || z.qr_img)) { clearInterval(S.zapTimer); telaZap(n) } }).catch(function () { clearInterval(S.zapTimer) })
      }, 4000)
      return carregarConversas()
    })
  }
  function carregarConversas() {
    return api('zap/conversas').then(function (r) {
      var lst = r.conversas || [], el = $('#z-lista')
      if (!el) return
      lst.sort(function (a, b) { return new Date(b.criado) - new Date(a.criado) })
      el.innerHTML = lst.length ? lst.map(function (c) {
        return '<button class="conv-item' + (S.conv === c.telefone ? ' on' : '') + '" data-t="' + h(c.telefone) + '" data-n="' + h(c.lead || c.nome || '') + '"><b>' + h(c.lead || c.nome || telFmt(c.telefone)) + '</b><span>' + (c.direcao === 'out' ? 'Você: ' : '') + h(c.texto) + ' · ' + quando(c.criado) + '</span></button>'
      }).join('') : '<p class="vazio">Nenhuma conversa ainda. Abra uma pessoa na aba Pessoas e mande a primeira mensagem.</p>'
      $$('.conv-item', el).forEach(function (b) {
        b.addEventListener('click', function () {
          S.conv = b.dataset.t
          $$('.conv-item', el).forEach(function (x) { x.classList.toggle('on', x === b) })
          $('#z-conv').innerHTML = '<h2 style="margin-bottom:8px">' + h(b.dataset.n || telFmt(b.dataset.t)) + '</h2>' + blocoEnvio(b.dataset.t, b.dataset.n)
          ligarEnvio(b.dataset.t, b.dataset.n)
        })
      })
    })
  }

  // ---------------------------------------------------------------- Produtos
  function telaProdutos() {
    return api('produtos').then(function (r) {
      if (S.aba !== 'produtos') return
      var lst = r.produtos || []
      $('#tela').innerHTML = '<div class="filtros"><input type="search" id="p-busca" placeholder="Buscar produto"><span class="sub">' + lst.length + ' produtos · onde aparece: principal, plano B e prontos são do Raio-X; bump, upsell, downsell e mensal aparecem no checkout</span></div>' +
        '<section class="bloco"><div class="tab-wrap"><table><thead><tr><th>Produto</th><th class="n">Preço</th><th class="n">De</th><th>Onde é vendido</th><th>Link</th></tr></thead><tbody id="p-lin"></tbody></table></div></section>'
      function pinta(q) {
        q = (q || '').toLowerCase()
        $('#p-lin').innerHTML = lst.filter(function (p) { return !q || (p.nome + ' ' + p.slug + ' ' + p.onde).toLowerCase().indexOf(q) >= 0 }).map(function (p) {
          var lk = p.loja || p.link || p.checkout
          return '<tr><td><b>' + h(p.nome) + '</b>' + (p.call ? ' <span class="tag azul">call</span>' : '') + (p.mensal ? ' <span class="tag">mensal</span>' : '') + '</td><td class="n">' + h(p.preco_txt) + '</td><td class="n">' + (p.de ? '<s class="sub">' + brl(p.de) + '</s>' : '') + '</td><td>' + h(p.onde) + '</td><td>' +
            (lk ? '<a href="' + h(lk) + '" target="_blank" rel="noopener">' + h(lk.replace('https://', '')) + '</a>' : '') + (p.checkout && p.checkout !== lk ? '<div><a class="sub" href="' + h(p.checkout) + '" target="_blank" rel="noopener">checkout</a></div>' : '') + '</td></tr>'
        }).join('')
      }
      pinta('')
      $('#p-busca').addEventListener('input', function (e) { pinta(e.target.value) })
    })
  }

  // ---------------------------------------------------------------- início
  var inicial = (location.hash || '').slice(1)
  if (NOMES_ABAS[inicial]) S.aba = inicial
  api('eu').then(mostrarApp).catch(function (e) {
    if (e.message === 'sessao') return
    if (e.status === 503) { $('#entrar').hidden = false; $('#erro-entrar').textContent = 'Painel ainda não configurado no servidor.' } else mostrarEntrar()
  })
})()
