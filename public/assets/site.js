(() => {
  // entrada suave dos blocos
  const itens = document.querySelectorAll(".surge");
  if ("IntersectionObserver" in window) {
    const obs = new IntersectionObserver((entradas) => {
      entradas.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("visivel"); obs.unobserve(e.target); } });
    }, { rootMargin: "0px 0px -8% 0px" });
    itens.forEach((e) => obs.observe(e));
  } else itens.forEach((e) => e.classList.add("visivel"));

  // menu no celular
  const botao = document.querySelector(".abrir-menu");
  const menu = document.getElementById("menu");
  if (botao && menu) {
    botao.addEventListener("click", () => {
      const aberto = menu.classList.toggle("aberto");
      if (aberto) menu.style.top = document.querySelector(".topo").getBoundingClientRect().bottom + "px";
      botao.setAttribute("aria-expanded", String(aberto));
      document.body.style.overflow = aberto ? "hidden" : "";
    });
    menu.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => {
      menu.classList.remove("aberto"); botao.setAttribute("aria-expanded", "false"); document.body.style.overflow = "";
    }));
  }

  // formulário de contato: monta a mensagem e abre o WhatsApp comercial
  const form = document.getElementById("form-contato");
  if (form) {
    form.addEventListener("submit", (ev) => {
      ev.preventDefault();
      const d = Object.fromEntries(new FormData(form));
      const erro = document.getElementById("erro-form");
      if (!d.nome?.trim() || !d.email?.trim() || !d.mensagem?.trim()) { erro.hidden = false; return; }
      erro.hidden = true;
      const texto = [
        "Olá, vim pelo site da Rangel Tech.",
        `Nome: ${d.nome}`,
        d.empresa ? `Empresa: ${d.empresa}` : "",
        `E-mail: ${d.email}`,
        d.telefone ? `Telefone: ${d.telefone}` : "",
        `Interesse: ${d.interesse}`,
        "",
        d.mensagem,
      ].filter((l, i, a) => l !== "" || a[i - 1] !== "").join("\n");
      window.open("https://wa.me/5562999671998?text=" + encodeURIComponent(texto), "_blank", "noopener");
    });
  }
})();

// landing de produto: barra de compra aparece depois que o topo sai da tela
(() => {
  const barra = document.querySelector(".barra-compra");
  const hero = document.querySelector(".lp-hero");
  if (!barra || !hero) return;
  new IntersectionObserver(([e]) => barra.classList.toggle("visivel", !e.isIntersecting)).observe(hero);
})();
