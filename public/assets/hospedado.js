// Assinaturas (Gesthor e acompanhamento mensal): a página da Cakto cuida do teste grátis, da renovação e do cancelamento.
// Aqui: leva nome, e-mail e WhatsApp já preenchidos, guarda a origem e, na volta, mostra a condição que só existe nesta tela.
(function () {
  var p = document.querySelector('[data-hospedado]'), b = document.getElementById('ck-hosp')
  if (!p || !b) return
  var q = new URLSearchParams(location.search), raiz = document.querySelector('.ck'), slug = raiz.getAttribute('data-produto')
  var u = new URLSearchParams()
  ;[['nome', 'name'], ['email', 'email'], ['w', 'phone']].forEach(function (k) { if (q.get(k[0])) u.set(k[1], q.get(k[0])) })
  q.forEach(function (v, k) { if (k.indexOf('utm_') === 0) u.set(k, v) })
  if (u.toString()) b.href = p.getAttribute('data-hospedado') + '?' + u.toString()
  b.target = '_blank'
  b.addEventListener('click', function () {
    try { window.rt && rt('InitiateCheckout', { produto: slug, value: +p.getAttribute('data-valor'), currency: 'BRL' }, { servidor: true }) } catch (e) {}
    if (slug.indexOf('gesthor') !== 0 || document.getElementById('ck-hosp-pos')) return
    fetch('/assets/pos.json').then(function (r) { return r.json() }).then(function (j) {
      var o = j.pos['mentoria-whatsapp']; if (!o) return
      var d = document.createElement('div'); d.className = 'ck-pos'; d.id = 'ck-hosp-pos'
      var brl = function (v) { return 'R$ ' + v.toLocaleString('pt-BR') }
      d.innerHTML = '<span class="ck-tipo">Só nesta tela</span><h3>Quer que eu monte isso com você?</h3><p>' + o.t + '</p><p class="ck-pos-preco"><s>' + brl(o.de) + '</s> <b>' + brl(o.v) + '</b></p>' +
        '<a class="botao botao-primario ck-botao" href="/checkout/mentoria-whatsapp-pos/?' + location.search.replace(/^\?/, '') + '">Quero a mentoria por ' + brl(o.v) + '</a>'
      b.parentNode.appendChild(d)
    }).catch(function () {})
  })
})()
