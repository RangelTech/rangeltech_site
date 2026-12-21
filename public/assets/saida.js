// Pop-up de saída (spec 111 §19.6 e §20): abre TODA vez que a pessoa tenta sair e convence a voltar.
// O brinde é o motivo para terminar (o guia vai junto do resultado ou da compra), não o fim da conversa.
// Computador: o mouse sai pelo topo da janela. Celular: o botão "voltar" do aparelho.
// Texto honesto: é presente para todos, não "sorteio".
(function () {
  if (window.rtSaida) return
  window.rtSaida = true
  var GUIA = { url: '/7-processos/7-processos-ia-lucas-rangel.pdf', t: 'Guia dos 7 processos que a IA assume na sua empresa amanhã', sub: '10 páginas com quanto cada processo custa hoje e o pedido pronto para testar' }
  var noCheckout = !!document.querySelector('.ck')
  var aberto = false, bloqueadoAte = 0, liberado = false, armado = false, vezes = 0
  var celular = matchMedia('(pointer: coarse)').matches || navigator.maxTouchPoints > 0 || innerWidth < 820

  function rastro(n, d) { try { window.rt && rt(n, d || {}) } catch (e) {} }
  function el(h) { var d = document.createElement('div'); d.innerHTML = h; return d.firstChild }

  // o que dizer depende de onde a pessoa está
  function roteiro() {
    if (noCheckout) return {
      pre: 'ESPERA', h: 'Você está a 1 clique de resolver isso.',
      p: 'Finalize agora e leve de bônus o <b>' + GUIA.t + '</b>. E a compra tem <b>garantia de 7 dias</b>: não gostou, eu devolvo tudo.',
      cta: 'Voltar e finalizar minha compra', sair: 'Perder essa oportunidade', guia: true }
    var rx = window.rtRx ? window.rtRx() : { fase: 'inicio', resta: 7, feitas: 0 }
    var gp = '<b>' + GUIA.t + '</b>'
    if (rx.fase === 'quiz') {
      var tot = rx.feitas + rx.resta, pct = tot ? Math.round(rx.feitas / tot * 100) : 0
      return { pre: pct ? 'SEU RAIO-X ESTÁ ' + pct + '% PRONTO' : 'SEU RAIO-X JÁ COMEÇOU', barra: Math.max(8, pct),
        h: rx.resta <= 1 ? 'Espera! Falta só 1 pergunta.' : 'Espera! Faltam só ' + rx.resta + ' perguntas.',
        p: 'Se sair agora, você perde tudo o que respondeu. Termine e veja <b>quanto dinheiro está escapando</b>, de onde vem cada real e o plano para recuperar. E ainda leva de presente o ' + gp + '.',
        cta: 'Terminar meu Raio-X e ganhar o guia', sair: 'Prefiro continuar perdendo dinheiro' }
    }
    if (rx.fase === 'captura') return { pre: 'SEU RESULTADO ESTÁ PRONTO', barra: 95,
      h: 'Seu número já foi calculado.',
      p: 'Falta só o seu WhatsApp para liberar o resultado, o plano para recuperar e o ' + gp + ' de presente.',
      cta: 'Liberar meu resultado', sair: 'Prefiro continuar perdendo dinheiro' }
    if (rx.fase === 'resultado') return { pre: 'ANTES DE SAIR',
      h: 'Você já sabe quanto está perdendo. Vai deixar continuar?',
      p: 'O seu ' + gp + ' está liberado. E a call de diagnóstico comigo sai <b>de R$ 997 por R$ 0</b>, com no máximo 6 por dia.',
      cta: 'Voltar para o meu resultado', sair: 'Prefiro continuar perdendo dinheiro', guia: true }
    return { pre: 'ESPERA',
      h: 'Em 2 minutos você descobre quanto dinheiro está perdendo.',
      p: 'São 7 perguntas rápidas. No fim você vê o seu número em reais, de onde vem cada real, e leva de presente o ' + gp + '.',
      cta: 'Fazer meu Raio-X grátis agora', sair: 'Prefiro continuar perdendo dinheiro', comeca: true }
  }

  function abre(origem) {
    if (aberto || liberado) return false
    // sem espera nenhuma: abre na 1ª tentativa e em todas as seguintes. Só espera depois de "prefiro continuar perdendo"
    if (Date.now() < bloqueadoAte) return false
    // quem já está no meio do pagamento (Pix gerado ou aprovado) não vê o pop-up
    var pix = document.getElementById('ck-v-pix'), ok = document.getElementById('ck-v-ok')
    if ((pix && !pix.hidden) || (ok && !ok.hidden)) return false
    aberto = true; vezes++
    var r = roteiro()
    var m = el('<div class="sd-fundo" role="dialog" aria-modal="true" aria-labelledby="sd-t"><div class="sd-caixa">' +
      '<button class="sd-x" type="button" aria-label="Fechar">×</button><span class="sd-pre">' + r.pre + '</span>' +
      (r.barra ? '<div class="sd-barra"><i style="width:' + r.barra + '%"></i></div>' : '') +
      '<h2 id="sd-t">' + r.h + '</h2><p>' + r.p + '</p>' +
      '<button class="sd-cta" type="button">' + r.cta + '</button>' +
      (r.guia ? '<a class="sd-guia" href="' + GUIA.url + '" target="_blank" rel="noopener"><span class="sd-cap">GUIA</span><span><b>Baixar meu guia grátis</b><small>' + GUIA.sub + '</small></span></a>' : '') +
      '<button class="sd-sair" type="button">' + r.sair + '</button></div></div>')
    document.body.appendChild(m)
    m.classList.add('on')
    function fecha() {
      aberto = false
      m.remove()
      arma(true) // volta a vigiar o "voltar" do celular: a próxima tentativa abre de novo
    }
    m.querySelector('.sd-x').onclick = function () { rastro('SaidaFechou', { origem: origem, vez: vezes }); fecha() }
    m.querySelector('.sd-cta').onclick = function () {
      rastro('SaidaVoltou', { origem: origem, vez: vezes }); fecha()
      if (r.comeca) { var b = document.getElementById('comecar'); if (b) b.click() }
    }
    var g = m.querySelector('.sd-guia'); if (g) g.onclick = function () { rastro('SaidaGuia', { origem: origem }) }
    m.querySelector('.sd-sair').onclick = function () {
      rastro('SaidaSaiu', { origem: origem, vez: vezes })
      bloqueadoAte = Date.now() + 2000  // a única espera: escolheu sair
      // no computador (mouse no topo) a pessoa continua na página: só fecha, e a próxima tentativa abre de novo
      if (origem !== 'voltar') { fecha(); return }
      liberado = true; aberto = false
      m.remove()
      var foi = false, marca = function () { foi = true }
      addEventListener('beforeunload', marca, { once: true }); addEventListener('pagehide', marca, { once: true })
      history.back()
      // alguns navegadores ignoram o back depois do pop-up: garante a saída
      setTimeout(function () { if (!foi) { if (document.referrer) location.href = document.referrer; else history.go(-2) } }, 700)
      // se mesmo assim ela continuou aqui, a vigia volta: o pop-up é eterno
      setTimeout(function () { if (!foi && liberado) { liberado = false; arma(true) } }, 2500)
    }
    m.addEventListener('click', function (e) { if (e.target === m) fecha() })
    rastro('SaidaPopup', { origem: origem, pagina: location.pathname, vez: vezes })
    return true
  }

  // computador: mouse saindo pelo topo (toda vez)
  document.addEventListener('mouseout', function (e) {
    if (!e.relatedTarget && e.clientY < 8) abre('mouse')
  })
  // celular e computador: cada "voltar" abre o pop-up; ao fechar, a vigia é armada de novo
  function arma(forca) {
    if (liberado || (armado && !forca)) return
    if (history.state && history.state.rtSaida) { armado = true; return }
    try { history.pushState({ rtSaida: 1 }, '', location.href) } catch (e) { return }
    armado = true
  }
  addEventListener('popstate', function () {
    if (!armado || liberado) return
    armado = false
    if (!abre('voltar')) history.back()
  })
  // o Chrome pula entrada de histórico criada sem a pessoa ter tocado na página: arma no toque ou clique
  ;['pointerdown', 'touchstart', 'keydown'].forEach(function (ev) { addEventListener(ev, function () { arma(false) }, { passive: true, capture: true }) })

  addEventListener('pageshow', function (e) { if (e.persisted) { liberado = false; aberto = false; armado = false; bloqueadoAte = 0; arma(true) } })
  arma(false)  // já arma ao carregar (alguns navegadores só respeitam depois do 1º toque, que arma de novo)

  var css = '.sd-fundo{position:fixed;inset:0;z-index:9999;display:grid;place-items:center;padding:18px;background:rgba(0,0,0,.72);backdrop-filter:blur(5px);opacity:0;transition:opacity .12s}' +
    '.sd-fundo.on{opacity:1}.sd-caixa{position:relative;width:min(440px,100%);background:#141418;color:#f4f4f5;border:1px solid rgba(224,168,74,.5);border-radius:20px;padding:26px 22px 16px;' +
    'box-shadow:0 30px 80px rgba(0,0,0,.6);transform:translateY(8px) scale(.98);transition:transform .16s cubic-bezier(.2,.8,.2,1);font-family:Geist,system-ui,sans-serif}' +
    '.sd-fundo.on .sd-caixa{transform:none}.sd-x{position:absolute;right:10px;top:8px;width:36px;height:36px;border:0;background:none;color:#a1a1aa;font-size:26px;cursor:pointer}' +
    '.sd-pre{display:inline-block;font-size:11px;font-weight:700;letter-spacing:.12em;color:#E0A84A;background:rgba(224,168,74,.12);border-radius:99px;padding:5px 10px}' +
    '.sd-barra{height:8px;border-radius:9px;background:rgba(255,255,255,.08);margin:12px 0 0;overflow:hidden}.sd-barra i{display:block;height:100%;border-radius:9px;background:linear-gradient(90deg,#E0A84A,#F2D27A)}' +
    '.sd-caixa h2{font-size:24px;line-height:1.2;margin:12px 0 8px;letter-spacing:-.01em}.sd-caixa p{font-size:15px;line-height:1.5;color:#c9c9d1;margin:0 0 16px}.sd-caixa p b{color:#fff}' +
    '.sd-cta{display:block;width:100%;border:0;cursor:pointer;color:#111;background:linear-gradient(180deg,#F2D27A,#E0A84A);border-radius:14px;padding:16px;font:800 16.5px Geist,system-ui;box-shadow:0 10px 30px rgba(224,168,74,.25)}' +
    '.sd-guia{display:flex;align-items:center;gap:12px;margin-top:10px;text-decoration:none;color:#f4f4f5;border:1px dashed rgba(224,168,74,.5);border-radius:14px;padding:11px 14px}' +
    '.sd-guia b{display:block;font-size:14.5px}.sd-guia small{display:block;font-size:12px;color:#a1a1aa;margin-top:2px}' +
    '.sd-cap{flex:none;display:grid;place-items:center;width:38px;height:44px;border-radius:7px;background:#111;border:1px solid rgba(224,168,74,.5);color:#F2D27A;font-size:10.5px;font-weight:800}' +
    '.sd-sair{display:block;width:100%;margin-top:8px;padding:10px;border:0;background:none;color:#8b8b95;font:500 13.5px Geist,system-ui;text-decoration:underline;text-underline-offset:3px;cursor:pointer}'
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st)
})()
