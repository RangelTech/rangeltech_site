(() => {
  const itens = document.querySelectorAll(".surge");
  if (!("IntersectionObserver" in window)) { itens.forEach((e) => e.classList.add("visivel")); return; }
  const obs = new IntersectionObserver((entradas) => {
    entradas.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("visivel"); obs.unobserve(e.target); } });
  }, { rootMargin: "0px 0px -8% 0px" });
  itens.forEach((e) => obs.observe(e));
})();
