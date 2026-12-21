"""Imagens da prateleira /loja (spec 112 §6).

- python loja_imagens.py --fotos: <slug>.webp (1200x800) de cada item da loja a partir das fotos geradas
  (specs/112_produtos/loja_fotos/<slug>.png, gerador specs/112_produtos/tools/fotos_loja.py). Card, página e checkout.
- python loja_imagens.py --evidencias: evid-cam-* (print do painel, fotos de evento e clipes do sistema de câmeras rodando),
  de specs/112_produtos/evidencias/visao-cameras (gerador tools/evidencia_cameras.py). Loja e story do funil.
- python loja_imagens.py: tira dos PDFs reais dos guias <slug>-capa.webp (criativos) e <slug>-p1/p2.webp (as duas
  páginas com mais diagramas, para o "Por dentro do guia"). Desde 21/12/2026 o <slug>.webp não sai mais do PDF.
Rodar no PC do Lucas (lê Desktop/projetos/Mega_Operacao e new_ragente/specs) e commitar o resultado em public/loja/img.
"""
from __future__ import annotations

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


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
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
