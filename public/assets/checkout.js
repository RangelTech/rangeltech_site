// Checkout transparente da loja (molde do Viralizaí): o pagamento acontece nesta página, pela API da Cakto (/api/checkout/...).
// O cartão é tokenizado no navegador pelo SDK da Cakto (número e CVV nunca vão ao nosso servidor); o Pix volta como QR e copia e cola.
(function () {
  var raiz = document.querySelector('.ck')
  if (!raiz) return
  var produto = raiz.getAttribute('data-produto')
  var $ = function (id) { return document.getElementById(id) }
  var dig = function (s) { return String(s || '').replace(/\D/g, '') }
  var brl = function (v) { return 'R$ ' + Number(v).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) }
  var dados = null, sdk = null, metodo = null, tempo = null

  var fp = ''
  try { fp = localStorage.getItem('rt_fp') || '' } catch (e) {}
  if (!fp) {
    fp = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random().toString(16).slice(2)).replace(/[^\w-]/g, '')
    try { localStorage.setItem('rt_fp', fp) } catch (e) {}
  }

  function msg(t) { var m = $('ck-msg'); m.textContent = t || ''; m.hidden = !t }
  function mostrar(v) { ['ck-v-form', 'ck-v-pix', 'ck-v-ok'].forEach(function (id) { $(id).hidden = id !== v }) }

  // Luhn: número de cartão com dígito verificador errado nem chega à Cakto
  function luhn(n) {
    var s = 0, dobra = false
    for (var i = n.length - 1; i >= 0; i--) { var d = +n[i]; if (dobra) { d *= 2; if (d > 9) d -= 9 } s += d; dobra = !dobra }
    return n.length >= 13 && s % 10 === 0
  }

  function atualizarTotal() {
    if (!dados) return
    var taxa = dados.taxa_servico || 0, total = dados.valor, botao = $('ck-botao')
    if (metodo === 'credit_card') {
      var n = +($('ck-parc').value || 1), op = dados.parcelas.filter(function (p) { return p.n === n })[0]
      if (op) total = op.total
      botao.textContent = n > 1 ? 'Pagar ' + n + 'x de ' + brl(op.parcela) : 'Pagar ' + brl(total + taxa)
    } else {
      botao.textContent = 'Gerar o Pix de ' + brl(total + taxa)
    }
    $('ck-total').textContent = brl(total + taxa)
    $('ck-taxa').hidden = !taxa
    $('ck-taxa').textContent = 'Inclui ' + brl(taxa) + ' de taxa de serviço da plataforma de pagamento.'
  }

  function escolher(m) {
    metodo = m
    document.querySelectorAll('.ck-abas button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-m') === m)) })
    $('ck-cartao').hidden = m !== 'credit_card'
    msg(''); atualizarTotal()
  }
  document.querySelectorAll('.ck-abas button').forEach(function (b) { b.addEventListener('click', function () { escolher(b.getAttribute('data-m')) }) })
  $('ck-parc').addEventListener('change', atualizarTotal)

  function mascara(id, f) { var el = $(id); el.addEventListener('input', function () { el.value = f(dig(el.value)) }) }
  mascara('ck-whats', function (d) { return d.slice(0, 11).replace(/(\d{2})(\d)/, '($1) $2').replace(/(\d{5})(\d{1,4})$/, '$1-$2') })
  mascara('ck-doc', function (d) {
    d = d.slice(0, 14)
    if (d.length <= 11) return d.replace(/(\d{3})(\d)/, '$1.$2').replace(/(\d{3})(\d)/, '$1.$2').replace(/(\d{3})(\d{1,2})$/, '$1-$2')
    return d.replace(/(\d{2})(\d)/, '$1.$2').replace(/(\d{3})(\d)/, '$1.$2').replace(/(\d{3})(\d)/, '$1/$2').replace(/(\d{4})(\d{1,2})$/, '$1-$2')
  })
  mascara('ck-cnum', function (d) { return d.slice(0, 19).replace(/(\d{4})(?=\d)/g, '$1 ') })
  mascara('ck-cval', function (d) { return d.slice(0, 4).replace(/(\d{2})(\d)/, '$1/$2') })
  mascara('ck-ccvv', function (d) { return d.slice(0, 4) })
  $('ck-copiar').addEventListener('click', function () {
    var c = $('ck-copia')
    if (navigator.clipboard) navigator.clipboard.writeText(c.value).then(function () { $('ck-copiar').textContent = 'Copiado!' }, function () { c.select() })
    else c.select()
  })

  var q = new URLSearchParams(location.search)
  if (q.get('email')) $('ck-email').value = q.get('email')
  if (q.get('nome')) $('ck-nome').value = q.get('nome')

  fetch('/api/checkout/' + produto).then(function (r) { return r.ok ? r.json() : Promise.reject() }).then(function (j) {
    dados = j
    var sel = $('ck-parc')
    sel.innerHTML = j.parcelas.map(function (p) {
      return '<option value="' + p.n + '">' + p.n + 'x de ' + brl(p.parcela) + (p.n === 1 ? ' (à vista)' : '') + '</option>'
    }).join('')
    $('ck-parc-campo').hidden = j.parcelas.length < 2
    if (j.sdk_client_id && window.Cakto) {
      try { sdk = new Cakto.CaktoSDK({ client_id: j.sdk_client_id }); sdk.initAntifraud() } catch (e) { sdk = null }
    }
    escolher(j.metodos[0])
    if (!j.ativo) msg('O pagamento está indisponível agora. Tente de novo em instantes.')
  }).catch(function () { msg('Não consegui carregar o pagamento. Recarregue a página.') })

  function aprovado() {
    clearTimeout(tempo)
    $('ck-ok-email').textContent = $('ck-email').value.trim()
    mostrar('ck-v-ok'); raiz.scrollIntoView({ behavior: 'smooth' })
    try { sdk && sdk.cleanupAntifraud && sdk.cleanupAntifraud() } catch (e) {}
  }
  function acompanhar(id, inicio) {
    fetch('/api/checkout/status/' + id).then(function (r) { return r.json() }).then(function (s) {
      if (s.pago) return aprovado()
      if (s.recusado) { mostrar('ck-v-form'); return msg('O pagamento não foi aprovado. Confira os dados ou tente outra forma de pagamento.') }
      if (Date.now() - inicio < 40 * 60 * 1000) tempo = setTimeout(function () { acompanhar(id, inicio) }, 4000)
    }).catch(function () { tempo = setTimeout(function () { acompanhar(id, inicio) }, 6000) })
  }

  $('ck-form').addEventListener('submit', function (e) {
    e.preventDefault(); msg('')
    if (!dados) return msg('Não consegui carregar o pagamento. Recarregue a página.')
    var cliente = { nome: $('ck-nome').value.trim(), email: $('ck-email').value.trim(), whatsapp: $('ck-whats').value, documento: $('ck-doc').value }
    if (cliente.nome.split(/\s+/).length < 2) return msg('Escreva o nome completo.')
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(cliente.email)) return msg('Confira o e-mail.')
    if (dig(cliente.whatsapp).length < 10) return msg('Confira o WhatsApp com DDD.')
    var nd = dig(cliente.documento).length
    if (nd !== 11 && nd !== 14) return msg('Confira o CPF ou CNPJ.')
    if (!$('ck-aceite').checked) return msg('Para continuar, marque que leu e aceita a Política de privacidade.')
    var corpo = { metodo: metodo, cliente: cliente, fingerprint: fp, parcelas: +($('ck-parc').value || 1) }
    var b = $('ck-botao'), t0 = b.textContent
    b.disabled = true; b.textContent = 'Processando…'
    var antes = Promise.resolve()
    if (metodo === 'credit_card') {
      if (!sdk) { b.disabled = false; b.textContent = t0; return msg('O pagamento com cartão não carregou. Recarregue a página ou pague com Pix.') }
      var val = $('ck-cval').value.split('/'), n = dig($('ck-cnum').value), cvv = dig($('ck-ccvv').value)
      if (!luhn(n) || !val[0] || !val[1] || cvv.length < 3) { b.disabled = false; b.textContent = t0; return msg('Confira os dados do cartão.') }
      antes = sdk.createToken({ holderName: $('ck-cnome').value.trim() || cliente.nome, cardNumber: n, cvv: cvv, expMonth: val[0].padStart(2, '0'), expYear: val[1] })
        .then(function (tk) {
          corpo.card_token = tk.cardToken || tk.token || ''
          return sdk.completeAntifraudProfile()
        }).then(function () { corpo.antifraude = sdk.getAntifraudReference() })
    }
    antes.then(function () {
      return fetch('/api/checkout/' + produto + '/pagar', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) })
    }).then(function (r) {
      return r.json().catch(function () { return {} }).then(function (j) { return { ok: r.ok, j: j } })
    }).then(function (r) {
      var j = r.j
      if (!r.ok) throw new Error(typeof j.detail === 'string' ? j.detail : 'Não deu para concluir o pagamento. Tente de novo.')
      if (j.status === 'paid' || j.status === 'authorized') return aprovado()
      if (j.pix) {
        $('ck-qr').innerHTML = j.pix.qr_svg; $('ck-copia').value = j.pix.copia_e_cola
        mostrar('ck-v-pix'); raiz.scrollIntoView({ behavior: 'smooth' })
        return acompanhar(j.id, Date.now())
      }
      if (['declined', 'refused'].indexOf(j.status) >= 0) throw new Error('O banco não aprovou esse cartão. Confira os dados, tente outro cartão ou pague com Pix.')
      if (j.id) { msg('Pagamento em análise. Avisamos por e-mail assim que for aprovado.'); return acompanhar(j.id, Date.now()) }
      throw new Error('Não deu para concluir o pagamento. Tente de novo.')
    }).catch(function (err) {
      msg(err && err.message ? err.message : 'Não deu para concluir o pagamento. Tente de novo.')
    }).then(function () { b.disabled = false; if (b.textContent === 'Processando…') atualizarTotal() })
  })
})()
