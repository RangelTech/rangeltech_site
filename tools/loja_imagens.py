"""Imagens da prateleira /loja (spec 112 §6).

- python loja_imagens.py --fotos: <slug>.webp (1200x800) de cada item da loja a partir das fotos geradas
  (specs/112_produtos/loja_fotos/<slug>.png, gerador specs/112_produtos/tools/fotos_loja.py). Card, página e checkout.
- python loja_imagens.py --evidencias: evid-cam-* (print do painel, fotos de evento e clipes do sistema de câmeras rodando),
  de specs/112_produtos/evidencias/visao-cameras (gerador tools/evidencia_cameras.py). Loja e story do funil.
- python loja_imagens.py --capas: capa-<slug>.webp dos códigos-fonte: a tela real do sistema com o rótulo do que é
  (pedido do Lucas 21/12/2026: código-fonte tem de estar explícito). Usa o Chrome instalado, pelo Playwright.
- python loja_imagens.py: tira dos PDFs reais dos guias <slug>-capa.webp (criativos) e <slug>-p1/p2.webp (as duas
  páginas com mais diagramas, para o "Por dentro do guia"). Desde 21/12/2026 o <slug>.webp não sai mais do PDF.
Rodar no PC do Lucas (lê Desktop/projetos/Mega_Operacao e new_ragente/specs) e commitar o resultado em public/loja/img.
"""
from __future__ import annotations

import base64
import io
import shutil
import subprocess
import sys
from pathlib import Path

import fitz
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import loja_dados as L  # noqa: E402

ORIGEM = Path.home() / "Desktop" / "projetos" / "Mega_Operacao" / "Esteira_Produtos"
FOTOS = Path.home() / "Desktop" / "new_ragente" / "specs" / "112_produtos" / "loja_fotos"
EVID = Path.home() / "Desktop" / "new_ragente" / "specs" / "112_produtos" / "evidencias" / "visao-cameras"
SAIDA = Path(__file__).resolve().parent.parent / "public" / "loja" / "img"


def pdf_de(slug: str) -> Path:
    return sorted((ORIGEM / slug).glob("*.pdf"))[0]


def pagina(doc, i: int, alt: int) -> Image.Image:
    pg = doc[i]
    zoom = alt / pg.rect.height
    pix = pg.get_pixmap(matrix=fitz.Matrix(zoom * 1.0, zoom * 1.0), alpha=False)
    return Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")



def paginas_com_diagrama(doc, n: int = 2) -> list[int]:
    pont = []
    for i in range(2, len(doc) - 1):
        try:
            d = len(doc[i].get_drawings())
        except Exception:  # noqa: BLE001
            d = 0
        pont.append((d, i))
    pont.sort(reverse=True)
    escolhidas = []
    for _, i in pont:
        if all(abs(i - j) > 2 for j in escolhidas):
            escolhidas.append(i)
        if len(escolhidas) == n:
            break
    return sorted(escolhidas)


def foto(slug: str) -> None:
    img = Image.open(FOTOS / f"{slug}.png").convert("RGB")
    alvo = 1200 / 800
    w, h = img.size
    if w / h > alvo:
        nw = int(h * alvo)
        img = img.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w / alvo)
        img = img.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    img.resize((1200, 800), Image.LANCZOS).save(SAIDA / f"{slug}.webp", quality=84, method=6)


def produto(slug: str) -> None:
    doc = fitz.open(pdf_de(slug))
    pagina(doc, 0, 900).save(SAIDA / f"{slug}-capa.webp", quality=88, method=6)
    for k, i in enumerate(paginas_com_diagrama(doc), 1):
        pagina(doc, i, 1100).save(SAIDA / f"{slug}-p{k}.webp", quality=84, method=6)


def evidencias() -> None:
    painel = Image.open(EVID / "rodada1" / "painel_30.5.png").convert("RGB")
    painel.crop((0, 0, 2880, 1440)).resize((1800, 900), Image.LANCZOS).save(SAIDA / "evid-cam-painel.webp", quality=86, method=6)
    painel.crop((0, 0, 1890, 1440)).resize((1050, 800), Image.LANCZOS).save(SAIDA / "evid-cam-painel-story.webp", quality=86, method=6)
    for nome, arq in (("area", "deposito_100058_invasao_1"), ("porta", "porta_100119_entrou_5"), ("loja", "loja_100119_lotacao_0")):
        Image.open(EVID / "rodada1" / "eventos" / f"{arq}.jpg").convert("RGB").save(SAIDA / f"evid-cam-{nome}.webp", quality=84, method=6)
    for clipe, saida in (("clipe.mp4", "evid-cam"), ("clipe_story.mp4", "evid-cam-story")):
        shutil.copyfile(EVID / clipe, SAIDA / f"{saida}.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "3", "-i", str(EVID / clipe), "-frames:v", "1", "-quality", "82",
                        str(SAIDA / f"{saida}-poster.webp")], check=True)


PUBLIC = SAIDA.parent.parent
CAPAS = {  # slug: (tela, título, o que é, cor do sistema)
    "caixai": ("img/produtos/caixai/pdv.webp", "Sistema de loja com IA", "Caixaí · ERP e PDV", "#2dd4bf"),
    "caixai-sem-ia": ("img/produtos/caixai/estoque.webp", "Sistema de loja completo", "Caixaí sem IA · ERP e PDV", "#2dd4bf"),
    "cortai": ("img/produtos/cortai/videos.webp", "Plataforma de cortes de vídeo", "Cortaí · cortes com IA", "#ff3d9a"),
    "atende": ("img/produtos/atende/conversas.webp", "Atendimento com IA no WhatsApp", "Atende AI", "#22c55e"),
    "shape": ("img/produtos/shape/treino.webp", "App de treino e dieta", "Shape · com IA", "#7cffb2"),
    "visao-cameras": ("loja/img/evid-cam-area.webp", "Câmeras que contam e avisam", "Visão computacional", "#fb923c"),
    "agentes": ("img/produtos/agentes/arquitetura.webp", "Agentes para o seu problema", "Projeto sob medida", "#fb923c"),
}


def capas() -> None:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        nav = pw.chromium.launch(executable_path="C:/Program Files/Google/Chrome/Application/chrome.exe")
        pg = nav.new_page(viewport={"width": 1200, "height": 800})
        for slug, (tela, titulo, oque, cor) in CAPAS.items():
            selo = "PROJETO" if slug == "agentes" else "CÓDIGO-FONTE"
            pg.set_content(f"""<link href="https://fonts.googleapis.com/css2?family=Geist:wght@600;800&family=Geist+Mono:wght@700&display=swap" rel="stylesheet">
<style>*{{box-sizing:border-box;margin:0}}body{{width:1200px;height:800px;overflow:hidden;background:radial-gradient(900px 600px at 75% 20%,{cor}33,transparent 70%),#0B0B0E;font-family:Geist,sans-serif;color:#fff;position:relative}}
.j{{position:absolute;left:70px;top:58px;width:1240px;border-radius:18px;overflow:hidden;border:1px solid #3a3a44;box-shadow:0 40px 90px rgba(0,0,0,.7);background:#fff}}
.b{{height:40px;background:#1b1b21;display:flex;align-items:center;gap:9px;padding:0 18px}}.b i{{width:12px;height:12px;border-radius:50%;background:#4a4a55}}
.j img{{display:block;width:100%}}.f{{position:absolute;inset:auto 0 0 0;height:430px;background:linear-gradient(180deg,transparent,rgba(11,11,14,.94) 46%,#0B0B0E)}}
.t{{position:absolute;left:70px;right:60px;bottom:104px}}.s{{display:inline-block;font:700 30px 'Geist Mono',monospace;letter-spacing:.06em;color:#1A1205;background:linear-gradient(180deg,#EDB75A,#D89A37);padding:10px 20px;border-radius:12px;margin-bottom:18px}}
h1{{font-size:68px;line-height:1.04;letter-spacing:-.035em;font-weight:800}}p{{font-size:32px;font-weight:600;color:{cor};margin-top:10px}}</style>
<div class="j"><div class="b"><i></i><i></i><i></i></div><img src="data:image/webp;base64,{base64.b64encode((PUBLIC / tela).read_bytes()).decode()}"></div><div class="f"></div>
<div class="t"><span class="s">{selo}</span><h1>{titulo}</h1><p>{oque}</p></div>""", wait_until="networkidle")
            pg.evaluate("document.fonts.ready")
            Image.open(io.BytesIO(pg.screenshot())).convert("RGB").save(SAIDA / f"capa-{slug}.webp", quality=86, method=6)
            print("capa", slug)
        nav.close()


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    if "--capas" in sys.argv:
        capas()
        return
    if "--fotos" in sys.argv:
        for slug in sorted(f.stem for f in FOTOS.glob("*.png")):
            foto(slug)
            print("foto", slug)
        return
    if "--evidencias" in sys.argv:
        evidencias()
        return
    for slug in L.PRO:
        produto(slug)
        print("ok", slug)


if __name__ == "__main__":
    main()
