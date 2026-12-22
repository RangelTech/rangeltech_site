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
    lug = lambda f, lg, n, alt, onde="": {"foto": f"/diagnostico/st/emp-{f}.webp", "logo": "/lucas/logos/" + lg, "n": n, "alt": alt, "onde": onde, "esc": logo_branco(lg)}
    tela = lambda img, h, m, rot=0, foco="left center", alt="": {"t": "story", "print": img, "rot": rot, "foco": foco, "alt": alt or h, "tx": [["h", h], ["m", m]], "ms": 6500}
    return {"topicos": [
        {"id": "eu", "nome": "Sobre mim", "capa": "/diagnostico/st/eu-capa.webp", "cards": [
            {"t": "story", "fundo": "/img/lucas.webp", "pos": "center 30%", "local": "Goiânia, GO", "ms": 7000,
             "tx": [["t", "Lucas Rangel"], ["h", "Especialista em IA"], ["h", "Especialista em dados"], ["a", "Fundador da Rangel Tech"]]},
            {"t": "story", "video": "/diagnostico/st/eu-biblia.mp4", "poster": "/diagnostico/st/eu-biblia-poster.webp", "rot": -1, "alt": "Lucas lendo a Bíblia", "ms": 6000,
             "tx": [["a", "Servo de Deus"], ["m", "“A sabedoria dá vida ao seu possuidor.” Eclesiastes 7:12"]]},
            {"t": "story", "print": "/diagnostico/st/eu-biblia-filha.webp", "rot": 2, "alt": "Lucas lendo a Bíblia com a filha ao lado", "ms": 6000,
             "tx": [["a", "Fé e família"], ["h", "antes de tudo"]]},
            {"t": "story", "fundo": "/diagnostico/st/eu-casamento2.webp", "pos": "center 55%", "ms": 6000,
             "tx": [["h", "Casado com o amor da minha vida"]]},
            {"t": "story", "print": "/diagnostico/st/eu-parque.webp", "rot": -2, "alt": "Lucas com a esposa e os 3 filhos no parque", "ms": 6500,
             "tx": [["t", "Pai de 3."], ["h", "Minha maior obra."]]},
            {"t": "story", "video": "/diagnostico/st/eu-filho.mp4", "poster": "/diagnostico/st/eu-filho-poster.webp", "rot": 2, "alt": "Filho do Lucas no notebook", "ms": 5500,
             "tx": [["h", "E já tem estagiário em casa"]]},
            {"t": "story", "fundo": "/diagnostico/st/eu-formatura.webp", "pos": "center 30%", "onde": "baixo", "ms": 7500,
             "tx": [["a", "Formação"], ["h", "Engenharia Mecatrônica"], ["h", "Análise e Desenvolvimento de Sistemas"], ["m", "Especialista em Engenharia de Dados e em Machine Learning e IA"]]},
            {"t": "story", "fundo": "/diagnostico/st/eu-notebook2.webp", "pos": "center 60%", "onde": "topo", "ms": 6500,
             "tx": [["a", "Hoje"], ["h", "Eu coloco IA para trabalhar dentro de empresas"], ["m", "Do WhatsApp ao financeiro, com a minha equipe"]]},
            {"t": "story", "video": "/diagnostico/st/eu-tcc.mp4", "poster": "/diagnostico/st/eu-tcc-poster.webp", "rot": -1, "alt": "Lucas apresentando o TCC de engenharia", "ms": 5500,
             "tx": [["h", "Apresentando o TCC de engenharia"]]},
            {"t": "story", "fundo": "/diagnostico/st/eu-pao.webp", "pos": "center 40%", "ms": 7000,
             "tx": [["h", "Aqui quem te responde sou eu."], ["m", "WhatsApp (62) 99967-1998"]]}]},
        {"id": "rt", "nome": "Rangel Tech", "capa": "/diagnostico/st/rt-capa.webp", "cards": [
            {"t": "story", "fundo": "/diagnostico/st/rt-fundador.webp", "pos": "center 40%", "local": "Goiânia, GO", "ms": 7000,
             "tx": [["a", "Fundador"], ["t", "Rangel Tech"], ["m", "Software house de dados e IA"]]},
            {"t": "story", "print": "/diagnostico/st/rt-excel.webp", "rot": -2, "alt": "Planilha de Excel num notebook antigo", "ms": 7500,
             "tx": [["a", "10 anos de mercado"], ["h", "Começou comigo: projetos de data analytics e planilhas de Excel"], ["m", "Depois viramos fábrica de software"]]},
            {"t": "story", "fundo": "/diagnostico/st/rt-mapa.webp", "pos": "center top", "print": "/diagnostico/st/rt-equipe.webp", "rot": 2,
             "alt": "Equipe da Rangel Tech no escritório", "local": "Goiânia, GO", "ms": 7500,
             "tx": [["a", "Nossa equipe"], ["h", "Atendemos o Brasil todo"], ["m", "Goiânia e região metropolitana: presencial"]]},
            {"t": "story", "print": "/diagnostico/st/rt-areas.webp", "rot": 0, "alt": "Áreas da Rangel Tech: comercial, suporte, fábrica de software, dados e IA", "ms": 8000,
             "tx": [["h", "Hoje somos uma software house completa"]]},
            {"t": "story", "print": "/diagnostico/st/rt-reuniao.webp", "rot": -1, "alt": "Equipe da Rangel Tech na sala de reunião", "ms": 6500,
             "tx": [["h", "Da reunião à entrega"], ["m", "Cada projeto com dono, prazo e acompanhamento"]]},
            {"t": "story", "print": "/diagnostico/st/rt-equipe2.webp", "rot": 1, "alt": "Equipe da Rangel Tech em frente ao logo", "ms": 7000,
             "tx": [["h", "Bora colocar IA pra trabalhar na sua empresa?"], ["m", "WhatsApp (62) 99967-1998"]]}]},
        {"id": "emp", "nome": "Empresas", "capa": "/lucas/logos/bradesco.png", "capaClara": True, "cards": [
            {"t": "story", "g": 1, "onde": "topo", "ms": 7000, "tx": [["h", "Empresas por onde eu passei"], ["m", "Bancos e pagamentos"]],
             "lugares": [lug("bradesco", "bradesco.png", "Bradesco", "Prédio do Bradesco em Barueri, SP", "Barueri, SP"),
                         dict(lug("cielo", "cielo.png", "Cielo", "Cielo", "Sede em Barueri, SP"), marca=True),
                         dict(lug("semparar", "sem-parar.svg", "Sem Parar", "Sem Parar", "Sede em Barueri, SP"), marca=True)],
             "cred": "Foto: Cleitonrauber (CC BY-SA 4.0) · Wikimedia Commons"},
            {"t": "story", "g": 1, "onde": "topo", "ms": 6500, "tx": [["h", "Varejo e entretenimento"]],
             "lugares": [lug("drogasil", "drogasil.svg", "Drogasil", "Loja Drogasil", "Rede RaiaDrogasil"), lug("cinemark", "cinemark.svg", "Cinemark", "Prédio do Cinemark", "Equipe de TI")],
             "cred": "Fotos: RaiaDrogasil, Jonesdr77 (CC BY-SA 3.0) · Wikimedia Commons"},
            {"t": "story", "g": 1, "onde": "topo", "ms": 6500, "tx": [["h", "Tecnologia, educação e indústria"]],
             "lugares": [lug("totvs", "totvs.svg", "TOTVS", "Avenida Paulista, São Paulo", "São Paulo, SP"), lug("senai", "senai.png", "SENAI", "Unidade SENAI", "SENAI IST"),
                         lug("uisa", "uisa.png", "UISA", "Usina da UISA em Nova Olímpia, MT", "Nova Olímpia, MT")],
             "cred": "Fotos: Mike Peel, LeonaardoG (CC BY-SA 4.0), gelsojunior (CC BY 3.0) · Wikimedia Commons"},
            {"t": "story", "g": 1, "onde": "topo", "logos": [l for l in logos if l["n"] not in ("Bradesco", "Cielo", "Sem Parar", "Drogasil", "Cinemark", "TOTVS", "SENAI IST", "UISA")], "ms": 6500,
             "tx": [["h", "E mais estas"], ["m", "De banco a empresa de bairro"]]}]},
        {"id": "proj", "nome": "Projetos e sistemas", "capa": "/img/gesthor-tela.webp", "cards": [
            tela("/img/gesthor-tela.webp", "Gesthor, o sistema que eu criei", "Caixa, estoque, Pix e nota fiscal com IA", -2),
            tela("/img/gesthor-socio.webp", "O Sócio: IA dentro da empresa", "Cadastra, confere e cobra pelo WhatsApp", 2, ""),
            tela("/diagnostico/st/robos.webp", "Agentes que trabalham sozinhos no seu computador", "Abrem o sistema, baixam a nota e preenchem a planilha. 312 notas sem ninguém clicar", -1),
            tela("/img/produtos/atende/conversas.webp", "Recepcionista com IA no WhatsApp", "Responde, agenda e confirma 24 horas, do jeito da empresa", 1),
            {"t": "story", "video": "/loja/img/evid-cam-story.mp4", "poster": "/loja/img/evid-cam-story-poster.webp", "rot": -1, "ms": 8000,
             "alt": "Sistema marcando pessoas em três câmeras: depósito, porta e loja", "tx": [["h", "Sistema de monitoramento de pessoas"], ["m", "Conta quem entra, vigia a área marcada e avisa no celular"]],
             "cred": "Sistema da Rangel Tech rodando em vídeos de teste da Intel (CC BY 4.0)"},
            dict(tela("/loja/img/evid-cam-painel-story.webp", "Todas as câmeras numa tela", "Contagem ao vivo e foto de cada evento", 1, ""), cred="Vídeos de teste: Intel IoT DevKit (CC BY 4.0)"),
            tela("/diagnostico/st/ponto.webp", "Ponto digital com câmera e IA", "Bate o ponto pelo rosto: sem crachá, sem fila e sem ponto falso", 2),
            tela("/diagnostico/st/licitacoes.webp", "Mapa das licitações do Brasil", "Todos os editais do PNCP num lugar só, com busca por significado", -1),
            {"t": "story", "print": "/diagnostico/st/gemeo.webp", "alto": True, "rot": 2, "alt": "Rosto do Lucas mapeado pela IA em 478 pontos", "ms": 7000,
             "tx": [["a", "Gêmeo digital"], ["h", "Seu rosto mapeado em 478 pontos"], ["m", "A IA grava o vídeo com a sua cara enquanto você trabalha"]]},
            tela("/img/produtos/atende/voz.webp", "Deepfake do bem: a IA fala com a sua voz", "Clona a voz em minutos para atender, vender e gravar áudio", -2),
            {"t": "story", "fundo": "/img/lucas.webp", "pos": "center 30%", "onde": "baixo", "ms": 7000,
             "tx": [["a", "Gênio digital"], ["h", "Um clone seu que responde como você"], ["m", "Rosto, voz e jeito de falar treinados com o seu conteúdo. Comercial sem gravar, atendimento sem você"]]},
            tela("/diagnostico/st/previsao.webp", "Previsão de demanda", "Diz quanto vai vender por semana: compra certa, sem estoque parado", 1),
            tela("/diagnostico/st/risco.webp", "Motor de risco de crédito", "Quanto aprovar sem tomar calote", -1)]},
        {"id": "dep", "nome": "Feedback dos clientes", "capa": "/funil/provas/01_clinica_carla.webp", "cards": [pr(a, q) for a, q in prints] + [caixa(d) for d in p.get("depoimentos", [])]},
        {"id": "ment", "nome": "Mentorados", "capa": "/diagnostico/mapa.svg", "cards": [
            {"t": "story", "g": 3, "onde": "topo", "mapa": "/diagnostico/mapa.svg", "ms": 7500,
             "tx": [["h", f"{n['mentorados']} mentorados em {n['estados']} estados"], ["m", f"e {n['empresas']} empresas atendidas"]]}]
            + [pr(a, q) for a, q in alunos]},
    ]}


def gera(cnpj: str) -> str:
    p = prova()
    (PUB / "diagnostico" / "mapa.svg").write_text(mapa_svg(p), encoding="utf-8")
    d = dados(p, cnpj)
    # §22: tela de prova do Raio-X (raiox.js lê #st-dados.prova): números reais + logos grandes primeiro
    grandes = ["Bradesco", "Cielo", "Drogasil", "TOTVS", "Sem Parar", "Cogna", "Cinemark", "Drogaria São Paulo"]
    lg = {l["nome"]: {"src": "/lucas/logos/" + logo_arquivo(l["arquivo"]), "n": l["nome"], "esc": logo_branco(logo_arquivo(l["arquivo"]))} for l in p["logos"]}
    d["prova"] = {"num": {k: p["numeros"][k] for k in ("mentorados", "empresas", "estados")}, "logos": [lg[n] for n in grandes if n in lg]}
    return json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
