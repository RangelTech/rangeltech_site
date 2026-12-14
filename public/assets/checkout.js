// Checkout próprio: confere nome, e-mail e aceite e abre o pagamento da Cakto dentro da página (iframe),
// já com nome e e-mail preenchidos. Pix e cartão são processados pela Cakto.
(function () {
  var raiz = document.querySelector('.ck')
  var form = document.getElementById('ck-form')
  if (!raiz || !form) return
  var oferta = raiz.getAttribute('data-oferta')
  var $ = function (id) { return document.getElementById(id) }

  function msg(t) { var m = $('ck-msg'); m.textContent = t || ''; m.hidden = !t }

  function urlPagamento(nome, email) {
    var u = new URL('https://pay.cakto.com.br/' + oferta)
    if (email) u.searchParams.set('email', email)
    if (nome) u.searchParams.set('name', nome)
    // mantém as UTMs da campanha que trouxe a pessoa
    new URLSearchParams(location.search).forEach(function (v, k) { if (/^utm_/.test(k)) u.searchParams.set(k, v) })
    return u.toString()
  }

  var q = new URLSearchParams(location.search)
  if (q.get('email')) $('ck-email').value = q.get('email')
  if (q.get('nome')) $('ck-nome').value = q.get('nome')

  form.addEventListener('submit', function (e) {
    e.preventDefault(); msg('')
    var nome = $('ck-nome').value.trim(), email = $('ck-email').value.trim()
    if (nome.length < 3) return msg('Informe o seu nome completo.')
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return msg('Informe um e-mail válido.')
    if (!$('ck-aceite').checked) return msg('Para continuar, marque que leu e aceita a Política de privacidade.')
    var url = urlPagamento(nome, email)
    $('ck-iframe').src = url
    $('ck-aba').href = url
    $('ck-vazio').hidden = true
    $('ck-quadro').hidden = false
    form.querySelectorAll('input,button').forEach(function (x) { x.disabled = true })
    $('ck-botao').textContent = matchMedia('(max-width: 900px)').matches ? 'Pagamento aberto abaixo' : 'Pagamento aberto ao lado'
    if (matchMedia('(max-width: 900px)').matches) $('ck-quadro').scrollIntoView({ behavior: 'smooth', block: 'start' })
  })
})()
