"""Landing de venda de cada item da loja, em /loja/<slug>/ (spec 112 §6.9). Um molde só; o texto vem de loja_dores.D.

Ordem da página: dor e preço -> hoje x com isso -> prova real -> o que é e o que você recebe (explícito) -> quanto custa
continuar igual -> por dentro (telas, guia, skills) -> kit -> oferta e garantia -> perguntas. Botão fixo no celular.
"""
from __future__ import annotations

import json
import urllib.parse

import loja as J
import loja_bumps as B
import loja_dados as L
from loja_dores import D, PROVAS
from loja_pare import DOR, JA_ESTA_AQUI, PARE

e, ic, brl = J.e, J.ic, J.brl
GARANTIA = "Leu, testou e não era para você? Peça em até 7 dias e o dinheiro volta, sem pergunta."
INSTALA = "até 5 dias úteis"
# a barra fixa do celular só aparece depois que o botão do topo sai da tela
JS_FIXO = ("var f=document.getElementById('fixo'),b=document.querySelector('.lp-b');"
           "if(f&&b&&window.IntersectionObserver)new IntersectionObserver(function(x){f.classList.toggle('on',!x[0].isIntersecting&&x[0].boundingClientRect.top<0)}).observe(b);"
           "else if(f)f.classList.add('on');")


def zap(texto: str) -> str:
    return J.WA + "?text=" + urllib.parse.quote(texto)


# ------------------------------------------------------------------------------------------------ blocos
def prova_html(k: str) -> str:
    x = PROVAS[k]
    if x.get("cit"):
        return f'<figure class="pr pr-c"><blockquote>“{e(x["cit"])}”</blockquote><figcaption><b>{e(x["t"])}</b>{e(x["s"])}</figcaption></figure>'
    if x.get("num"):
        return f'<figure class="pr pr-n"><strong>{e(x["num"])}</strong><figcaption><b>{e(x["t"])}</b>{e(x["s"])}</figcaption></figure>'
    fonte = f'<source media="(max-width:640px)" srcset="{x["cel"]}">' if x.get("cel") else ""
    return (f'<figure class="pr"><picture>{fonte}<img src="{x["img"]}" alt="{e(x["t"])}" loading="lazy"></picture>'
            f'<figcaption><b>{e(x["t"])}</b>{e(x["s"])}</figcaption></figure>')


def numeros_html() -> str:
    return ('<div class="nums"><div><b>12 anos</b>em dados e IA</div><div><b>21</b>empresas</div><div><b>61</b>mentorados</div><div><b>25</b>estados</div></div>')


def provas_secao(chaves: list, titulo: str = "Eu já fiz isso funcionar") -> str:
    figs = "".join(prova_html(k) for k in chaves)
    cls = "prs" + (" prs-2" if len(chaves) > 1 else "")
    return f'<section class="secao w-medio"><div class="secao-t"><h2>{e(titulo)}</h2></div><div class="{cls}">{figs}</div>{numeros_html()}</section>'


def antes_depois(pares: list) -> str:
    li = "".join(f'<div class="ad"><div class="ad-h"><span>Hoje</span><p>{e(a)}</p></div><div class="ad-c"><span>Com isso</span><p>{e(b)}</p></div></div>' for a, b in pares)
    return f'<section class="secao w-medio"><div class="secao-t"><h2>O que muda no seu dia</h2></div><div class="ads">{li}</div></section>'


def o_que_e(frase: str, sao: list, nao: list, passos: list) -> str:
    s = "".join(f"<li>{ic('check', 'i i-s')}{e(x)}</li>" for x in sao)
    n = "".join(f"<li>{ic('x', 'i i-s')}{e(x)}</li>" for x in nao)
    p = "".join(f"<li><span>{i}</span><div><b>{e(t)}</b>{e(d)}</div></li>" for i, (t, d) in enumerate(passos, 1))
    return (f'<section class="secao w-medio" id="o-que-e"><div class="secao-t"><h2>O que é, sem enrolação</h2></div><p class="texto">{e(frase)}</p>'
            f'<div class="duas"><div class="bloco"><h3>Você recebe</h3><ul class="lista">{s}</ul></div><div class="bloco bloco-n"><h3>Isto não é</h3><ul class="lista lista-n">{n}</ul></div></div>'
            f'<ol class="passos">{p}</ol></section>')


def telas_html(slug: str, telas: list) -> str:
    figs = "".join(f'<figure><img src="/img/produtos/{slug}/{n}.webp" alt="{e(t)}" width="1200" height="750" loading="lazy"><figcaption><b>{e(t)}</b>{e(d)}</figcaption></figure>' for n, t, d in telas)
    return f'<section class="secao w-medio"><div class="secao-t"><h2>As telas do sistema que você leva</h2><p>Nada de maquete: é o sistema rodando.</p></div><div class="telas">{figs}</div></section>'


def modulos_html(mods: list) -> str:
    def um(t: str, sub: str, itens: list) -> str:
        li = "".join(f"<li>{ic('check', 'i i-s')}{e(x)}</li>" for x in itens)
        return f'<details><summary>{e(t)}<small>{e(sub)}</small></summary><ul class="lista">{li}</ul></details>'
    cs = "".join(um(t, sub, itens) for _, t, sub, itens in mods)
    return f'<section class="secao w-medio"><div class="secao-t"><h2>O que ele já faz</h2><p>Toque para abrir cada parte.</p></div><div class="faq mods">{cs}</div></section>'


def guia_html(slug: str, p: dict) -> str:
    g = L.GUIAS.get(slug, {})
    caps = "".join(f"<li><span>{i:02d}</span>{e(c)}</li>" for i, c in enumerate(g.get("caps", []), 1))
    sk = g.get("skills", [])
    chips = "".join(f'<span class="chip chip-s">{e(s)}</span>' for s in sk)
    skills = (f'<details><summary>As {len(sk)} skills do pacote<small>Funcionam no Claude Code e no Codex</small></summary><div class="chips">{chips}</div></details>') if sk else ""
    previas = "".join(f'<img src="/loja/img/{slug}-p{k}.webp" alt="Página do guia {e(p["nome"])}" loading="lazy">' for k in (1, 2))
    para = "".join(f"<li>{ic('check', 'i i-s')}{e(x)}</li>" for x in p["para"])
    return (f'<section class="secao w-medio"><div class="secao-t"><h2>Por dentro do guia ({p["paginas"]} páginas)</h2><p>{e(g.get("titulo", ""))}</p></div>'
            f'<div class="previas">{previas}</div><div class="faq mods"><details><summary>Os {len(g.get("caps", []))} capítulos<small>Veja o índice completo</small></summary><ol class="caps">{caps}</ol></details>{skills}'
            f'<details><summary>Para quem é<small>E para quem rende mais</small></summary><ul class="lista">{para}</ul></details></div></section>')


def custo_html(t: str, d: str) -> str:
    return f'<section class="secao w-medio"><div class="custo"><span>Quanto custa continuar igual</span><h2>{e(t)}</h2><p>{e(d)}</p></div></section>'


def como_funciona(nome: str, skills: list, faz: str) -> str:
    """Pacote de habilidades explicado como conversa: você manda a IA aprender, ela aprende e continua aprendendo."""
    sk = ", ".join(skills[:4]) + (f" e mais {len(skills) - 4}" if len(skills) > 4 else "")
    return (f'<section class="secao w-medio"><div class="secao-t"><h2>Como funciona um pacote de habilidades</h2>'
            f'<p>É o conhecimento de quem já fez, em arquivos que a sua IA lê. Você não estuda nada antes: manda ela aprender.</p></div>'
            f'<div class="chat"><div class="msg msg-eu"><span>Você</span>Aprenda este pacote: copie as skills para a minha pasta de skills, leia tudo e me diga o que já consegue fazer por mim.</div>'
            f'<div class="msg msg-ia"><span>A sua IA</span>Pronto, aprendi o {e(nome)}: {len(skills)} skills ({e(sk)}). {e(faz)}</div></div>'
            f'<p class="texto chat-pe"><b>E ela continua aprendendo.</b> Cada conversa vira anotação no próprio pacote: o seu jeito, os nomes do seu projeto, o erro que já apareceu. Na próxima vez, ela já sabe.</p></section>')


def bumps_txt(slug: str) -> str:
    ks = B.BUMPS_PRO.get(slug, [])
    if not ks:
        return ""
    li = "".join(f"<li><b>{e(L.PRO[k]['nome'])}</b> por {brl(B.PRECO_BUMP[L.PRO[k]['preco']])} <s>{brl(L.PRO[k]['preco'])}</s></li>" for k in ks)
    return f'<div class="mini junto"><p>No pagamento, dá para levar junto com desconto:</p><ul>{li}</ul></div>'


def resolve_junto(slug: str) -> str:
    ks = B.BUMPS_PRO.get(slug, [])
    if not ks:
        return ""
    cards = "".join(f"""<a class="item-kit" href="/loja/{k}/"><img src="{J.img(k)}" alt="" loading="lazy" width="600" height="400">
<div><h3>{e(B.GANCHO[k][0].split('? ')[0])}?</h3><p>{e(L.PRO[k]['nome'])}: {e(B.GANCHO[k][1])}</p><span class="de-item">Junto com este, no pagamento: {brl(B.PRECO_BUMP[L.PRO[k]['preco']])} <s>{brl(L.PRO[k]['preco'])}</s></span></div></a>""" for k in ks)
    return (f'<section class="secao w-medio"><div class="secao-t"><h2>Quem leva este, resolve junto</h2>'
            f'<p>Os problemas que costumam aparecer logo depois. No pagamento, cada um sai com desconto.</p></div><div class="itens">{cards}</div></section>')


# o que a IA diz que já consegue fazer, por pacote (curto, em português)
FAZ = {
    "fonte": "Já consigo ligar nas suas câmeras, desenhar a linha ou a área e te mandar o aviso com foto.",
    "padrao": "Já consigo fazer isso no seu projeto, do jeito certo, e aviso quando algo estiver errado.",
}


# ------------------------------------------------------------------------------------------------ molde

def pare_html(slug: str) -> str:
    """Bloco de tom agressivo logo depois do topo: a dor sem rodeio, o "pare de pagar" e, no pacote, o conhecimento que já está aqui."""
    c, comp, ia = PARE[slug]
    ja = f'<p class="pare-ja">{e(JA_ESTA_AQUI)}</p>' if ia else ""
    return (f'<section class="secao w-medio"><div class="pare"><span>A verdade que ninguém te conta</span><h2>{e(DOR[slug])}</h2>'
            f'<p class="pare-c"><b>{e(c)}</b> {e(comp)}</p>{ja}</div></section>')

def landing(slug: str, nome: str, tipo: str, img: str, preco: float | None, bloco_o_que_e: str, meio: str = "", depois: str = "", de: float = 0,
            preco_txt: str = "", preco_sub: str = "", cta: str = "Quero resolver isso", href: str = "", cta2: tuple | None = None, garantia: bool = True,
            selo_garantia: str = "", faq: list | None = None, faq_geral: list | None = None, volta: tuple = ("", "Loja"), extra_preco: str = "", desc: str = "", prova_extra: str = "",
            fixo_txt: str = "") -> str:
    d = D[slug]
    href = href or f"/checkout/{slug}/"
    fora = ' target="_blank" rel="noopener"' if href.startswith("http") else ""
    if preco_txt:
        ph = f'<div class="preco preco-g"><strong>{preco_txt}</strong><span>{preco_sub}</span></div>'
    elif preco:
        ph = J.preco_html(preco, de, True)
    else:
        ph = ""
    ev = "Lead" if fora else "InitiateCheckout"
    bt = f'<a class="btn btn-ac btn-g btn-largo" href="{href}"{fora} data-ev="{ev}">{e(cta)} {ic("seta", "i i-s")}</a>'
    bt2 = f'<a class="btn btn-sec btn-g btn-largo" href="{cta2[1]}"{" target=_blank rel=noopener" if cta2[1].startswith("http") else ""}>{e(cta2[0])}</a>' if cta2 else ""
    selos = "".join(f"<li>{ic(i, 'i i-s')}{e(t)}</li>" for i, t in ([("escudo", "Garantia de 7 dias")] if garantia else []) + ([("mail", selo_garantia)] if selo_garantia else []))
    selos = f'<ul class="garantias">{selos}</ul>' if selos else ""
    corpo = f"""
<section class="w migalha"><a href="/loja/">Loja</a> / <a href="/loja/{volta[0]}">{e(volta[1])}</a></section>
<section class="w lp"><div class="lp-c"><span class="selo">{e(tipo)}</span><p class="lp-n">{e(nome)}</p><p class="lp-pare">{e(PARE[slug][0]) if slug in PARE else ''}</p><h1>{e(d['h'])}</h1><p class="lead">{e(d['sub'])}</p>
{ph}{extra_preco}<div class="lp-b">{bt}{bt2}</div>{selos}</div>
<div class="lp-i"><img src="{img}" alt="{e(nome)}" width="1200" height="800" fetchpriority="high"></div></section>
{pare_html(slug) if slug in DOR else ''}
{antes_depois(d['dores'])}
{prova_extra}{provas_secao(d['prova']) if d['prova'] else ''}
{bloco_o_que_e}
{custo_html(*d['custo'])}
{meio}{depois}
<section class="secao w-medio"><div class="final"><span class="selo">{e(nome)}</span><h2>{e(d['h'])}</h2>{ph}{bt}{bt2}
{f'<p class="mini gar">{ic("escudo", "i i-s")}{GARANTIA}</p>' if garantia else ''}</div></section>
<section class="secao w-estreito"><div class="secao-t"><h2>Antes de decidir</h2></div><div class="faq">{"".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in list(d['faq']) + list(faq or []) + list(faq_geral or []))}</div>
<p class="mini">Ficou com dúvida? <a href="{zap('Olá, Lucas! Tenho uma dúvida sobre: ' + nome)}" target="_blank" rel="noopener">Me chame no WhatsApp</a>.</p></section>
<div class="fixo" id="fixo"><div><small>{e(nome)}</small><b>{e(fixo_txt or preco_txt or (brl(preco) if preco else ''))}</b></div><a class="btn btn-ac" href="{href}"{fora} data-ev="{ev}">{e('Quero' if len(cta) > 16 else cta)}</a></div>
"""
    ld = [{"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in list(d["faq"]) + list(faq or [])]}] if (d["faq"] or faq) else []
    if preco:
        ld.append({"@context": "https://schema.org", "@type": "Product", "name": nome, "description": d["sub"], "image": f"https://rangeltech.net{img}", "brand": {"@type": "Brand", "name": "Rangel Tech"},
                   "offers": {"@type": "Offer", "price": f"{preco:.2f}", "priceCurrency": "BRL", "availability": "https://schema.org/InStock", "url": f"https://rangeltech.net/loja/{slug}/"}})
    else:
        ld.append({"@context": "https://schema.org", "@type": "Service", "name": nome, "description": d["sub"], "provider": {"@type": "Organization", "name": "Rangel Tech"}, "areaServed": "BR", "url": f"https://rangeltech.net/loja/{slug}/"})
    dados = json.dumps({"content_name": slug, "value": preco or 0, "currency": "BRL"})
    js = ("\n<script>addEventListener('load',function(){window.rt&&rt('ViewContent'," + dados + ")});" + JS_FIXO +
          "addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[data-ev=Lead]');if(a&&window.rt)rt('Contact',{oferta:'" + slug + "'},{servidor:true})})</script>")
    return J.doc(f"{nome} | Rangel Tech", desc or d["sub"], corpo, f"/loja/{slug}/", og=img, ld=ld, extra=js, corpo_cls="tem-fixo")


# ------------------------------------------------------------------------------------------------ itens
def pacote(slug: str, p: dict) -> str:
    tipo = J.TIPO.get(p["cat"], "Pacote de skills + guia")
    if p["cat"] == "carreira":
        oque = o_que_e(p["resumo"], p["tem"], ["Não é curso em vídeo", "Não é promessa de emprego", "Não tem mensalidade"],
                       [("Você compra", "Pix aprova em segundos."), ("Recebe no e-mail", "O PDF fica na sua área e no seu celular."), ("Segue o plano", "Uma semana de cada vez, no seu ritmo.")])
    elif p["cat"] == "fonte":
        oque = o_que_e(p["resumo"], p["tem"], ["Não é aluguel: o código é seu", "Não é câmera nova: usa a que você já tem", "Não é um serviço de monitoramento 24 horas"],
                       [("Você compra e baixa", "O código completo e o guia, na hora."), ("Liga na câmera", "O guia e as 4 skills levam o seu agente pelo caminho."), ("Desenha a linha ou a área", "E recebe o aviso com foto no Telegram.")])
    else:
        oque = o_que_e(p["resumo"], p["tem"], ["Não é curso em vídeo para assistir", "Não é aplicativo com mensalidade", "Não é texto solto: vem com programa pronto e testado"],
                       [("Você compra", "O acesso chega na hora, no seu e-mail."), ("Manda a IA aprender", "No Claude Code ou no Codex, diga: aprenda este pacote. Ela instala e lê tudo."), ("Ela usa e continua aprendendo", "Anota o que aprende com você e melhora a cada conversa.")])
    kit = L.KITS.get(p["kit"]) if p["kit"] else None
    venda_kit = ""
    if kit:
        eco = brl(kit["separados"] - kit["preco"])
        venda_kit = (f'<section class="w"><a class="colecao colecao-p" href="/loja/{p["kit"]}/"><img src="{J.img(p["kit"])}" alt="" width="1200" height="800" loading="lazy">'
                     f'<div class="colecao-c"><span class="selo selo-claro">Economize {eco}</span><h2>Vai precisar dos outros também?</h2>'
                     f'<p>Este pacote também está no {e(kit["nome"])}. {e(kit["chamada"])}</p>{J.preco_html(kit["preco"], kit["separados"], True)}<span class="btn btn-ac btn-g">Ver o kit {ic("seta", "i i-s")}</span></div></a></section>')
    bump = bumps_txt(slug)
    sk = L.GUIAS.get(slug, {}).get("skills", [])
    funciona = como_funciona(p["nome"], sk, FAZ["fonte" if p["cat"] == "fonte" else "padrao"]) if sk and p["cat"] != "carreira" else ""
    sec = J.SECAO_FONTE if p["cat"] == "fonte" else (p["cat"], dict((c, t) for c, t, _ in L.CATS)[p["cat"]])
    return landing(slug, p["nome"], tipo, J.img(slug), p["preco"], oque, meio=funciona + guia_html(slug, p), depois=resolve_junto(slug) + venda_kit, de=p["de"], extra_preco=bump,
                   selo_garantia="Acesso na hora, no e-mail", faq_geral=J.FAQ if p["cat"] not in ("carreira", "fonte") else J.FAQ_GUIA, volta=(f"#{sec[0]}", sec[1]), desc=p["chamada"],
                   prova_extra=J.evidencia_cameras() if slug == "visao-cameras" else "")


def kit(slug: str, k: dict) -> str:
    itens = "".join(f"""<a class="item-kit" href="/loja/{i}/"><img src="{J.img(i)}" alt="" loading="lazy" width="600" height="400">
<div><h3>{e(L.PRO[i]['nome'])}</h3><p>{e(D[i]['h'])}</p><span class="de-item">Separado: {brl(L.PRO[i]['preco'])}</span></div></a>""" for i in k["itens"])
    n = len(k["itens"])
    oque = (f'<section class="secao w-medio" id="o-que-e"><div class="secao-t"><h2>Os {n} produtos que você leva</h2><p>{e(k["chamada"])} Toque em qualquer um para ver por dentro.</p></div><div class="itens">{itens}</div></section>')
    eco = brl(k["separados"] - k["preco"])
    sk = [x for i in k["itens"] for x in L.GUIAS.get(i, {}).get("skills", [])]
    funciona = como_funciona(k["nome"], sk, "Já consigo trabalhar com você em todas essas frentes, e aviso quando algo estiver errado.") if sk else ""
    return landing(slug, k["nome"], f"Kit com {n} produtos", J.img(slug), k["preco"], oque, meio=funciona, depois=resolve_junto(slug), de=k["separados"],
                   extra_preco=f'<p class="mini">Você economiza <b>{eco}</b> em relação a comprar separado.</p>' + bumps_txt(slug),
                   selo_garantia="Acesso na hora, no e-mail", faq_geral=J.FAQ, volta=("#kits", "Kits"), desc=k["chamada"])


def codigo(slug: str, p: dict, faq_comum: list) -> str:
    preco = float(p["preco"].replace(".", "").replace(",", "."))
    servico = bool(p.get("servico"))
    demo = ("Ver funcionando antes", zap(f"Olá, Lucas! Quero ver o {p['nome']} funcionando antes de comprar."))
    if servico:
        oque = o_que_e("É um projeto: eu e a minha equipe entendemos o problema, desenhamos os agentes, construímos e instalamos no seu servidor.", p["recebe"],
                       ["Não é aplicativo pronto de prateleira", "Não é robô de menu", "Não roda na nossa estrutura: fica na sua"], [(a, b) for a, b in p["etapas"]])
        faq = [(q, a) for q, a in p["faq"]]
        return landing(slug, p["nome"], "Projeto sob medida", J.capa(slug), preco, oque, cta="Quero os meus agentes", cta2=("Contar o meu problema antes", zap("Olá, Lucas! Quero contar um problema da minha empresa para resolver com agentes de IA.")),
                       extra_preco='<p class="mini">Projeto base. Problema maior é orçado antes de começar.</p>', faq=faq, volta=("#comigo", "Fazer comigo"), garantia=False)
    oque = o_que_e(f"É o sistema inteiro, não um pedaço: {p['categoria']}. Você recebe o código-fonte completo e nós instalamos no seu servidor, com o seu domínio e a sua marca. Dali em diante ele é seu: use na sua empresa, adapte ou revenda como assinatura, pelo preço que você quiser.",
                   p["recebe"], ["Não é curso de programação", "Não é aluguel: você paga uma vez", "Não é só o visual: vem com tudo funcionando", "Não inclui o servidor, o domínio nem a conta de IA: são seus"],
                   [("Você compra", "A nossa equipe chama no WhatsApp em até 1 dia útil."), ("Nós instalamos", f"No seu servidor, com a sua marca, em {INSTALA} depois dos acessos."), ("Você usa ou vende", "O sistema já sai com planos e cobrança prontos.")])
    ger = '<p class="mini">Não quer cuidar de servidor? O <b>Plano Gerenciado</b> custa R$ 500 por mês: hospedamos, atualizamos e damos suporte.</p>'
    ia = f'<section class="secao w-medio"><div class="secao-t"><h2>E a IA, quem paga?</h2></div><p class="texto">{e(p["ia"])}</p></section>' if p.get("ia") else ""
    return landing(slug, f"{p['nome']}: {p['categoria']}", "Código-fonte + instalação", J.capa(slug), preco, oque, meio=telas_html(slug, p["telas"][:4]) + modulos_html(p["modulos"]) + ia,
                   cta="Quero o código com a minha marca", cta2=demo, extra_preco=ger, faq=list(p["faq"]) + list(faq_comum), volta=("#sistemas", "Código-fonte"), garantia=True, selo_garantia="Instalação inclusa")


def primeiros(slug: str, c: dict) -> str:
    agente = slug in ("pack-agentes", "kit-agentes")
    frase = {"claude-code": "É um guia em PDF com 12 capítulos: você abre de um lado, o Claude Code do outro, e vai fazendo.",
             "prompts": "É um guia em PDF com 100 pedidos prontos, separados em 10 áreas, para copiar e colar.",
             }.get(slug, "É um guia com a instrução completa de cada agente: o papel, as regras, o tom e o formato da resposta. Você cola no Claude, no ChatGPT ou no Gemini e ele passa a trabalhar assim.")
    nao = ["Não é curso em vídeo", "Não tem mensalidade", "Não é sistema que responde sozinho no WhatsApp"] if agente else ["Não é curso em vídeo", "Não tem mensalidade", "Não inclui a assinatura da IA"]
    oque = o_que_e(frase, c["recebe"], nao, [("Você compra", "Pix aprova em segundos."), ("Recebe no e-mail", "O acesso chega na hora."), ("Usa hoje", "Copia, cola e troca pelos dados do seu negócio." if slug != "claude-code" else "O primeiro capítulo já coloca a IA rodando no seu computador.")])
    return landing(slug, c["nome"], "Agentes prontos" if agente else "Guia em PDF", J.img(slug), c["valor"], oque, selo_garantia="Acesso na hora, no e-mail", faq_geral=J.FAQ_GUIA, volta=("#outros", "Primeiros passos"))


def gesthor(c: dict) -> str:
    slug = "gesthor-essencial"
    oque = o_que_e("É o sistema de gestão da sua loja, pronto na internet. Você assina, entra com o seu e-mail, cadastra os produtos e já passa a primeira venda. Serve para mercado, loja, lanchonete, oficina, farmácia e prestador de serviço.",
                   c["recebe"], ["Não tem módulo pago à parte", "Não tem fidelidade: cancela quando quiser", "Não precisa instalar servidor"],
                   [("Teste por 3 dias", "Coloca o cartão e não paga nada até o 4º dia."), ("Cadastre os produtos", "Pela nota do fornecedor, por planilha ou na mão."), ("Venda", "No computador e no celular Android.")])
    telas = [("estoque", "Estoque que avisa", "A venda desconta, a nota de entrada soma e o sistema mostra o que está acabando."), ("delivery", "Delivery, mesas e iFood", "Do pedido à entrega, na mesma tela."),
             ("socio", "O Sócio de IA", "Você escreve o que aconteceu e ele lança. Sempre pede a sua confirmação."), ("aparelhos", "Em qualquer aparelho", "Computador do caixa, celular do garçom e tela da cozinha.")]
    bloco = telas_html("caixai", telas).replace("As telas do sistema que você leva", "Veja por dentro")
    return landing(slug, "Gesthor: o sistema da sua loja", "Assinatura mensal", J.img(slug), 129.90, oque, meio=bloco, preco_txt="R$ 129,90", preco_sub="por mês, com os 3 primeiros dias grátis",
                   cta="Testar 3 dias grátis", href="/checkout/gesthor-essencial-teste/", cta2=("Assinar direto", "/checkout/gesthor-essencial/"), garantia=False, selo_garantia="Cancele quando quiser", volta=("#sistemas", "Sistemas"))


def prospeccao() -> str:
    slug = "prospeccao-ia"
    oque = o_que_e("É um agente de IA que trabalha para o seu comercial. Você diz quem é o seu cliente ideal: ramo, cidade, bairro, tamanho e tempo de empresa. Ele busca, separa, dá nota e entrega a lista pronta para o seu time ligar.",
                   ["Busca no Google Maps e na base aberta de CNPJ", "Nome, ramo, bairro, telefone e, quando existe, e-mail", "Nota de 0 a 100: quem parece mais com o seu cliente vem primeiro", "Empresas recém-abertas da sua região separadas", "Agente instalado dentro da sua empresa, ajustado ao seu ramo", "Uma busca real na sua região antes de você decidir"],
                   ["Não é lista comprada de terceiro", "Não é plataforma com mensalidade", "Não é disparo em massa: quem fala com o cliente é o seu time"],
                   [("Você compra e me conta quem compra de você", "A equipe chama no WhatsApp em até 1 dia útil."), ("Eu implanto na sua empresa", "Ajusto a busca ao seu ramo e à sua região."), ("O time recebe a lista em ordem", "Toda semana, com as empresas que acabaram de abrir separadas.")])
    cmp = ("".join(f'<div class="cmp-l{" cmp-eu" if eu else ""}"><b>{e(a)}</b><span>{e(b)}</span><strong>{e(c)}</strong></div>' for a, b, c, eu in (
        ("Vendedor só para prospectar", "salário e encargos, todo mês", "R$ 4.000+/mês", False),
        ("Base de dados de empresas", "plano anual com fidelidade", "R$ 719+/mês", False),
        ("Agente de prospecção por assinatura", "enquanto pagar, funciona", "R$ 997 a R$ 1.997/mês", False),
        ("Este agente, implantado na sua empresa", "paga uma vez, o agente fica seu", "R$ 1.997 uma vez", True))))
    meio = (f'<section class="secao w-medio"><div class="secao-t"><h2>Pare de pagar todo mês para achar cliente</h2>'
            f'<p>O mercado cobra a prospecção por mês. Aqui você paga uma vez e o agente continua trabalhando para você.</p></div><div class="cmp">{cmp}</div>'
            f'<p class="mini">Valores de referência pesquisados em dezembro de 2026 em páginas públicas de ferramentas e agentes de prospecção vendidos no Brasil.</p></section>')
    msg = zap("Olá, Lucas! Quero ver uma busca de clientes na minha região antes de comprar. Meu ramo é: ")
    return landing(slug, "Agente de prospecção com IA", "Implantação na sua empresa", J.img(slug), 1997.0, oque, meio=meio, cta="Quero o agente", cta2=("Ver uma busca grátis na minha região", msg),
                   selo_garantia="Implantação inclusa, sem mensalidade", volta=("#comigo", "Fazer comigo"),
                   extra_preco='<p class="mini">Pagamento único. Quer ver antes? A primeira busca na sua região é por minha conta.</p>')


def mentoria(c: dict) -> str:
    slug = "mentoria-whatsapp"
    oque = o_que_e("É acompanhamento, não é curso: você entra num grupo no WhatsApp comigo e com a minha equipe por 3 meses, traz o seu caso e constrói com a gente revisando.", c["recebe"],
                   ["Não é aula gravada e tchau", "Não é promessa de ficar rico", "Não precisa saber programar"],
                   [("Você entra", "O acesso às aulas chega no e-mail e a equipe te chama no WhatsApp."), ("A gente escolhe o projeto", "O que mais resolve para você agora."), ("Você constrói, eu reviso", "Travou, manda o print. Resposta em até 1 dia útil.")])
    return landing(slug, "Mentoria no WhatsApp com o Lucas", "Mentoria", "/lucas/img/lucas.webp", c["valor"], oque, de=1997, cta="Quero a mentoria", cta2=("Tirar uma dúvida antes", zap("Olá, Lucas! Tenho uma dúvida sobre a mentoria no WhatsApp.")),
                   selo_garantia="Acesso logo depois do pagamento", volta=("#comigo", "Fazer comigo"))


def mentoria_grupo(c: dict) -> str:
    slug = "mentoria-grupo"
    oque = o_que_e("É acompanhamento, não é curso: por 6 meses você fica no grupo comigo e com a minha equipe, traz o seu caso e constrói com a gente revisando. A comunidade inteira vem liberada.", c["recebe"],
                   ["Não é aula gravada e tchau", "Não é promessa de ficar rico", "Não precisa saber programar"],
                   [("Você entra", "O acesso à área do aluno chega no e-mail e a equipe te chama no WhatsApp."), ("A gente escolhe o projeto", "O que mais resolve para você agora."),
                    ("Você constrói, eu reviso", "Travou, manda o print. Resposta em até 1 dia útil, por 6 meses.")])
    return landing(slug, "Mentoria em grupo com o Lucas · 6 meses", "Mentoria", "/lucas/img/lucas.webp", c["valor"], oque, de=2997, cta="Quero a mentoria",
                   cta2=("Prefiro 3 meses por R$ 997", "/loja/mentoria-whatsapp/"), selo_garantia="Comunidade inteira liberada", volta=("#comigo", "Fazer comigo"))


def comunidade(c: dict) -> str:
    slug = "comunidade"
    trilha = "".join(f'<div class="cmp-l{" cmp-eu" if i == 0 else ""}"><b>{e(a)}</b><span>{e(b)}</span><strong>{e(m)}</strong></div>' for i, (m, a, b) in enumerate((
        ("Mês 1", "IA no seu dia a dia", "prompts, agentes prontos, Claude Code e o primeiro sistema"),
        ("Mês 2", "IA vendendo e atendendo", "atendimento no WhatsApp, prospecção, documentos"),
        ("Mês 3", "IA na sua empresa", "nota fiscal, cobrança por Pix e boleto, números e painéis"),
        ("Mês 4", "Construa sistemas", "engenharia de IA, software, bancos de dados, publicar app"),
        ("Mês 5", "Mídia e conteúdo", "vídeo, imagem, voz e cortes com IA"),
        ("Mês 6+", "Nível avançado e novidades", "IA própria, roteador de modelos, automação de navegador e o que sair no mês"))))
    meio = (f'<section class="secao w-medio"><div class="secao-t"><h2>Uma trilha, não uma pasta de arquivos</h2>'
            f'<p>Todo mês libera a próxima etapa. Você ganha nível e conquistas a cada passo, e as novidades entram para todo mundo na hora.</p></div><div class="cmp">{trilha}</div></section>')
    planos = (f'<p class="mini">Prefere pagar uma vez por ano? <a href="/checkout/comunidade-anual/">Anual por R$ 797</a> (o mesmo que 8 meses, e a trilha começa com 3 meses liberados).</p>')
    oque = o_que_e("É uma assinatura: enquanto você for membro, a sua área do aluno tem o acervo da Rangel Tech liberado numa trilha mês a mês, o grupo da comunidade e uma live por mês comigo.", c["recebe"],
                   ["Não é mentoria individual: eu não reviso o seu projeto", "Não tem fidelidade", "Não é pasta de arquivos jogada: é uma trilha com progresso"],
                   [("Você assina", "Na página segura da Cakto, em 1 minuto."), ("Recebe o acesso", "O login da área do aluno chega no seu e-mail."), ("Segue a trilha", "O mês 1 já está liberado. Todo mês libera o próximo.")])
    return landing(slug, "Comunidade Rangel Tech Pro", "Assinatura mensal", J.img(slug), None, oque, meio=meio, preco_txt="R$ 97", preco_sub="por mês, cancele quando quiser",
                   cta="Quero entrar na comunidade", cta2=("Plano anual: R$ 797", "/checkout/comunidade-anual/"), extra_preco=planos, garantia=True,
                   selo_garantia="Cancele quando quiser", volta=("#comigo", "Fazer comigo"), fixo_txt="R$ 97/mês")


def software_house(c: dict) -> str:
    slug = "software-house"
    oque = o_que_e("É o pacote para você abrir a sua empresa de software já com produto: sistemas com IA instalados com a sua marca, o código na sua mão e a minha mentoria para vender.", c["recebe"],
                   ["Não é franquia: eu não cobro porcentagem sua", "Não é curso de programação", "Não é garantia de faturamento"],
                   [("Você entra", "A equipe chama em até 1 dia útil para pegar os acessos."), ("Nós instalamos", "Os sistemas saem com o seu nome e o seu domínio."), ("Você vende", "Com oferta montada, primeiros contatos e a mentoria.")])
    return landing(slug, "Software house pronta", "Código + marca + mentoria", J.img(slug), c["valor"], oque, cta="Quero a minha software house", cta2=("Conversar antes", zap("Olá, Lucas! Quero entender a Software house pronta.")),
                   selo_garantia="Instalação inclusa", volta=("#comigo", "Fazer comigo"))


def todas(checkouts: dict, produtos: dict, faq_comum: list) -> dict[str, str]:
    """slug -> html de todas as landings da loja."""
    out = {s: pacote(s, p) for s, p in L.PRO.items() if s in J.PRO_CAKTO}
    out.update({s: kit(s, k) for s, k in L.KITS.items() if s in J.PRO_CAKTO})
    out.update({s: codigo(s, p, faq_comum) for s, p in produtos.items()})
    out.update({s: primeiros(s, checkouts[s]) for s in ("claude-code", "pack-agentes", "kit-agentes", "prompts")})
    out["gesthor-essencial"] = gesthor(checkouts["gesthor-essencial"])
    out["prospeccao-ia"] = prospeccao()
    out["mentoria-whatsapp"] = mentoria(checkouts["mentoria-whatsapp"])
    out["software-house"] = software_house(checkouts["software-house"])
    out["mentoria-grupo"] = mentoria_grupo(checkouts["mentoria-grupo"])
    out["comunidade"] = comunidade(checkouts["comunidade"])
    return out
