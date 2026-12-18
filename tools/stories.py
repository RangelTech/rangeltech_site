"""Dados do "Quem é o Lucas" em formato de stories (spec 111 §18.17) e o mapa dos mentorados.

Prova (mapa, números, depoimentos, logos) vem da API da área do aluno no build: GET https://user.rangeltech.net/api/prova.
"""
import json
import math
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PUB = AQUI.parent / "public"


def prova() -> dict:
    req = urllib.request.Request("https://user.rangeltech.net/api/prova", headers={"User-Agent": "rt-site-build", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        j = json.load(r)
    if not j.get("mapa"):
        raise RuntimeError("prova: resposta sem mapa")
    return j


def _xy(lon: float, lat: float) -> tuple[float, float]:
    k = 10.0
    return (lon + 74.2) * k * math.cos(math.radians(15)), (5.6 - lat) * k


def mapa_svg(p: dict) -> str:
    """SVG do Brasil com um ponto por mentorado (ouro) e por empresa (verde)."""
    geo = json.loads((AQUI / "dados" / "brasil-uf.geojson").read_text(encoding="utf-8"))
    caminhos = []
    for f in geo["features"]:
        g = f["geometry"]
        polis = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        d = ""
        for poli in polis:
            for anel in poli:
                pts = [_xy(x, y) for x, y in anel[::2]]
                if len(pts) < 3:
                    continue
                d += "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z"
        caminhos.append(f'<path d="{d}"/>')
    pontos = []
    for i, m in enumerate(sorted(p["mapa"], key=lambda m: m["tipo"] == "empresa")):
        x, y = _xy(m["lon"], m["lat"])
        cls = "m" if m["tipo"] == "mentorado" else "e"
        pontos.append(f'<circle class="{cls}" cx="{x:.1f}" cy="{y:.1f}" r="4.2" style="animation-delay:{(i % 20) * 0.12:.2f}s"/>')
    w, h = _xy(-34.6, -33.8)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-6 -6 {w + 12:.0f} {h + 12:.0f}">'
            '<style>path{fill:#1d1c23;stroke:#3a3843;stroke-width:1}.m{fill:#F2D27A;filter:drop-shadow(0 0 4px #E0A84A)}'
            '.e{fill:#3FBF9B}circle{animation:p 2.4s ease-in-out infinite}@keyframes p{50%{opacity:.45}}</style>'
            f'<g>{"".join(caminhos)}</g><g>{"".join(pontos)}</g></svg>')


def logo_arquivo(nome: str) -> str:
    """Prefere a versão colorida (fundo branco do card) quando a API aponta a branca (.w.png)."""
    pasta = PUB / "lucas" / "logos"
    if ".w." in nome:
        base = nome.replace(".w.png", "")
        for ext in (".png", ".jpg", ".svg"):
            if (pasta / (base + ext)).exists():
                return base + ext
    return nome


def logo_branco(nome: str) -> bool:
    """Logo todo branco (SVG só com fill branco) vai em quadrinho escuro."""
    f = PUB / "lucas" / "logos" / nome
    if f.suffix != ".svg":
        return ".w." in nome
    import re
    cores = {c.lower() for c in re.findall(r'fill="([^"]+)"', f.read_text(encoding="utf-8")) if c.lower() not in ("none",)}
    return bool(cores) and cores <= {"white", "#fff", "#ffffff"}


def dados(p: dict, cnpj: str) -> dict:
    n = p["numeros"]
    logos = [{"src": "/lucas/logos/" + logo_arquivo(l["arquivo"]), "n": l["nome"], "esc": logo_branco(logo_arquivo(l["arquivo"]))} for l in p["logos"]]
    meio = (len(logos) + 1) // 2
    deps = [{"t": "citacao", "txt": d["texto"], "nome": d["nome"], "q": d["cargo"], "ms": 9000} for d in p.get("depoimentos", [])]
    prints = [("01_clinica_carla", "Carla, clínica · Goiânia, GO"), ("02_distribuidora_marcelo", "Marcelo, distribuidora · Anápolis, GO"),
              ("03_contabilidade_patricia", "Patrícia, contabilidade · Aparecida de Goiânia, GO"), ("04_mercadinho_rogerio", "Rogério, mercadinho · Trindade, GO"),
              ("05_lanchonete_aline", "Aline, lanchonete · Goiânia, GO"), ("06_autocenter_sergio", "Sérgio, auto center · Goiânia, GO")]
    alunos = [("08_agentes_fabio", "Fábio, assistência técnica · Uberlândia, MG"), ("09_claude_code_renata", "Renata, estúdio de pilates · Brasília, DF"),
              ("07_prompts_daniela", "Daniela, loja de roupas · Goiânia, GO")]
    pr = lambda a, q: {"t": "print", "img": f"/funil/provas/{a}.webp", "leg": q, "ms": 7000}
    return {"topicos": [
        {"id": "exp", "nome": "Experiência", "capa": "/lucas/img/lucas-rosto.webp", "cards": [
            {"t": "capa", "img": "/lucas/img/lucas.webp", "k": "LUCAS RANGEL", "h": "20 anos em tecnologia. 12 deles só com dados e IA.",
             "p": "Engenharia de dados, plataformas de IA e sistemas de gestão para empresas de todo porte."},
            {"t": "numeros", "k": "EM NÚMEROS", "h": "O que dá para medir", "itens": [["20", "anos em tecnologia"], ["12", "anos só com IA"],
                                                                                    [str(n["empresas"]), "empresas atendidas"], [str(n["mentorados"]), f"mentorados em {n['estados']} estados"]]},
            {"t": "capa", "img": "/lucas/img/hero.webp", "k": "FUNDADOR DA RANGEL TECH", "h": "Pai de 3, de Goiânia. Aqui você fala direto comigo.",
             "p": f"Empresa ativa · CNPJ {cnpj}"}]},
        {"id": "emp", "nome": "Empresas", "capa": "/lucas/logos/bradesco.png", "capaClara": True, "cards": [
            {"t": "logos", "k": "ONDE EU TRABALHEI E ATENDI", "h": "Banco, varejo, saúde, educação e indústria.", "logos": logos[:meio]},
            {"t": "logos", "k": "E TAMBÉM", "h": "De multinacional a empresa de bairro.", "logos": logos[meio:]}]},
        {"id": "proj", "nome": "Projetos", "capa": "/img/gesthor-tela.webp", "cards": [
            {"t": "tela", "img": "/img/gesthor-tela.webp", "k": "PROJETO · VAREJO", "h": "Gesthor: o sistema com IA que eu criei",
             "p": "Caixa, estoque, Pix, delivery e nota fiscal nos 27 estados, num sistema só.", "ms": 6500},
            {"t": "texto", "k": "PROJETO · EDUCAÇÃO", "h": "Os dados da educação do Brasil num lugar só",
             "p": "Data lake com Censo Escolar, SAEB, IDEB e FUNDEB, para redes de ensino decidirem com número, e não com achismo.", "ic": "escola"},
            {"t": "texto", "k": "PROJETO · CRÉDITO", "h": "Motor de risco de crédito",
             "p": "Data lake, painéis e modelo de risco para uma empresa que empresta dinheiro para CNPJ.", "ic": "credito"},
            {"t": "tela", "img": "/img/produtos/agentes/casos.webp", "k": "PROJETOS · AGENTES DE IA", "h": "Agentes que trabalham dentro da empresa",
             "p": "Atendimento que fecha pedido, financeiro no automático, triagem de documento e relatório pronto toda manhã.", "ms": 6500}]},
        {"id": "sis", "nome": "Sistemas", "capa": "/img/produtos/caixai-celular.webp", "cards": [
            {"t": "tela", "img": "/img/gesthor-socio.webp", "k": "GESTHOR · O SÓCIO", "h": "Uma IA que trabalha dentro da empresa",
             "p": "Você manda foto, áudio ou planilha. Ela cadastra, confere e cobra o cliente pelo WhatsApp.", "ms": 6500},
            {"t": "tela", "img": "/img/produtos/caixai.webp", "k": "GESTHOR · CAIXA", "h": "Frente de caixa rápida, com Pix e nota", "p": "Atalho de teclado em tudo. Feito para fila andando.", "ms": 6000},
            {"t": "celular", "img": "/img/produtos/caixai-celular.webp", "k": "GESTHOR · CELULAR", "h": "Funciona até sem internet",
             "p": "Garçom, técnico e vendedor usam no celular. Quando a internet volta, ele sincroniza sozinho.", "ms": 6500}]},
        {"id": "dep", "nome": "Feedback dos clientes", "capa": "/funil/provas/01_clinica_carla.webp", "cards": [pr(a, q) for a, q in prints] + deps},
        {"id": "ment", "nome": "Mentorados", "capa": "/diagnostico/mapa.svg", "cards": [
            {"t": "mapa", "img": "/diagnostico/mapa.svg", "k": "MENTORADOS PELO BRASIL", "h": f"{n['mentorados']} mentorados em {n['estados']} estados",
             "p": f"Cada ponto dourado é uma pessoa que montou IA comigo. Os verdes são as {n['empresas']} empresas atendidas.", "ms": 7500},
            {"t": "numeros", "k": "MENTORIA", "h": "Do Amapá ao Rio Grande do Sul", "itens": [[str(n["mentorados"]), "mentorados"], [str(n["estados"]), "estados"],
                                                                                          [str(n["empresas"]), "empresas atendidas"], ["7 dias", "de garantia na mentoria"]]}]
            + [pr(a, q) for a, q in alunos]},
    ]}


def gera(cnpj: str) -> str:
    p = prova()
    (PUB / "diagnostico" / "mapa.svg").write_text(mapa_svg(p), encoding="utf-8")
    return json.dumps(dados(p, cnpj), ensure_ascii=False).replace("</", "<\\/")
