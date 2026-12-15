// Páginas de venda (spec 103). Cada robô vendedor (Foto Pro, Astral, Vídeo) informa o número do chip conectado agora em
// <host>/api/publico/vendedor; sem chip conectado, o botão cai no WhatsApp comercial da Rangel Tech.
const ZAP = { comercial: '5562999671998' }
const ROBO = { foto: 'https://foto-pro.rangeltech.net', astral: 'https://astral-zap.rangeltech.net', video: 'https://video-zap.rangeltech.net' }

// [data-zap="foto"] + [data-msg="texto"] vira link do WhatsApp com a mensagem pronta (e a origem do anúncio, se houver)
const q = new URLSearchParams(location.search)
const origem = q.get('utm_campaign') || q.get('utm_source') || ''
function linkZap(a, num) {
  const msg = (a.dataset.msg || 'Oi! Vim pelo site.') + (origem ? ` (${origem})` : '')
  a.href = `https://wa.me/${num}?text=${encodeURIComponent(msg)}`
  a.target = '_blank'; a.rel = 'noopener'
}
const botoes = [...document.querySelectorAll('[data-zap]')]
botoes.forEach((a) => linkZap(a, ZAP[a.dataset.zap] || ZAP.comercial))
new Set(botoes.map((a) => a.dataset.zap).filter((m) => ROBO[m])).forEach((m) => {
  fetch(`${ROBO[m]}/api/publico/vendedor`).then((r) => r.json()).then((j) => {
    if (/^\d{10,15}$/.test(j.numero || '')) botoes.filter((a) => a.dataset.zap === m).forEach((a) => linkZap(a, j.numero))
  }).catch(() => {})
})
// links de checkout levam as UTMs junto (a Cakto registra a origem da venda)
document.querySelectorAll('a[href*="pay.cakto.com.br"]').forEach((a) => {
  if (!location.search) return
  const u = new URL(a.href); q.forEach((v, k) => { if (k.startsWith('utm_') || k === 'src') u.searchParams.set(k, v) }); a.href = u.toString()
})
const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('vis'); io.unobserve(e.target) } }), { threshold: 0.12 })
document.querySelectorAll('.rev').forEach((el) => io.observe(el))
document.querySelectorAll('[data-ano]').forEach((el) => (el.textContent = new Date().getFullYear()))
