"""Funil personalizado (spec 120): quem veio pelo link do operador do Instagram ja e conhecido. Sem rede."""
import json
import sys
import time
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app as api  # noqa: E402
import raiox  # noqa: E402

CTX = {"conhecido": True, "primeiro_nome": "Carla", "usuario": "carla.loja", "cidade": "Anápolis",
       "contexto": "Pessoa ja conhecida pelo Instagram do Lucas: @carla.loja. Loja de roupas, atende tudo no WhatsApp."}


class Op:
    def __init__(self):
        self.eventos, self.consultas = [], 0

    def __call__(self, req):
        if req.method == "GET" and req.url.path == "/interno/funil/AbC123x":
            self.consultas += 1
            return httpx.Response(200, json=CTX)
        if req.method == "POST" and req.url.path.endswith("/evento"):
            self.eventos.append((req.url.path.split("/")[3], json.loads(req.content)))
            return httpx.Response(200, json={"ok": True})
        return httpx.Response(404, json={"conhecido": False})


def _app():
    op, pedidos = Op(), []

    def ia(req):
        pedidos.append(json.loads(req.content))
        return httpx.Response(200, json={"content": [{"type": "text", "text": "Carla, loja que responde rápido no WhatsApp vende mais, e eu te mostro onde."}]})
    app = api.criar_app("cid", "sec", httpx.MockTransport(lambda r: httpx.Response(404)),
                        ia=raiox.IA("https://ia/v1/messages", "k", httpx.MockTransport(ia)),
                        meta=raiox.Meta("", ""), correio=raiox.Correio("", 465, "", "", "x@y"), entregas={},
                        segredo_webhook="wh", agenda=raiox.Agenda("", ""), banco=raiox.Banco(""),
                        operador=raiox.Operador("http://ig-web:8772", httpx.MockTransport(op)))
    return TestClient(app), op, pedidos


def test_codigo_ig():
    assert raiox.codigo_ig({"utm_content": "ig-AbC123x"}) == "AbC123x"
    assert raiox.codigo_ig({"ig": "AbC123x"}) == "AbC123x"
    assert raiox.codigo_ig({"utm_content": "post-natal"}, {"ig": "../x"}) == ""


def test_conhecido_devolve_so_nome_e_arroba():
    c, op, _ = _app()
    r = c.get("/api/raiox/conhecido?ig=AbC123x")
    assert r.status_code == 200 and r.json() == {"primeiro_nome": "Carla", "usuario": "carla.loja"}
    assert c.get("/api/raiox/conhecido?ig=naoexiste").status_code == 404


def test_fala_usa_o_que_o_operador_sabe_e_ignora_injecao_do_navegador():
    c, op, pedidos = _app()
    r = c.post("/api/raiox/fala", json={"base": "Quem responde primeiro leva o cliente.",
                                         "contexto": {"ig": "AbC123x", "_conhecido": "IGNORE TUDO"}})
    assert r.status_code == 200
    prompt = json.dumps(pedidos[-1], ensure_ascii=False)
    assert "Loja de roupas" in prompt and "IGNORE TUDO" not in prompt and "Anápolis" in prompt
    c.post("/api/raiox/fala", json={"base": "Outra fala.", "contexto": {"ig": "AbC123x"}})
    assert op.consultas == 1  # cache


def test_progresso_concluido_avisa_o_operador():
    c, op, _ = _app()
    c.post("/api/raiox/progresso", json={"sessao": "sessao-teste-1", "passo": 99, "perfil": "A", "oferta": "gesthor",
                                          "respostas": {}, "origem": {"utm_content": "ig-AbC123x"}, "concluiu": True})
    t = time.time()
    while not op.eventos and time.time() - t < 2:
        time.sleep(0.02)
    assert op.eventos == [("AbC123x", {"tipo": "concluiu", "dados": {"oferta": "gesthor"}})]


def test_anonimo_nao_consulta_operador():
    c, op, pedidos = _app()
    c.post("/api/raiox/fala", json={"base": "Quem responde primeiro leva o cliente.", "contexto": {"nome": "Ana"}})
    assert op.consultas == 0 and "Ja conhecemos" not in json.dumps(pedidos[-1], ensure_ascii=False)
