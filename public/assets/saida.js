// Pop-up de saída (spec 111 §19.6): quem tenta sair ganha um presente (PDF grátis). Uma vez por sessão.
// Computador: o mouse sai pelo topo da janela. Celular: o primeiro "voltar" abre o presente; o segundo sai de verdade.
// Texto honesto: é presente para todos, não "sorteio".
(function () {
  if (window.rtSaida) return
  window.rtSaida = true
  var CHAVE = 'rt_saida_vista'
  try { if (sessionStorage.getItem(CHAVE)) return } catch (e) {}
  var PDF = { url: '/lucas/7-processos/7-processos-ia-lucas-rangel.pdf', t: '7 processos que a IA assume na sua empresa amanhã' }
  var noCheckout = !!document.querySelector('.ck')
  var inicio = Date.now(), aberto = false, armado = false

  function rastro(n, d) { try { window.rt && rt(n, d || {}) } catch (e) {} }
  function el(h) { var d = document.createElement('div'); d.innerHTML = h; return d.firstChild }

  function abre(origem) {
    if (aberto || Date.now() - inicio < 6000) return false
    // quem já está no meio do pagamento (Pix gerado ou aprovado) não vê o pop-up
    var pix = document.getElementById('ck-v-pix'), ok = document.getElementById('ck-v-ok')
    if ((pix && !pix.hidden) || (ok && !ok.hidden)) return false
    aberto = true
    try { sessionStorage.setItem(CHAVE, '1') } catch (e) {}
    var titulo = noCheckout ? 'Espera! Tenho um presente pra você.' : 'Antes de sair: um presente pra você.'
    var texto = noCheckout
      ? 'Leve grátis o PDF <b>' + PDF.t + '</b>. E lembra: a compra tem <b>garantia de 7 dias</b>. Não gostou, eu devolvo tudo.'
      : 'Leve grátis o PDF <b>' + PDF.t + '</b>, com quanto cada processo custa hoje e um prompt para testar ainda hoje.'
    var volta = noCheckout ? 'Voltar para o pagamento' : 'Voltar para o meu Raio-X'
    var m = el('<div class="sd-fundo" role="dialog" aria-modal="true" aria-labelledby="sd-t"><div class="sd-caixa">' +
      '<button class="sd-x" type="button" aria-label="Fechar">×</button><span class="sd-pre">PRESENTE</span>' +
      '<h2 id="sd-t">' + titulo + '</h2><p>' + texto + '</p>' +
      '<a class="sd-pdf" href="' + PDF.url + '" target="_blank" rel="noopener"><span class="sd-cap">PDF</span><span>Baixar meu PDF grátis</span></a>' +
      '<button class="sd-volta" type="button">' + volta + '</button></div></div>')
    document.body.appendChild(m)
    setTimeout(function () { m.classList.add('on') }, 20)
    function fecha() { m.classList.remove('on'); setTimeout(function () { m.remove() }, 250) }
    m.querySelector('.sd-x').onclick = fecha
    m.querySelector('.sd-volta').onclick = function () { rastro('SaidaVoltou', { origem: origem }); fecha() }
    m.querySelector('.sd-pdf').onclick = function () { rastro('SaidaPdf', { origem: origem }) }
    m.addEventListener('click', function (e) { if (e.target === m) fecha() })
    rastro('SaidaPopup', { origem: origem, pagina: location.pathname })
    return true
  }

  // computador: mouse saindo pelo topo
  document.addEventListener('mouseout', function (e) {
    if (!e.relatedTarget && e.clientY <= 0) abre('mouse')
  })
  // celular: segura o primeiro "voltar" depois que a pessoa já interagiu com a página
  function arma() {
    if (armado || !(matchMedia('(pointer: coarse)').matches || navigator.maxTouchPoints > 0 || innerWidth < 820)) return
    armado = true
    try { history.pushState({ rtSaida: 1 }, '', location.href) } catch (e) { return }
    addEventListener('popstate', function f() {
      removeEventListener('popstate', f)
      if (!abre('voltar')) history.back()
    })
  }
  // o Chrome pula entrada de histórico criada sem a pessoa ter tocado na página: arma no primeiro toque ou clique
  ;['pointerdown', 'touchstart', 'keydown'].forEach(function (ev) { addEventListener(ev, arma, { passive: true, once: true, capture: true }) })

  var css = '.sd-fundo{position:fixed;inset:0;z-index:9999;display:grid;place-items:center;padding:18px;background:rgba(0,0,0,.66);backdrop-filter:blur(4px);opacity:0;transition:opacity .25s}' +
    '.sd-fundo.on{opacity:1}.sd-caixa{position:relative;width:min(420px,100%);background:#141418;color:#f4f4f5;border:1px solid rgba(224,168,74,.5);border-radius:20px;padding:26px 22px 20px;' +
    'box-shadow:0 30px 80px rgba(0,0,0,.6);transform:translateY(14px) scale(.97);transition:transform .3s cubic-bezier(.2,.8,.2,1);font-family:Geist,system-ui,sans-serif}' +
    '.sd-fundo.on .sd-caixa{transform:none}.sd-x{position:absolute;right:10px;top:8px;width:36px;height:36px;border:0;background:none;color:#a1a1aa;font-size:26px;cursor:pointer}' +
    '.sd-pre{display:inline-block;font-size:11px;font-weight:700;letter-spacing:.14em;color:#E0A84A;background:rgba(224,168,74,.12);border-radius:99px;padding:5px 10px}' +
    '.sd-caixa h2{font-size:23px;line-height:1.2;margin:12px 0 8px;letter-spacing:-.01em}.sd-caixa p{font-size:15px;line-height:1.5;color:#c9c9d1;margin:0 0 16px}.sd-caixa p b{color:#fff}' +
    '.sd-pdf{display:flex;align-items:center;gap:12px;text-decoration:none;color:#111;background:linear-gradient(180deg,#F2D27A,#E0A84A);border-radius:14px;padding:14px 16px;font-weight:700;font-size:16px}' +
    '.sd-cap{display:grid;place-items:center;width:38px;height:44px;border-radius:7px;background:#111;color:#F2D27A;font-size:11px;font-weight:800}' +
    '.sd-volta{display:block;width:100%;margin-top:10px;padding:12px;border:1px solid rgba(255,255,255,.14);border-radius:12px;background:none;color:#e4e4e7;font:600 14.5px Geist,system-ui;cursor:pointer}'
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st)
})()
