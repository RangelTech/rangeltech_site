// Checkout transparente da loja (molde do Viralizaí): o pagamento acontece nesta página, pela API da Cakto (/api/checkout/...).
// O cartão é tokenizado no navegador pelo SDK da Cakto (número e CVV nunca vão ao nosso servidor); o Pix volta como QR e copia e cola.
(function () {
  var raiz = document.querySelector('.ck')
  if (!raiz) return
  var base = raiz.getAttribute('data-produto'), produto = base, bumpSlug = raiz.getAttribute('data-bump'), posSlug = raiz.getAttribute('data-pos')
  var cache = {}, cobrado = base, ultimoCliente = null
  var rastro = function (nome, d) {
    try { window.rt && rt(nome, Object.assign({ produto: produto }, d || {}), { servidor: nome === 'InitiateCheckout' }) } catch (e) {}
  }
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
  if (q.get('w')) { $('ck-whats').value = q.get('w'); $('ck-whats').dispatchEvent(new Event('input')) }

  function carregar(slug) {
    if (cache[slug]) return Promise.resolve(cache[slug])
    return fetch('/api/checkout/' + slug).then(function (r) { return r.ok ? r.json() : Promise.reject() }).then(function (j) { cache[slug] = j; return j })
  }
  function aplicar(j) {
    dados = j
    var sel = $('ck-parc')
    sel.innerHTML = j.parcelas.map(function (p) {
      return '<option value="' + p.n + '">' + p.n + 'x de ' + brl(p.parcela) + (p.n === 1 ? ' (à vista)' : '') + '</option>'
    }).join('')
    $('ck-parc-campo').hidden = j.parcelas.length < 2
    if (!sdk && j.sdk_client_id && window.Cakto) {
      try { sdk = new Cakto.CaktoSDK({ client_id: j.sdk_client_id }); sdk.initAntifraud() } catch (e) { sdk = null }
    }
    escolher(metodo && j.metodos.indexOf(metodo) >= 0 ? metodo : j.metodos[0])
    if (!j.ativo) msg('O pagamento está indisponível agora. Tente de novo em instantes.')
  }
  carregar(base).then(function (j) { if (produto === base) aplicar(j); rastro('InitiateCheckout', { value: j.valor, currency: 'BRL' }) })
    .catch(function () { msg('Não consegui carregar o pagamento. Recarregue a página.') })
  if (bumpSlug) carregar(bumpSlug).catch(function () {})
  var caixaBump = $('ck-bump')
  if (caixaBump) caixaBump.addEventListener('change', function () {
    var alvo = caixaBump.checked ? bumpSlug : base
    produto = alvo
    carregar(alvo).then(function (j) { if (produto === alvo) aplicar(j) }).catch(function () { msg('Não consegui carregar o pagamento. Recarregue a página.') })
    rastro(caixaBump.checked ? 'bump_marcado' : 'bump_desmarcado')
  })
  // vindo do chat Raio-X com a caixinha marcada: já abre com o bump
  if (caixaBump && q.get('bump') === '1' && !caixaBump.checked) { caixaBump.checked = true; caixaBump.dispatchEvent(new Event('change')) }

  // bumps múltiplos: cada combinação marcada é um combo com oferta própria (spec 111 §19.5)
  var combos = {}
  try { combos = JSON.parse(raiz.getAttribute('data-combos') || '{}') } catch (e) {}
  var caixas = [].slice.call(document.querySelectorAll('.ck-bumps input[data-k]'))
  var leve3 = $('ck-leve3')
  function alvoCombo() {
    var ks = caixas.filter(function (c) { return c.checked }).map(function (c) { return c.getAttribute('data-k') })
    if (!ks.length) return base
    if (ks.length === caixas.length && combos.tudo) return combos.tudo  // §22: os 3 marcados = preço com desconto
    return combos[ks.join('-')] || base
  }
  function trocaCombo(k, marcou) {
    if (leve3) leve3.checked = caixas.length > 0 && caixas.every(function (c) { return c.checked })
    var alvo = alvoCombo()  // resposta atrasada de uma combinação anterior não pode sobrescrever o total da atual
    produto = alvo
    carregar(alvo).then(function (j) { if (alvo === alvoCombo()) aplicar(j) }).catch(function () { if (alvo === alvoCombo()) msg('Não consegui carregar o pagamento. Recarregue a página.') })
    if (k) rastro(marcou ? 'bump_marcado' : 'bump_desmarcado', { bump: k })
  }
  caixas.forEach(function (c) { c.addEventListener('change', function () { trocaCombo(c.getAttribute('data-k'), c.checked) }) })
  if (leve3) leve3.addEventListener('change', function () {
    caixas.forEach(function (c) { c.checked = leve3.checked }); trocaCombo('leve3', leve3.checked)
  })
  // §22: troca para o pacote maior levando a origem (utm) junto
  var up = document.querySelector('[data-upgrade]')
  if (up) up.addEventListener('click', function () { rastro('upgrade_clicou', { de: base, para: up.getAttribute('data-upgrade') }); if (location.search) up.href = up.getAttribute('href') + location.search })
  var pedidos = (q.get('extras') || '').split(',').filter(Boolean)
  if (q.get('bump') === '1' && caixas[0]) pedidos.push(caixas[0].getAttribute('data-k'))
  if (pedidos.length) { caixas.forEach(function (c) { if (pedidos.indexOf(c.getAttribute('data-k')) >= 0) c.checked = true }); trocaCombo() }

  function entregas(id) {
    fetch('/api/checkout/status/' + id + '?p=' + encodeURIComponent(cobrado)).then(function (r) { return r.json() }).then(function (s) {
      var e = s.entregas || [], box = $('ck-entregas')
      if (!e.length) return
      box.innerHTML = e.map(function (x) { return '<a href="' + x.url + '" target="_blank" rel="noopener">' + x.nome + '<span>Baixar</span></a>' }).join('')
      box.hidden = false
    }).catch(function () {})
  }
  var pagoId = ''
  function aprovado(id) {
    if (id) pagoId = id
    if (pagoId) entregas(pagoId)
    rastro('Purchase', { value: dados ? dados.valor : 0, currency: 'BRL' })
    clearTimeout(tempo)
    $('ck-ok-email').textContent = $('ck-email').value.trim()
    mostrar('ck-v-ok'); raiz.scrollIntoView({ behavior: 'smooth' })
    if (window.rtPosInicia && !aprovado.feito) { aprovado.feito = 1; window.rtPosInicia() }
    try { sdk && sdk.cleanupAntifraud && sdk.cleanupAntifraud() } catch (e) {}
  }
  function acompanhar(id, inicio) {
    fetch('/api/checkout/status/' + id).then(function (r) { return r.json() }).then(function (s) {
      if (s.pago) return aprovado(id)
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
      ultimoCliente = corpo.cliente; cobrado = produto
      if (j.status === 'paid' || j.status === 'authorized') return aprovado(j.id)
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

  // spec 114: depois da compra: 1 upsell → (recusou) 1 downsell → recorrência → fim. Quem vê o quê vem do Raio-X (?pos=a,b&rec=c) ou de
  // regras.js (compra direta). Nada que a pessoa acabou de levar aparece de novo. Preço dessa tela é oferta própria da Cakto (<slug>-pos).
  var pos = $('ck-pos')
  if (pos) {
    var CAT = null
    fetch('/assets/pos.json').then(function (r) { return r.json() }).then(function (j) { CAT = j }).catch(function () {})
    var caixaPos = $('ck-pos-passo'), doRaiox = q.get('utm_source') === 'raiox', RG = window.RX_REGRAS
    var h = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c] }) }
    var real = function (v) { return 'R$ ' + Number(v).toLocaleString('pt-BR') }
    var mostraPasso = function (html) {
      $('ck-pos-pix').hidden = true; $('ck-pos-msg').hidden = true
      caixaPos.innerHTML = html; pos.hidden = false
      if (mostraPasso.n) pos.scrollIntoView({ behavior: 'smooth', block: 'start' })
      mostraPasso.n = 1
    }
    var principal = base.replace(/-pos$/, '')
    var levou = function () {
      return [principal].concat(caixas.filter(function (c) { return c.checked }).map(function (c) { return CAT.k[c.getAttribute('data-k')] || c.getAttribute('data-k') }))
    }
    var fim = function () {
      rastro('pos_convite', { de: base })
      mostraPasso(doRaiox ? '<span class="ck-tipo">Tudo certo</span><h3>Agora é comigo.</h3><p>O acesso já está no seu e-mail. Qualquer dúvida, me chama.</p><a class="botao botao-primario ck-botao" target="_blank" rel="noopener" href="https://wa.me/5562999671998?text=' + encodeURIComponent('Oi Lucas! Acabei de comprar no site e quero tirar uma dúvida.') + '">Falar no WhatsApp</a>'
        : '<span class="ck-tipo">Um convite</span><h3>Quer saber onde a IA devolve mais dinheiro para você?</h3><p>Faça o Raio-X: em 2 minutos você vê quanto está deixando na mesa e marca uma call de diagnóstico comigo, sem custo até domingo.</p><a class="botao botao-primario ck-botao" href="/diagnostico/?utm_source=checkout&amp;utm_medium=pos">Fazer o Raio-X grátis</a>')
    }
    var recorrencia = function () {
      var id = q.get('rec')
      // spec 123: a recorrência padrão é a comunidade; quem levou mentoria já tem a comunidade dentro
      if (id === null) id = /^(mentoria|software-house|acompanhamento|gesthor|comunidade)/.test(principal) ? '' : 'comunidade'
      var r = CAT.rec[id]
      if (!r || comprados.some(function (x) { return /^(mentoria|comunidade|acompanhamento)/.test(x) })) return fim()
      var u = new URLSearchParams(), c = ultimoCliente || {}
      if (r.l.indexOf('http') === 0) { u.set('name', c.nome || ''); u.set('email', c.email || ''); u.set('phone', dig(c.whatsapp)) }
      u.set('utm_source', 'checkout'); u.set('utm_medium', 'recorrencia')
      rastro('pos_viu', { oferta: id, passo: 3 })
      mostraPasso('<span class="ck-tipo">Para usar todo dia</span><h3>' + h(r.h) + '</h3><p>' + h(r.t) + '</p><p class="ck-pos-preco"><b>' + h(r.p) + '</b> ' + h(r.u) + '</p>' +
        '<a class="botao botao-primario ck-botao" id="ck-rec" target="_blank" rel="noopener" href="' + h(r.l + '?' + u.toString()) + '">' + h(r.c) + '</a><button class="ck-pos-nao" type="button">Agora não</button>')
      $('ck-rec').addEventListener('click', function () { rastro('pos_aceitou', { oferta: id }); setTimeout(fim, 1500) })
      caixaPos.querySelector('.ck-pos-nao').addEventListener('click', function () { rastro('pos_recusou', { oferta: id }); fim() })
    }
    var comprados = []
    var oferta = function (fila, i) {
      var s = fila[i], o = s && CAT.pos[s]
      if (!o) return recorrencia()
      var slug = s + '-pos', cartao = metodo === 'credit_card' && sdk
      rastro('pos_viu', { oferta: slug, passo: i + 1 })
      mostraPasso('<span class="ck-tipo">' + (i ? 'Última condição desta tela' : 'Preço só desta tela') + '</span><h3>' + h(o.h) + '</h3><p>' + h(o.t) + '</p>' +
        '<p class="ck-pos-preco">' + h(o.n) + '<br><s>' + real(o.de) + '</s> <b>' + real(o.v) + '</b></p>' +
        '<button class="botao botao-primario ck-botao ck-pos-sim" type="button">' + (cartao ? 'Quero por ' + real(o.v) + ' com 1 clique' : 'Quero por ' + real(o.v) + ' no Pix') + '</button>' +
        '<button class="ck-pos-nao" type="button">Não, obrigado</button><p class="ck-pos-fecha">Saindo desta tela, volta a ' + real(o.de) + '.</p>')
      var b = caixaPos.querySelector('.ck-pos-sim'), vivo = true
      if (cartao && o.v >= 300 && o.x > 1) carregar(slug).then(function (j) {
        var op = (j.parcelas || []).filter(function (p) { return p.n === o.x })[0]
        if (op && vivo && !b.disabled) { b.textContent = 'Quero em ' + o.x + 'x de ' + brl(op.parcela) + ' com 1 clique'; b.setAttribute('data-parc', o.x) }
      }).catch(function () {})
      caixaPos.querySelector('.ck-pos-nao').addEventListener('click', function () { vivo = false; rastro('pos_recusou', { oferta: slug }); oferta(fila, i + 1) })
      b.addEventListener('click', function () {
        var pm = $('ck-pos-msg'), t0 = b.textContent
        var erro = function (t) { pm.textContent = t; pm.hidden = false; b.disabled = false; b.textContent = t0 }
        if (!ultimoCliente) return erro('Recarregue a página e tente de novo.')
        b.disabled = true; b.textContent = 'Processando…'; pm.hidden = true
        rastro('pos_aceitou', { oferta: slug })
        var corpo = { metodo: metodo, cliente: ultimoCliente, fingerprint: fp, parcelas: +(b.getAttribute('data-parc') || 1) }
        var antes = Promise.resolve()
        if (cartao) {
          var val = $('ck-cval').value.split('/')
          antes = sdk.createToken({ holderName: $('ck-cnome').value.trim() || ultimoCliente.nome, cardNumber: dig($('ck-cnum').value), cvv: dig($('ck-ccvv').value),
            expMonth: (val[0] || '').padStart(2, '0'), expYear: val[1] || '' })
            .then(function (tk) { corpo.card_token = tk.cardToken || tk.token || ''; return sdk.completeAntifraudProfile() })
            .then(function () { corpo.antifraude = sdk.getAntifraudReference() })
        } else corpo.metodo = 'pix'
        antes.then(function () {
          return fetch('/api/checkout/' + slug + '/pagar', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) })
        }).then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j } }) }).then(function (r) {
          var j = r.j
          if (!r.ok) return erro(typeof j.detail === 'string' ? j.detail : 'Não deu certo. Tente de novo.')
          var feito = function () {
            if (!vivo) return
            vivo = false; comprados.push(s); rastro('Purchase', { oferta: slug, value: o.v, currency: 'BRL' })
            mostraPasso('<h3>Pronto, está incluído!</h3><p>A confirmação chega no seu e-mail.</p>')
            setTimeout(recorrencia, 2200)  // aceitou o upsell: pula o downsell
          }
          if (j.status === 'paid' || j.status === 'authorized') return feito()
          if (j.pix) {
            $('ck-pos-qr').innerHTML = j.pix.qr_svg; $('ck-pos-copia').value = j.pix.copia_e_cola; $('ck-pos-pix').hidden = false
            b.hidden = true
            var olha = function () {
              if (!vivo) return
              fetch('/api/checkout/status/' + j.id).then(function (x) { return x.json() }).then(function (st) { st.pago ? feito() : setTimeout(olha, 4000) })
                .catch(function () { setTimeout(olha, 6000) })
            }
            return olha()
          }
          erro('O banco não aprovou. Toque em "Não, obrigado" para seguir.')
        }).catch(function () { erro('Não deu certo. Tente de novo.') })
      })
    }
    $('ck-pos-copiar').addEventListener('click', function () {
      var c = $('ck-pos-copia')
      if (navigator.clipboard) navigator.clipboard.writeText(c.value).then(function () { $('ck-pos-copiar').textContent = 'Copiado!' }, function () { c.select() })
      else c.select()
    })
    window.rtPosInicia = function (vez) {
      if (!CAT || !RG) { if ((vez || 0) < 20) setTimeout(function () { window.rtPosInicia((vez || 0) + 1) }, 250); return }
      comprados = levou()
      var preco = {}; Object.keys(CAT.pos).forEach(function (s) { preco[s] = CAT.pos[s].de })
      var pref = (q.get('pos') || '').split(',').filter(function (s) { return CAT.pos[s] })
      if (pref.length < 2) pref = RG.posLoja(principal, CAT.preco)
      oferta(RG.cadeia(comprados, pref, preco), 0)
    }
  }
})()
