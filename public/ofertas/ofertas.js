// Páginas de venda (spec 103). Números de WhatsApp de cada vendedor: troque aqui quando o chip de cada um estiver conectado
// no painel do Atende AI (foto-pro / astral-zap / video-zap .rangeltech.net). Até lá, tudo cai no WhatsApp comercial da Rangel Tech.
const ZAP = {
  comercial: '5562999671998',
  foto: '5562999671998',
  astral: '5562999671998',
  video: '5562999671998',
  nota: '5562999671998',
  recepcionista: '5562999671998',
}

// [data-zap="foto"] + [data-msg="texto"] vira link do WhatsApp com a mensagem pronta (e a origem do anúncio, se houver)
const q = new URLSearchParams(location.search)
const origem = q.get('utm_campaign') || q.get('utm_source') || ''
document.querySelectorAll('[data-zap]').forEach((a) => {
  const num = ZAP[a.dataset.zap] || ZAP.comercial
  const msg = (a.dataset.msg || 'Oi! Vim pelo site.') + (origem ? ` (${origem})` : '')
  a.href = `https://wa.me/${num}?text=${encodeURIComponent(msg)}`
  a.target = '_blank'; a.rel = 'noopener'
})
// links de checkout levam as UTMs junto (a Cakto registra a origem da venda)
document.querySelectorAll('a[href*="pay.cakto.com.br"]').forEach((a) => {
  if (!location.search) return
  const u = new URL(a.href); q.forEach((v, k) => { if (k.startsWith('utm_') || k === 'src') u.searchParams.set(k, v) }); a.href = u.toString()
})
const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('vis'); io.unobserve(e.target) } }), { threshold: 0.12 })
document.querySelectorAll('.rev').forEach((el) => io.observe(el))
document.querySelectorAll('[data-ano]').forEach((el) => (el.textContent = new Date().getFullYear()))
