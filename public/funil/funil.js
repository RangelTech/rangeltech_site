// Funis do Instagram (spec 109). Sem framework.
// - [data-zap] + [data-msg] vira link do WhatsApp comercial com a mensagem pronta (e a origem do anúncio).
// - Links de checkout e de páginas internas levam as UTMs junto.
// - <body data-pixel="ID"> liga o Pixel da Meta (PageView, Lead no clique do WhatsApp, InitiateCheckout no checkout).
const ZAP = '5562999671998'
const q = new URLSearchParams(location.search)
const origem = q.get('utm_campaign') || q.get('utm_source') || ''
const pixel = document.body.dataset.pixel
if (pixel) {
  !function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js')
  fbq('init', pixel); fbq('track', 'PageView')
}
const evento = (nome, dados) => { try { if (window.fbq) fbq('track', nome, dados || {}) } catch (e) {} }

function linkZap(a) {
  const msg = (a.dataset.msg || 'Oi Lucas! Vim pelo Instagram.') + (origem ? ` (${origem})` : '')
  a.href = `https://wa.me/${ZAP}?text=${encodeURIComponent(msg)}`
  a.target = '_blank'; a.rel = 'noopener'
  a.addEventListener('click', () => evento('Contact'))
}
document.querySelectorAll('[data-zap]').forEach(linkZap)

if (location.search) {
  document.querySelectorAll('a[href^="/"], a[href*="rangeltech.net"], a[href*="pay.cakto.com.br"]').forEach((a) => {
    if (a.dataset.zap !== undefined) return
    try {
      const u = new URL(a.getAttribute('href'), location.origin)
      q.forEach((v, k) => { if (k.startsWith('utm_') || k === 'src' || k === 'fbclid') u.searchParams.set(k, v) })
      a.href = u.toString()
    } catch (e) {}
  })
}
document.querySelectorAll('a[href*="/checkout/"], a[href*="pay.cakto.com.br"]').forEach((a) => a.addEventListener('click', () => evento('InitiateCheckout')))

const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('vis'); io.unobserve(e.target) } }), { threshold: 0.12 })
document.querySelectorAll('.rev').forEach((el) => io.observe(el))
document.querySelectorAll('[data-ano]').forEach((el) => (el.textContent = new Date().getFullYear()))

// ---------------- Diagnóstico (quiz de 2 minutos) ----------------
const quiz = document.getElementById('quiz')
if (quiz) {
  const passos = [...quiz.querySelectorAll('.passo')]
  const barra = quiz.querySelector('.barra i')
  const resp = {}
  let i = 0
  const mostra = (n, rolar = true) => {
    i = n
    passos.forEach((p, k) => p.classList.toggle('ativo', k === n))
    barra.style.width = `${Math.round((n / (passos.length - 1)) * 100)}%`
    if (rolar && quiz.getBoundingClientRect().top < 72) quiz.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
  quiz.querySelectorAll('.op').forEach((b) => b.addEventListener('click', () => {
    const p = b.closest('.passo')
    p.querySelectorAll('.op').forEach((o) => o.classList.remove('sel'))
    b.classList.add('sel')
    resp[p.dataset.chave] = { texto: b.textContent.trim(), valor: Number(b.dataset.v || 0) }
    setTimeout(() => mostra(i + 1), 180)
  }))
  quiz.querySelectorAll('[data-voltar]').forEach((b) => b.addEventListener('click', () => mostra(Math.max(0, i - 1))))
  const fim = quiz.querySelector('[data-fim]')
  fim?.addEventListener('click', () => {
    const nome = quiz.querySelector('#d-nome').value.trim()
    const empresa = quiz.querySelector('#d-empresa').value.trim()
    if (!nome || !empresa) { quiz.querySelector('#d-erro').hidden = false; return }
    // Estimativa conservadora: pessoas no manual x horas/semana repetitivas x custo/hora x 4,3 semanas x 70% automatizável
    const pessoas = resp.pessoas?.valor || 2
    const horas = resp.horas?.valor || 10
    const custoHora = resp.salario?.valor || 18
    const mes = Math.round((pessoas * horas * custoHora * 4.3 * 0.7) / 100) * 100
    const fmt = (v) => v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 })
    quiz.querySelector('[data-perda]').textContent = fmt(mes)
    quiz.querySelector('[data-perda-ano]').textContent = fmt(mes * 12)
    const linhas = Object.entries(resp).map(([k, v]) => `• ${quiz.querySelector(`[data-chave="${k}"] h3`).textContent.trim()} ${v.texto}`)
    const msg = `Oi Lucas! Fiz o diagnóstico no site.\nNome: ${nome}\nEmpresa: ${empresa}\n${linhas.join('\n')}\nEstimativa de perda no manual: ${fmt(mes)}/mês.\nQuero marcar meu diagnóstico de 30 minutos.`
    const a = quiz.querySelector('[data-enviar]')
    a.href = `https://wa.me/${ZAP}?text=${encodeURIComponent(msg + (origem ? ` (${origem})` : ''))}`
    a.addEventListener('click', () => evento('Lead', { value: mes, currency: 'BRL' }), { once: true })
    evento('CompleteRegistration')
    mostra(passos.length - 1)
  })
  mostra(0, false)
}

// Download de isca gratuita conta como Lead
document.querySelectorAll('[data-lead]').forEach(a => a.addEventListener('click', () => evento('Lead', { content_name: document.title })))

// Lightbox para ampliar prints de prova social
const zooms = document.querySelectorAll('[data-zoom]')
if (zooms.length) {
  const lb = document.createElement('div')
  lb.className = 'lightbox'
  lb.setAttribute('role', 'dialog')
  lb.setAttribute('aria-modal', 'true')
  lb.innerHTML = '<button type="button" class="fechar" aria-label="Fechar">✕</button><img alt="">'
  document.body.appendChild(lb)
  const lbImg = lb.querySelector('img')
  const lbClose = lb.querySelector('.fechar')
  let ultimo = null
  const fecha = () => { lb.classList.remove('aberto'); lbImg.removeAttribute('src'); ultimo?.focus() }
  zooms.forEach((b) => b.addEventListener('click', () => {
    ultimo = b
    lbImg.src = b.dataset.zoom
    lbImg.alt = b.querySelector('img')?.alt || ''
    lb.classList.add('aberto')
    lbClose.focus()
  }))
  lbClose.addEventListener('click', fecha)
  lb.addEventListener('click', (e) => { if (e.target === lb) fecha() })
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && lb.classList.contains('aberto')) fecha() })
}
