// Rastreio das páginas do Lucas (spec 111 §18.9): Pixel da Meta + Umami (metricas.rangeltech.net, sem cookie).
// Registra tudo o que a pessoa faz: página, cada clique (texto do botão/link), rolagem (25/50/75/100%), tempo na página
// e os eventos que a página mandar por window.rt('nome', {dados}). Eventos padrão da Meta vão com o mesmo event_id
// para a API de Conversões (o servidor manda via /api/raiox/evento) e a Meta junta os dois.
(function () {
  if (window.rt) return
  var PIXEL = '1165055569469002', UMAMI = '358ca3b4-0801-4a18-9b67-4d4e98ad5213'
  var PADRAO = { PageView: 1, ViewContent: 1, Lead: 1, Contact: 1, Schedule: 1, InitiateCheckout: 1, AddPaymentInfo: 1, Purchase: 1 }
  var fila = []
  var REAL = /(^|\.)rangeltech\.net$/.test(location.hostname) // teste local não suja Umami nem Pixel
  window.__rtLog = []

  var u = document.createElement('script')
  u.defer = true; u.src = 'https://metricas.rangeltech.net/script.js'
  u.setAttribute('data-website-id', UMAMI)
  u.setAttribute('data-domains', 'rangeltech.net,www.rangeltech.net')
  u.onload = function () { fila.forEach(function (f) { f() }); fila = [] }
  document.head.appendChild(u)

  !function (f, b, e, v, n, t, s) { if (f.fbq) return; n = f.fbq = function () { n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments) }; if (!f._fbq) f._fbq = n; n.push = n; n.loaded = !0; n.version = '2.0'; n.queue = []; t = b.createElement(e); t.async = !0; t.src = v; s = b.getElementsByTagName(e)[0]; s.parentNode.insertBefore(t, s) }(window, document, 'script', 'https://connect.facebook.net/en_US/fbevents.js')
  if (REAL) { fbq('init', PIXEL); fbq('track', 'PageView') }

  function cookie(n) { var m = document.cookie.match('(?:^|; )' + n + '=([^;]*)'); return m ? decodeURIComponent(m[1]) : '' }
  function idEv() { return (crypto.randomUUID ? crypto.randomUUID() : Date.now() + '-' + Math.random().toString(16).slice(2)) }
  function umami(nome, dados) {
    var f = function () { try { window.umami.track(nome, dados || {}) } catch (e) {} }
    window.umami && window.umami.track ? f() : fila.push(f)
  }

  // rt('Lead', {valor..}, {servidor: true, telefone, nome}) -> Umami + Pixel (+ API de Conversões se servidor=true)
  window.rt = function (nome, dados, op) {
    dados = dados || {}; op = op || {}
    umami(nome, dados)
    var ev = idEv()
    window.__rtLog.push({ n: nome, d: dados, s: !!op.servidor })
    try { PADRAO[nome] ? fbq('track', nome, dados, { eventID: ev }) : fbq('trackCustom', nome, dados, { eventID: ev }) } catch (e) {}
    if (op.servidor && REAL) {
      try {
        var corpo = JSON.stringify({ evento: nome, event_id: ev, url: location.href, fbp: cookie('_fbp'), fbc: cookie('_fbc'), dados: dados })
        navigator.sendBeacon ? navigator.sendBeacon('/api/raiox/evento', new Blob([corpo], { type: 'application/json' }))
          : fetch('/api/raiox/evento', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: corpo, keepalive: true })
      } catch (e) {}
    }
    return ev
  }
  window.rt.cookie = cookie

  // cada clique em botão, link, opção ou caixinha
  document.addEventListener('click', function (e) {
    var el = e.target.closest('a,button,label,[role=button],[data-rt]')
    if (!el) return
    var txt = (el.getAttribute('data-rt') || el.getAttribute('aria-label') || el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 80)
    umami('clique', { alvo: txt, tipo: el.tagName.toLowerCase(), href: (el.getAttribute('href') || '').slice(0, 120) })
  }, true)

  // rolagem e tempo
  var marcas = {}
  addEventListener('scroll', function () {
    var h = document.documentElement, p = (h.scrollTop + innerHeight) / Math.max(1, h.scrollHeight) * 100
    ;[25, 50, 75, 100].forEach(function (m) { if (p >= m - 1 && !marcas[m]) { marcas[m] = 1; umami('rolagem', { pct: m }) } })
  }, { passive: true })
  var t0 = Date.now(), enviado = false
  function tempo() { if (enviado) return; enviado = true; umami('tempo', { segundos: Math.round((Date.now() - t0) / 1000) }) }
  addEventListener('pagehide', tempo)
  document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden') tempo() })
})()
