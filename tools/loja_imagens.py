"""Imagens da prateleira /loja (spec 112 §6), tiradas dos PDFs reais dos guias (fora deste repositório).

Para cada produto: <slug>.webp (1200x750, capa + sumário em leque, usada no card e no checkout), <slug>-capa.webp e
<slug>-p1/p2.webp (as duas páginas com mais diagramas, para o "veja por dentro"). Kits e Coleção: capas em leque.
Rodar no PC do Lucas (lê Desktop/projetos/Mega_Operacao/Esteira_Produtos) e commitar o resultado em public/loja/img.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import loja_dados as L  # noqa: E402

ORIGEM = Path.home() / "Desktop" / "projetos" / "Mega_Operacao" / "Esteira_Produtos"
SAIDA = Path(__file__).resolve().parent.parent / "public" / "loja" / "img"
W, H = 1200, 750


def pdf_de(slug: str) -> Path:
    return sorted((ORIGEM / slug).glob("*.pdf"))[0]


def pagina(doc, i: int, alt: int) -> Image.Image:
    pg = doc[i]
    zoom = alt / pg.rect.height
    pix = pg.get_pixmap(matrix=fitz.Matrix(zoom * 1.0, zoom * 1.0), alpha=False)
    return Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB")


def fundo() -> Image.Image:
    img = Image.new("RGB", (W, H), (244, 244, 245))
    luz = Image.new("L", (W, H), 0)
    ImageDraw.Draw(luz).ellipse((W * 0.15, -H * 0.4, W * 1.05, H * 1.1), fill=255)
    luz = luz.filter(ImageFilter.GaussianBlur(160))
    quente = Image.new("RGB", (W, H), (250, 240, 222))
    return Image.composite(quente, img, luz)


def colar(base: Image.Image, pg: Image.Image, x: int, y: int, ang: float = 0) -> None:
    pg = pg.convert("RGBA")
    if ang:
        pg = pg.rotate(ang, expand=True, resample=Image.BICUBIC)
    sombra = Image.new("RGBA", (pg.width + 80, pg.height + 80), (0, 0, 0, 0))
    m = pg.split()[3].point(lambda a: 90 if a else 0)
    sombra.paste((9, 9, 11, 255), (40, 52), m)
    sombra = sombra.filter(ImageFilter.GaussianBlur(22))
    base.paste(sombra, (x - 40, y - 40), sombra)
    base.paste(pg, (x, y), pg)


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


def produto(slug: str) -> None:
    doc = fitz.open(pdf_de(slug))
    capa = pagina(doc, 0, 640)
    sumario = pagina(doc, 1, 600)
    base = fundo().convert("RGBA")
    colar(base, sumario, 610, 95, -6)
    colar(base, capa, 250, 55, 3)
    base.convert("RGB").save(SAIDA / f"{slug}.webp", quality=86, method=6)
    pagina(doc, 0, 900).save(SAIDA / f"{slug}-capa.webp", quality=88, method=6)
    for k, i in enumerate(paginas_com_diagrama(doc), 1):
        pagina(doc, i, 1100).save(SAIDA / f"{slug}-p{k}.webp", quality=84, method=6)


def leque(slug: str, itens: list[str]) -> None:
    base = fundo().convert("RGBA")
    n = len(itens)
    if n <= 5:
        alt = 560
        passo = min(190, int((W - 420) / max(n - 1, 1)))
        x0 = (W - (passo * (n - 1) + int(alt * 0.707))) // 2
        for k, it in enumerate(itens):
            ang = (k - (n - 1) / 2) * 4
            colar(base, pagina(fitz.open(pdf_de(it)), 0, alt), x0 + k * passo, 95 + int(abs(k - (n - 1) / 2) * 14), -ang)
    else:
        alt = 300
        por_linha = (n + 1) // 2
        passo = int((W - 260) / max(por_linha - 1, 1))
        for k, it in enumerate(itens):
            lin, col = divmod(k, por_linha)
            colar(base, pagina(fitz.open(pdf_de(it)), 0, alt), 40 + col * passo, 40 + lin * 360, (col % 3 - 1) * 3)
    base.convert("RGB").save(SAIDA / f"{slug}.webp", quality=86, method=6)


def main() -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    for slug in L.PRO:
        produto(slug)
        print("ok", slug)
    for slug, k in L.KITS.items():
        leque(slug, k["itens"])
        print("ok", slug)


if __name__ == "__main__":
    main()
