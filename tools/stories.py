"""Dados do "Quem é o Lucas" em formato de stories (spec 111 §18.17) e o mapa dos mentorados.

Prova (mapa, números, depoimentos, logos) vem da API da área do aluno no build: GET https://user.rangeltech.net/api/prova.
"""
import json
import math
import re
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
    prints = [("01_clinica_carla", "Carla, clínica · Goiânia, GO"), ("02_distribuidora_marcelo", "Marcelo, distribuidora · Anápolis, GO"),
              ("03_contabilidade_patricia", "Patrícia, contabilidade · Aparecida de Goiânia, GO"), ("04_mercadinho_rogerio", "Rogério, mercadinho · Trindade, GO"),
              ("05_lanchonete_aline", "Aline, lanchonete · Goiânia, GO"), ("06_autocenter_sergio", "Sérgio, auto center · Goiânia, GO")]
    alunos = [("08_agentes_fabio", "Fábio, assistência técnica · Uberlândia, MG"), ("09_claude_code_renata", "Renata, estúdio de pilates · Brasília, DF"),
              ("07_prompts_daniela", "Daniela, loja de roupas · Goiânia, GO")]
    pr = lambda a, q: {"t": "print", "img": f"/funil/provas/{a}.webp", "leg": q, "ms": 7000}
    caixa = lambda d: {"t": "caixinha", "txt": d["texto"], "nome": d["nome"], "q": d["cargo"], "ms": 9000}
    lug = lambda f, lg, n, alt: {"foto": f"/diagnostico/st/emp-{f}.webp", "logo": "/lucas/logos/" + lg, "n": n, "alt": alt, "esc": logo_branco(lg)}
    tela = lambda img, h, m, rot=0, foco="left center", alt="": {"t": "story", "print": img, "rot": rot, "foco": foco, "alt": alt or h, "tx": [["h", h], ["m", m]], "ms": 6500}
    return {"topicos": [
        {"id": "eu", "nome": "Sobre mim", "capa": "/diagnostico/st/eu-capa.webp", "cards": [
            {"t": "story", "fundo": "/img/lucas.webp", "pos": "center 30%", "local": "Goiânia, GO", "ms": 7000,
             "tx": [["t", "Lucas Rangel"], ["h", "Especialista em IA"], ["h", "Especialista em dados"], ["a", "Fundador da Rangel Tech"]]},
            {"t": "story", "video": "/diagnostico/st/eu-biblia.mp4", "poster": "/diagnostico/st/eu-biblia-poster.webp", "rot": -1, "alt": "Lucas lendo a Bíblia", "ms": 6000,
             "tx": [["a", "Servo de Deus"], ["m", "“A sabedoria dá vida ao seu possuidor.” Eclesiastes 7:12"]]},
            {"t": "story", "fundo": "/diagnostico/st/eu-casamento.webp", "pos": "center 35%", "ms": 6000,
             "tx": [["h", "Casado com o amor da minha vida"]]},
            {"t": "story", "print": "/diagnostico/st/eu-parque.webp", "rot": -2, "alt": "Lucas com a esposa e os 3 filhos no parque", "ms": 6500,
             "tx": [["t", "Pai de 3."], ["h", "Minha maior obra."]]},
            {"t": "story", "video": "/diagnostico/st/eu-filho.mp4", "poster": "/diagnostico/st/eu-filho-poster.webp", "rot": 2, "alt": "Filho do Lucas no notebook", "ms": 5500,
             "tx": [["h", "E já tem estagiário em casa"]]},
            {"t": "story", "fundo": "/diagnostico/st/eu-formatura.webp", "pos": "center 30%", "onde": "baixo", "ms": 7500,
             "tx": [["a", "Formação"], ["h", "Engenharia Mecatrônica"], ["h", "Análise e Desenvolvimento de Sistemas"], ["m", "Especialista em Engenharia de Dados e em Machine Learning e IA"]]},
            {"t": "story", "video": "/diagnostico/st/eu-tcc.mp4", "poster": "/diagnostico/st/eu-tcc-poster.webp", "rot": -1, "alt": "Lucas apresentando o TCC de engenharia", "ms": 5500,
             "tx": [["h", "Apresentando o TCC de engenharia"]]},
            {"t": "story", "fundo": "/diagnostico/st/eu-pao.webp", "pos": "center 40%", "ms": 7000,
             "tx": [["h", "Aqui quem te responde sou eu."], ["m", "Rangel Tech · CNPJ " + re.search(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}", cnpj)[0]]]}]},
        {"id": "emp", "nome": "Empresas", "capa": "/lucas/logos/bradesco.png", "capaClara": True, "cards": [
            {"t": "story", "g": 1, "onde": "topo", "ms": 7000, "tx": [["h", "Empresas por onde eu passei"], ["m", "Bancos e pagamentos"]],
             "lugares": [lug("bradesco", "bradesco.png", "Bradesco", "Agência Bradesco"), lug("cielo", "cielo.png", "Cielo", "São Paulo, SP"),
                         lug("semparar", "sem-parar.svg", "Sem Parar", "Praça de pedágio")],
             "cred": "Fotos: Shopclone (CC BY-SA 4.0), Thomas Hobbs (CC BY-SA 2.0), Peter Louiz (domínio público) · Wikimedia Commons"},
            {"t": "story", "g": 1, "onde": "topo", "ms": 6500, "tx": [["h", "Varejo e entretenimento"]],
             "lugares": [lug("drogasil", "drogasil.svg", "Drogasil", "Loja Drogasil"), lug("cinemark", "cinemark.svg", "Cinemark", "Sala Cinemark Prime")],
             "cred": "Fotos: RaiaDrogasil, Amancio do Compromisso (CC BY-SA 4.0) · Wikimedia Commons"},
            {"t": "story", "g": 1, "onde": "topo", "ms": 6500, "tx": [["h", "Tecnologia e educação"]],
             "lugares": [lug("totvs", "totvs.svg", "TOTVS", "Avenida Paulista, São Paulo"), lug("senai", "senai.png", "SENAI", "Unidade SENAI")],
             "cred": "Fotos: Mike Peel, LeonaardoG (CC BY-SA 4.0) · Wikimedia Commons"},
            {"t": "story", "g": 1, "onde": "topo", "logos": [l for l in logos if l["n"] not in ("Bradesco", "Cielo", "Sem Parar", "Drogasil", "Cinemark", "TOTVS", "SENAI IST")], "ms": 6500,
             "tx": [["h", "E mais estas"], ["m", "De banco a empresa de bairro"]]}]},
        {"id": "proj", "nome": "Projetos e sistemas", "capa": "/img/gesthor-tela.webp", "cards": [
            tela("/img/gesthor-tela.webp", "Gesthor, o sistema que eu criei", "Caixa, estoque, Pix e nota fiscal com IA", -2),
            tela("/img/gesthor-socio.webp", "O Sócio: IA dentro da empresa", "Cadastra, confere e cobra pelo WhatsApp", 2, ""),
            tela("/diagnostico/st/risco.webp", "Motor de risco de crédito", "Quanto aprovar sem tomar calote", -1),
            tela("/diagnostico/st/publicos.webp", "Data lake de dados públicos", "Educação, censo e governo num lugar só", 1, "8% center"),
            tela("/diagnostico/st/cameras2.webp", "Câmeras com IA", "Conta pessoas e veículos ao vivo", -2),
            tela("/diagnostico/st/robos.webp", "Robô que usa o navegador", "312 notas baixadas sem ninguém clicar", 2)]},
        {"id": "dep", "nome": "Feedback dos clientes", "capa": "/funil/provas/01_clinica_carla.webp", "cards": [pr(a, q) for a, q in prints] + [caixa(d) for d in p.get("depoimentos", [])]},
        {"id": "ment", "nome": "Mentorados", "capa": "/diagnostico/mapa.svg", "cards": [
            {"t": "story", "g": 3, "onde": "topo", "mapa": "/diagnostico/mapa.svg", "ms": 7500,
             "tx": [["h", f"{n['mentorados']} mentorados em {n['estados']} estados"], ["m", f"e {n['empresas']} empresas atendidas"]]}]
            + [pr(a, q) for a, q in alunos]},
    ]}


def gera(cnpj: str) -> str:
    p = prova()
    (PUB / "diagnostico" / "mapa.svg").write_text(mapa_svg(p), encoding="utf-8")
    return json.dumps(dados(p, cnpj), ensure_ascii=False).replace("</", "<\\/")
