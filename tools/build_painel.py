"""Rótulos do painel do funil (spec 116): lê as perguntas do Raio-X (public/diagnostico/raiox.js) e grava
checkout_api/painel_rotulos.json = {"perguntas": {chave: texto}, "valores": {chave: {valor: texto}}}.
A tabela de produtos (checkout_api/painel_produtos.json) sai do estudo do funil (specs/114_estudo/pdf.py).
Uso: python tools/build_painel.py"""
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
JS = (RAIZ / "public/diagnostico/raiox.js").read_text(encoding="utf-8")
SAIDA = RAIZ / "checkout_api/painel_rotulos.json"

PAR = re.compile(r"\[\s*'([^']*)'\s*,\s*'([^']*)'")
VT = re.compile(r"\{\s*v:\s*'([^']*)'\s*,\s*t:\s*'([^']*)'")


def listas() -> dict[str, list[tuple[str, str]]]:
    """var NOME = [['v', 't', ...], ...] (inclui o .concat([...]) do INVESTE_BC)."""
    out = {}
    for m in re.finditer(r"^  var ([A-Z_]+) = \[", JS, re.M):
        fins = [x for x in (JS.find("\n  var ", m.end()), JS.find("\n  function ", m.end())) if x > 0]
        fim = min(fins) if fins else len(JS)
        out[m.group(1)] = PAR.findall(JS[m.end() - 1:fim])
    return out


def main() -> None:
    ls = listas()
    perguntas, valores = {}, {}
    cab = list(re.finditer(r"^    (\w+): \{ (?:chave: '(\w+)', )?q: '([^']*)'", JS, re.M))
    for i, m in enumerate(cab):
        chave = m.group(2) or m.group(1)
        trecho = JS[m.end():cab[i + 1].start() if i + 1 < len(cab) else JS.find("\n  }", m.end())]
        perguntas.setdefault(chave, m.group(3))
        vals = valores.setdefault(chave, {})
        for v, t in VT.findall(trecho):
            vals.setdefault(v, t)
        for nome in re.findall(r"ops\((\w+)\)", trecho):
            for v, t in ls.get(nome, []):
                vals.setdefault(v, t)
    assert perguntas.get("perfil") and valores["fatura"].get("ate20k") and valores["investe"].get("ate100"), "raiox.js mudou de formato"
    SAIDA.write_text(json.dumps({"perguntas": perguntas, "valores": valores}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{SAIDA.name}: {len(perguntas)} perguntas, {sum(len(v) for v in valores.values())} respostas")


if __name__ == "__main__":
    main()
