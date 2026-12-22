/* "Quem é o Lucas" em formato de stories do Instagram (spec 111 §18.17).
   Tópico = "perfil" do stories; cada tópico tem seus cards. Toque à direita avança, à esquerda volta, segurar pausa,
   seta grande (ou arrastar para o lado) troca de tópico, arrastar para baixo fecha. Dados em #st-dados (gerado no build). */
(function () {
  'use strict'
  var el = document.getElementById('st'), fonte = document.getElementById('st-dados')
  if (!el || !fonte) return
  var T = JSON.parse(fonte.textContent).topicos
  var ti = 0, ci = 0, t0 = 0, gasto = 0, pausado = false, aberto = false, raf = 0, timer = 0, autoPausa = false, vistos = {}
  var esc = function (t) { return String(t == null ? '' : t).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c] }) }
  var rt = function (n, d) { try { if (window.rt) window.rt(n, d) } catch (e) {} }
  var IC = {
    escola: '<svg viewBox="0 0 24 24"><path d="M22 10 12 5 2 10l10 5 10-5Z"/><path d="M6 12v5c3 2 9 2 12 0v-5"/></svg>',
    credito: '<svg viewBox="0 0 24 24"><rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 10h20M6 15h4"/></svg>',
    pausa: '<svg viewBox="0 0 24 24"><path d="M8 5v14M16 5v14"/></svg>',
    play: '<svg viewBox="0 0 24 24"><path d="M7 4.5v15l12-7.5-12-7.5Z"/></svg>'
  }
  function dur(c) { return c.ms || 5500 }
  function cur() { return T[ti].cards[ci] }

  function card(c) {
    var k = c.k ? '<span class="sc-k">' + esc(c.k) + '</span>' : '', h = c.h ? '<h3>' + esc(c.h) + '</h3>' : '', p = c.p ? '<p>' + esc(c.p) + '</p>' : ''
    switch (c.t) {
      case 'story': return story(c)
      case 'caixinha': return '<div class="sc-grad g' + (c.g || 2) + '"></div><div class="sc-st meio"><div class="sc-cx"><div class="sc-cx-t">' + esc(c.titulo || 'Feedback de quem já fez comigo') + '</div>' +
        '<p>' + esc(c.txt) + '</p><b>' + esc(c.nome) + '</b><small>' + esc(c.q) + '</small></div></div>'
      case 'capa': return '<div class="sc-bg" style="background-image:url(' + c.img + ')"></div><div class="sc-txt">' + k + h + p + '</div>'
      case 'numeros': return '<div class="sc-num">' + k + h + '<div class="sc-grade">' + c.itens.map(function (n, i) {
        return '<div style="animation-delay:' + (120 + i * 140) + 'ms"><b>' + esc(n[0]) + '</b><span>' + esc(n[1]) + '</span></div>' }).join('') + '</div></div>'
      case 'logos': return '<div class="sc-logos">' + k + h + '<div class="sc-lg">' + c.logos.map(function (l, i) {
        return '<span class="' + (l.esc ? 'esc' : '') + '" style="animation-delay:' + (i * 50) + 'ms"><img src="' + l.src + '" alt="' + esc(l.n) + '"></span>' }).join('') + '</div></div>'
      case 'tela': return '<div class="sc-tela">' + k + h + '<div class="sc-nav"><i></i><i></i><i></i></div><img src="' + c.img + '" alt="' + esc(c.h) + '">' + p + '</div>'
      case 'celular': return '<div class="sc-tela cel">' + k + h + '<div class="sc-fone"><img src="' + c.img + '" alt="' + esc(c.h) + '"></div>' + p + '</div>'
      case 'texto': return '<div class="sc-texto"><span class="sc-ic">' + (IC[c.ic] || '') + '</span>' + k + h + p + '</div>'
      case 'print': return '<div class="sc-bg borrado" style="background-image:url(' + c.img + ')"></div><div class="sc-print"><img src="' + c.img + '" alt="Feedback de cliente no WhatsApp"></div>'
      case 'citacao': return '<div class="sc-cit"><span class="sc-aspas">“</span><p>' + esc(c.txt) + '</p><b>' + esc(c.nome) + '</b><small>' + esc(c.q) + '</small></div>'
      case 'mapa': return '<div class="sc-mapa">' + k + h + '<img src="' + c.img + '" alt="Mapa do Brasil com mentorados e empresas atendidas">' + p +
        '<div class="sc-leg"><span><i class="m"></i>mentorados</span><span><i class="e"></i>empresas</span></div></div>'
    }
    return ''
  }

  var PIN = '<svg viewBox="0 0 24 24"><path d="M12 22s7-6.2 7-12a7 7 0 1 0-14 0c0 5.8 7 12 7 12Z"/><circle cx="12" cy="10" r="2.6"/></svg>'
  // Story no formato do Instagram: foto ou print de fundo, texto em "adesivo" por cima
  function story(c) {
    var n = 0, d = function () { return ' style="animation-delay:' + (140 + (n++) * 110) + 'ms"' }
    var fundo = c.fundo ? '<div class="sc-bg" style="background-image:url(' + c.fundo + ');background-position:' + (c.pos || 'center 25%') + '"></div><div class="sc-sombra"></div>'
      : (c.print || c.video) ? '<div class="sc-bg borrado" style="background-image:url(' + (c.poster || c.print) + ')"></div>'
      : '<div class="sc-grad g' + (c.g || 1) + '"></div>'
    var meio = ''
    if (c.video) meio = '<video class="sc-shot sc-vid" src="' + c.video + '" poster="' + c.poster + '" muted playsinline autoplay loop preload="auto" aria-label="' + esc(c.alt || '') + '" style="--r:' + (c.rot || 0) + 'deg"></video>'
    else if (c.lugares) meio = '<div class="sc-lug n' + c.lugares.length + '">' + c.lugares.map(function (l, i) {
      return '<figure class="' + (l.marca ? 'marca' : '') + '" style="--r:' + ((i * 41) % 5 - 2) + 'deg;animation-delay:' + (180 + i * 120) + 'ms"><img class="f" src="' + l.foto + '" alt="' + esc(l.alt || l.n) + '" loading="lazy">' +
        '<span class="lg' + (l.esc ? ' esc' : '') + '"><img src="' + l.logo + '" alt="' + esc(l.n) + '"></span><figcaption>' + esc(l.n) + (l.onde ? '<small>' + esc(l.onde) + '</small>' : '') + '</figcaption></figure>' }).join('') + '</div>'
    else if (c.print && c.foco) meio = '<div class="sc-shot sc-corte" style="--r:' + (c.rot || 0) + 'deg"><img src="' + c.print + '" alt="' + esc(c.alt || '') + '" style="object-position:' + c.foco + '"></div>'
    else if (c.print) meio = '<img class="sc-shot' + (c.alto ? ' alto' : '') + '" src="' + c.print + '" alt="' + esc(c.alt || '') + '" style="--r:' + (c.rot || 0) + 'deg">'
    else if (c.logos) meio = '<div class="sc-adesivos">' + c.logos.map(function (l, i) {
      return '<span class="' + (l.esc ? 'esc' : '') + '" style="--r:' + ((i * 37) % 7 - 3) + 'deg;animation-delay:' + (200 + i * 55) + 'ms"><img src="' + l.src + '" alt="' + esc(l.n) + '"></span>' }).join('') + '</div>'
    else if (c.mapa) meio = '<img class="sc-mp" src="' + c.mapa + '" alt="Mapa do Brasil com mentorados e empresas atendidas"><div class="sc-leg"><span><i class="m"></i>mentorados</span><span><i class="e"></i>empresas</span></div>'
    if (c.cred) meio += '<small class="sc-cred">' + esc(c.cred) + '</small>'
    var tx = '<div class="sc-tx">' + (c.tx || []).map(function (l) {
      return '<span class="x-' + l[0] + '"' + d() + '><span>' + esc(l[1]) + '</span></span>' }).join('') +
      (c.local ? '<span class="sc-local"' + d() + '>' + PIN + esc(c.local) + '</span>' : '') + '</div>'
    var o = c.onde || 'baixo'
    return fundo + '<div class="sc-st ' + o + (c.fundo ? ' foto' : '') + '">' + (o === 'topo' ? tx + '<div class="sc-meio">' + meio + '</div>' : '<div class="sc-meio">' + meio + '</div>' + tx) + '</div>'
  }

  function viz(i, lado) {
    var t = T[i]
    if (!t) return '<span class="st-viz vazio ' + lado + '"></span>'
    return '<button class="st-viz ' + lado + '" type="button" data-topico="' + i + '" aria-label="Ver ' + esc(t.nome) + '">' +
      '<span class="st-viz-bg" style="background-image:url(' + (t.img0 || t.cards[0].img || t.capa) + ')"></span>' +
      '<span class="st-viz-av' + (t.capaClara ? ' clara' : '') + (vistos[i] ? ' visto' : '') + '"><span style="background-image:url(' + t.capa + ')"></span></span>' +
      '<b>' + esc(t.nome) + '</b><small>' + t.cards.length + ' stories</small></button>'
  }

  function monta() {
    var t = T[ti]
    vistos[ti] = 1
    rt('RaioXStory', { topico: t.id })
    el.innerHTML = '<div class="st-palco">' + viz(ti - 2, 'longe') + viz(ti - 1, 'perto') +
      '<button class="st-seta ant" type="button" aria-label="Tópico anterior"' + (ti ? '' : ' disabled') + '><svg viewBox="0 0 24 24"><path d="m15 5-7 7 7 7"/></svg></button>' +
      '<div class="st-card" id="st-card">' +
      '<div class="st-barras">' + t.cards.map(function () { return '<i><b></b></i>' }).join('') + '</div>' +
      '<div class="st-topo"><span class="st-av"></span><b>lucasranngels</b><span class="st-tp">' + esc(t.nome) + '</span>' +
      '<button class="st-pausa" type="button" aria-label="Pausar">' + IC.pausa + '</button><button class="st-x" type="button" aria-label="Fechar">' +
      '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div>' +
      '<div class="st-cont" id="st-cont"></div>' +
      '<div class="st-rod"><button class="st-volta" type="button">Voltar pro meu Raio-X</button></div></div>' +
      '<button class="st-seta prox" type="button" aria-label="Próximo tópico"' + (ti < T.length - 1 ? '' : ' disabled') + '><svg viewBox="0 0 24 24"><path d="m9 5 7 7-7 7"/></svg></button>' +
      viz(ti + 1, 'perto') + viz(ti + 2, 'longe') + '</div>' +
      '<div class="st-temas">' + T.map(function (x, i) { return '<button type="button" data-topico="' + i + '" class="' + (i === ti ? 'on' : '') + '">' + esc(x.nome) + '</button>' }).join('') + '</div>'
    liga()
    mostraCard()
  }

  function mostraCard() {
    var c = cur(), cont = document.getElementById('st-cont')
    cont.className = 'st-cont t-' + c.t
    cont.innerHTML = card(c)
    el.querySelectorAll('.st-barras b').forEach(function (b, i) { b.style.width = i < ci ? '100%' : '0%' })
    gasto = 0; t0 = performance.now(); pausado = false; marcaPausa()
    var prox = T[ti].cards[ci + 1] || (T[ti + 1] && T[ti + 1].cards[0])
    if (prox && prox.img) (new Image()).src = prox.img
    tick()
  }

  function tick() {
    cancelAnimationFrame(raf); clearTimeout(timer)
    if (pausado || !aberto) return
    var c = cur(), g = gasto + (performance.now() - t0), b = el.querySelectorAll('.st-barras b')[ci]
    if (b) b.style.width = Math.min(100, g / dur(c) * 100) + '%'
    if (g >= dur(c)) return proximo()
    raf = requestAnimationFrame(tick); timer = setTimeout(tick, 200)
  }
  function vid(play) { var v = el.querySelector('.sc-vid'); if (v) { try { play ? v.play().catch(function () {}) : v.pause() } catch (e) {} } }
  function pausa() { if (pausado) return; gasto += performance.now() - t0; pausado = true; cancelAnimationFrame(raf); clearTimeout(timer); marcaPausa(); vid(false) }
  function retoma() { if (!pausado) return; t0 = performance.now(); pausado = false; marcaPausa(); vid(true); tick() }
  function marcaPausa() { var b = el.querySelector('.st-pausa'); if (b) { b.innerHTML = pausado ? IC.play : IC.pausa; b.setAttribute('aria-label', pausado ? 'Continuar' : 'Pausar') } }

  function proximo() { if (ci < T[ti].cards.length - 1) { ci++; mostraCard() } else proxTopico() }
  function anterior() { if (ci > 0) { ci--; mostraCard() } else if (ti > 0) { ti--; ci = 0; monta() } else mostraCard() }
  function proxTopico() { if (ti < T.length - 1) { ti++; ci = 0; monta() } else fecha() }
  function antTopico() { if (ti > 0) { ti--; ci = 0; monta() } else { ci = 0; mostraCard() } }
  function vaiTopico(i) { ti = i; ci = 0; monta() }

  function liga() {
    var cardEl = document.getElementById('st-card'), ini = null, hold = 0, segurou = false
    cardEl.addEventListener('pointerdown', function (e) {
      if (e.target.closest('button')) return
      ini = { x: e.clientX, y: e.clientY, t: Date.now() }; segurou = false
      hold = setTimeout(function () { segurou = true; pausa() }, 220)
    })
    cardEl.addEventListener('pointerup', function (e) {
      if (!ini) return
      clearTimeout(hold)
      var dx = e.clientX - ini.x, dy = e.clientY - ini.y, longo = Date.now() - ini.t > 300
      ini = null
      if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) { return dx < 0 ? proxTopico() : antTopico() }
      if (dy > 90 && Math.abs(dy) > Math.abs(dx)) return fecha()
      if (segurou || longo) return retoma()
      var r = cardEl.getBoundingClientRect()
      if (e.clientX - r.left < r.width * 0.32) anterior(); else proximo()
    })
    cardEl.addEventListener('pointercancel', function () { clearTimeout(hold); ini = null; if (segurou) retoma() })
    cardEl.addEventListener('contextmenu', function (e) { e.preventDefault() })
    el.querySelector('.st-x').onclick = fecha
    el.querySelector('.st-volta').onclick = fecha
    el.querySelector('.st-pausa').onclick = function () { pausado ? retoma() : pausa() }
    el.querySelector('.st-seta.ant').onclick = antTopico
    el.querySelector('.st-seta.prox').onclick = proxTopico
    el.querySelectorAll('[data-topico]').forEach(function (b) { b.onclick = function () { vaiTopico(+b.getAttribute('data-topico')) } })
  }

  function abre(i) {
    aberto = true; ti = i || 0; ci = 0
    el.hidden = false; document.documentElement.classList.add('st-aberto')
    monta()
    void el.offsetWidth; el.classList.add('on')
    var x = el.querySelector('.st-x'); if (x) x.focus({ preventScroll: true })
  }
  function fecha() {
    if (!aberto) return
    aberto = false; cancelAnimationFrame(raf); clearTimeout(timer)
    el.classList.remove('on'); document.documentElement.classList.remove('st-aberto')
    setTimeout(function () { if (!aberto) { el.hidden = true; el.innerHTML = '' } }, 260)
  }
  el.addEventListener('click', function (e) { if (e.target === el || e.target.classList.contains('st-palco')) fecha() })
  document.addEventListener('keydown', function (e) {
    if (!aberto) return
    if (e.key === 'Escape') fecha()
    else if (e.key === 'ArrowRight') proximo()
    else if (e.key === 'ArrowLeft') anterior()
    else if (e.key === 'ArrowDown') proxTopico()
    else if (e.key === 'ArrowUp') antTopico()
    else if (e.key === ' ') { e.preventDefault(); pausado ? retoma() : pausa() }
  })
  document.addEventListener('visibilitychange', function () {
    if (!aberto) return
    if (document.hidden && !pausado) { autoPausa = true; pausa() } else if (!document.hidden && autoPausa) { autoPausa = false; retoma() }
  })
  window.rxStories = { abre: abre, fecha: fecha, estado: function () { return { aberto: aberto, topico: ti, card: ci, pausado: pausado } } }
})()
