"""Painel do funil (spec 116). As consultas rodam num Postgres de verdade (descartável): defina PAINEL_PG_TESTE com a URL
de um banco vazio só para teste. Sem ela, só os testes sem banco rodam. Umami e rt-canais são simulados."""
import hashlib
import hmac
import json
import os
import sys
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app as api  # noqa: E402
import painel  # noqa: E402
import raiox  # noqa: E402

PG = os.environ.get("PAINEL_PG_TESTE", "")
SENHA = "Senha-de-teste-forte-123"
HASH = painel.hash_senha(SENHA)
precisa_pg = pytest.mark.skipif(not PG, reason="sem PAINEL_PG_TESTE")


def test_senha_scrypt():
    h = painel.hash_senha("abc")
    assert h.startswith("scrypt:") and "$" not in h and painel.senha_ok("abc", h)
    assert not painel.senha_ok("abd", h) and not painel.senha_ok("abc", "lixo") and not painel.senha_ok("abc", "md5:a:b")
    assert painel.hash_senha("abc") != h  # sal novo a cada vez


def test_tel_br_e_assinatura():
    assert painel.tel_br("(62) 99967-1998") == "5562999671998"
    assert painel.tel_br("5562999671998") == "5562999671998"
    ts, corpo = str(int(time.time())), b'{"a":1}'
    ass = "sha256=" + hmac.new(b"seg", f"{ts}.".encode() + corpo, hashlib.sha256).hexdigest()
    assert painel.assinatura_ok("seg", ts, ass, corpo)
    assert not painel.assinatura_ok("seg", ts, ass, b'{"a":2}')
    assert not painel.assinatura_ok("seg", str(int(time.time()) - 900), ass, corpo)  # velho demais


def test_sem_banco_ou_sem_senha_fica_desligado(monkeypatch):
    monkeypatch.setenv("REGUA_LIGADA", "0")
    c = TestClient(api.criar_app("x", "y", banco=raiox.Banco(""), painel_opcoes={"senha_hash": HASH}))
    assert c.post("/api/painel/entrar", json={"senha": SENHA}).status_code == 503
    assert c.get("/api/painel/eu").status_code == 503


def test_produtos_e_rotulos_gerados():
    prod = json.loads(painel.PRODUTOS.read_text(encoding="utf-8"))
    slugs = [p["slug"] for p in prod]
    assert len(prod) > 40 and len(slugs) == len(set(slugs))
    assert {"mentoria-whatsapp", "claude-code", "individual", "gesthor-pro"} <= set(slugs)
    assert all(p["nome"] and p["preco_txt"] and p["onde"] for p in prod)
    rot = json.loads(painel.ROTULOS_VALOR.read_text(encoding="utf-8"))
    assert rot["valores"]["fatura"]["ate20k"] == "Até R$ 20 mil" and rot["perguntas"]["folha"]


# ------------------------------------------------------------------ com Postgres
class Canais:
    """rt-canais falso: guarda o que o painel pediu."""

    def __init__(self):
        self.pedidos, self.estado = [], "pending_auth"

    def __call__(self, req: httpx.Request) -> httpx.Response:
        assert req.headers["authorization"] == "Bearer tok-canais"
        corpo = json.loads(req.content) if req.content else {}
        self.pedidos.append((req.method, req.url.path, corpo))
        p = req.url.path
        if p.endswith("/connections") and req.method == "POST":
            assert corpo["account_id"] == painel.CONTA_ZAP and corpo["login_flow"] == "qr" and corpo["consent"]["accepted"]
            return httpx.Response(201, json={"connection": {"id": "c1", "state": "pending_auth", "external_label": ""}, "step": {"qr": {"data": "2@abc,def"}}})
        if p.endswith("/delivery"):
            return httpx.Response(200, json={"ok": True})
        if p.endswith("/conversations"):
            return httpx.Response(200, json={"conversation_ref": "5562999990001"})
        if p.endswith("/send"):
            return httpx.Response(202, json={"status": "queued"})
        if p.endswith("/disconnect"):
            return httpx.Response(200, json={"ok": True})
        if p.endswith("/connections/c1"):
            return httpx.Response(200, json={"connection": {"id": "c1", "state": self.estado, "external_label": "+55 62 99967-1998"},
                                             "step": {"qr": {"data": "2@abc,ghi"}} if self.estado == "pending_auth" else {}})
        return httpx.Response(404, json={})


def umami(req: httpx.Request) -> httpx.Response:
    if req.url.path == "/api/auth/login":
        return httpx.Response(200, json={"token": "t"})
    assert req.headers["authorization"] == "Bearer t"
    if req.url.path.endswith("/stats"):
        return httpx.Response(200, json={k: {"value": v} for k, v in {"visitors": 9, "visits": 12, "pageviews": 40, "bounces": 3, "totaltime": 600}.items()})
    if req.url.path.endswith("/pageviews"):
        return httpx.Response(200, json={"pageviews": [{"x": "2026-12-20", "y": 30}], "sessions": [{"x": "2026-12-20", "y": 10}]})
    if req.url.path.endswith("/metrics"):
        if req.url.params["type"] == "url":
            return httpx.Response(200, json=[{"x": "/diagnostico/", "y": 21}, {"x": "/diagnostico/?utm_source=ig", "y": 4}, {"x": "/loja/", "y": 6}])
        return httpx.Response(200, json=[{"x": "ig", "y": 3}])
    return httpx.Response(404)


@pytest.fixture()
def pg():
    import psycopg
    with psycopg.connect(PG, autocommit=True) as c:
        c.execute("drop table if exists raiox_sessao, raiox_lead, raiox_agendamento, venda, raiox_regua, painel_sessao, painel_zap, painel_msg cascade")
    b = raiox.Banco(PG)
    b.progresso("s1", 3, "A", "", {"perfil": "A", "quem": "dono", "ramo": "food", "fatura": "ate50k"}, {"utm_source": "ig", "utm_campaign": "dez", "aparelho": "celular"}, False)
    b.progresso("s2", 99, "A", "mentoria-whatsapp", {"perfil": "A", "fatura": "ate200k"}, {"ref": "https://www.google.com/"}, True)
    b.progresso("s3", 99, "C", "claude-code", {"perfil": "C"}, {}, True)
    b.progresso("s4", 1, "B", "", {"perfil": "B"}, {}, False)  # anônimo, parou
    b.lead("s1", "Ana Parou", "(62) 99999-0001", "ana@x.com", 0, "", {"perfil": "A"})
    b.lead("s1", "Ana Parou", "62999990001", "ana@x.com", 0, "", {"perfil": "A"})  # mesmo telefone: conta 1
    b.lead("s2", "Bruno Call", "62999990002", "bruno@x.com", 0, "mentoria-whatsapp", {})
    b.lead("s3", "Carla Comprou", "62999990003", "carla@x.com", 0, "claude-code", {})
    from datetime import datetime, timedelta, timezone
    b.agendamento("s2", datetime.now(timezone.utc) + timedelta(days=1), "Bruno Call", "62999990002", "bruno@x.com", 0, "ev", "https://meet.google.com/x")
    b.venda("p1", "claude-code", "o1", 97.0, "carla@x.com", "62999990003", "Carla Comprou")
    return b


def cliente(pg, monkeypatch, canais=None):
    monkeypatch.setenv("REGUA_LIGADA", "0")
    monkeypatch.setenv("PAINEL_COOKIE_INSEGURO", "1")
    canais = canais or Canais()
    op = {"senha_hash": HASH, "umami": painel.Umami("http://umami", "u", "s", "site", transport=httpx.MockTransport(umami)),
          "zap": painel.Zap("http://rt-gateway:8100", "tok-canais", transport=httpx.MockTransport(canais)), "webhook_base": "http://checkout:8080"}
    a = api.criar_app("x", "y", banco=pg, agenda=raiox.Agenda("", ""), painel_opcoes=op)
    return TestClient(a), canais


def entrar(c):
    r = c.post("/api/painel/entrar", json={"senha": SENHA})
    assert r.status_code == 200, r.text
    return c


@precisa_pg
def test_senha_errada_bloqueio_e_cookie(pg, monkeypatch):
    c, _ = cliente(pg, monkeypatch)
    assert c.get("/api/painel/eu").status_code == 401
    assert c.post("/api/painel/entrar", json={"senha": "errada"}).status_code == 401
    entrar(c)
    ck = c.cookies.get("rt_painel")
    assert ck and len(ck) > 30
    # no banco fica só o hash do token
    assert pg.linhas("select count(*) as n from painel_sessao where token=%s", (painel._sha(ck),))[0]["n"] == 1
    assert pg.linhas("select count(*) as n from painel_sessao where token=%s", (ck,))[0]["n"] == 0
    assert c.get("/api/painel/eu").json() == {"ok": True}
    # POST sem o cabeçalho do painel é recusado (CSRF)
    assert c.post("/api/painel/zap/desconectar").status_code == 403
    entrar(c)  # login certo não conta para o bloqueio
    for _ in range(4):
        assert c.post("/api/painel/entrar", json={"senha": "errada"}).status_code == 401
    assert c.post("/api/painel/entrar", json={"senha": SENHA}).status_code == 429  # 5 senhas erradas em 15 min
    c.post("/api/painel/sair", headers={"x-painel": "1"})
    assert c.get("/api/painel/eu").status_code == 401


@precisa_pg
def test_resumo_funil(pg, monkeypatch):
    c, _ = cliente(pg, monkeypatch)
    r = entrar(c).get("/api/painel/resumo?dias=7").json()
    f = r["funil"]
    assert (f["comecou"], f["p1"], f["p3"], f["p4"], f["resultado"]) == (4, 4, 3, 2, 2)
    assert (f["contato"], f["agendou"], f["comprou"], f["faturado"]) == (3, 1, 1, 97.0)
    assert r["visitas"] == {"pessoas": 9, "visitas": 12, "paginas": 40, "diagnostico": 25}
    assert {o["origem"]: o["sessoes"] for o in r["origens"]} == {"ig": 1, "google.com": 1, "direto": 2}
    assert r["campanhas"][0]["campanha"] == "dez"
    assert len(r["hoje"]["calls"]) == 1 and r["hoje"]["parou_24h"] == 2


@precisa_pg
def test_pessoas_filtros(pg, monkeypatch):
    c, _ = cliente(pg, monkeypatch)
    entrar(c)
    todos = c.get("/api/painel/pessoas?dias=7").json()
    nomes = {p["nome"]: p for p in todos["pessoas"]}
    assert set(nomes) == {"Ana Parou", "Bruno Call", "Carla Comprou"}  # Ana deduplicada pelo telefone
    assert nomes["Ana Parou"]["parou"] and nomes["Ana Parou"]["passo"] == 3 and nomes["Ana Parou"]["respostas"]["ramo"] == "food"
    assert nomes["Bruno Call"]["agendou"] and not nomes["Bruno Call"]["parou"]
    assert nomes["Carla Comprou"]["comprou"] and nomes["Carla Comprou"]["compras"][0]["slug"] == "claude-code"
    assert nomes["Ana Parou"]["wa"] == "5562999990001"
    assert todos["valores"]["valores"]["ramo"]["food"]
    assert [p["nome"] for p in c.get("/api/painel/pessoas?filtro=parou").json()["pessoas"]] == ["Ana Parou"]
    assert [p["nome"] for p in c.get("/api/painel/pessoas?filtro=agendou").json()["pessoas"]] == ["Bruno Call"]
    assert [p["nome"] for p in c.get("/api/painel/pessoas?filtro=comprou").json()["pessoas"]] == ["Carla Comprou"]
    assert [p["nome"] for p in c.get("/api/painel/pessoas?q=bruno@").json()["pessoas"]] == ["Bruno Call"]
    anon = c.get("/api/painel/pessoas?filtro=anonimos").json()["pessoas"]
    assert [a["sessao"] for a in anon] == ["s4"]


@precisa_pg
def test_vendas_agenda_produtos_metricas(pg, monkeypatch):
    c, _ = cliente(pg, monkeypatch)
    entrar(c)
    v = c.get("/api/painel/vendas").json()
    assert v["total"] == 97.0 and v["vendas"][0]["nome"] == "Carla Comprou" and v["vendas"][0]["produto"] == api.OFERTAS["claude-code"]["nome"]
    ag = c.get("/api/painel/agenda").json()
    assert [x["nome"] for x in ag["calls"]] == ["Bruno Call"] and ag["calls"][0]["oferta"] == "mentoria-whatsapp" and ag["livres"] == []
    assert len(c.get("/api/painel/produtos").json()["produtos"]) > 40
    m = c.get("/api/painel/metricas?dias=30").json()
    assert m["stats"]["visitors"]["value"] == 9 and m["url"][0]["x"] == "/diagnostico/" and m["serie"]["pageviews"][0]["y"] == 30
    assert c.get("/api/painel/resumo", headers={}).headers["cache-control"] == "no-store"


@precisa_pg
def test_whatsapp_conectar_webhook_enviar(pg, monkeypatch):
    c, canais = cliente(pg, monkeypatch)
    entrar(c)
    H = {"x-painel": "1"}
    assert c.post("/api/painel/zap/enviar", json={"telefone": "62999990001", "texto": "oi"}, headers=H).status_code == 409  # ainda não conectado
    z = c.post("/api/painel/zap/conectar", headers=H).json()
    assert z["estado"] == "pending_auth" and "<svg" in z["qr_svg"]
    put = [p for p in canais.pedidos if p[1].endswith("/delivery")][0][2]
    assert put["webhook_url"] == "http://checkout:8080/api/painel/zap/webhook" and len(put["webhook_secret"]) > 30
    segredo = put["webhook_secret"]

    def mandar(ev, seg=segredo):
        corpo = json.dumps(ev).encode()
        ts = str(int(time.time()))
        ass = "sha256=" + hmac.new(seg.encode(), f"{ts}.".encode() + corpo, hashlib.sha256).hexdigest()
        return c.post("/api/painel/zap/webhook", content=corpo, headers={"x-luar-timestamp": ts, "x-luar-signature": ass, "content-type": "application/json"})

    assert mandar({"type": "connection.state", "state": {"state": "connected"}}, seg="outro").status_code == 401
    assert mandar({"type": "connection.state", "state": {"state": "connected"}}).json() == {"ok": True}
    assert c.get("/api/painel/zap").json()["estado"] == "connected"
    r = c.post("/api/painel/zap/enviar", json={"telefone": "(62) 99999-0001", "texto": "Oi, Ana!", "nome": "Ana Parou", "chave": "k1"}, headers=H)
    assert r.status_code == 200, r.text
    send = [p for p in canais.pedidos if p[1].endswith("/send")]
    assert len(send) == 1 and send[0][2]["text"] == "Oi, Ana!" and send[0][2]["conversation_ref"] == "5562999990001"
    assert [p for p in canais.pedidos if p[1].endswith("/conversations")][0][2]["phone"] == "5562999990001"
    # mesma chave não manda de novo
    assert c.post("/api/painel/zap/enviar", json={"telefone": "62999990001", "texto": "Oi, Ana!", "chave": "k1"}, headers=H).json()["repetido"]
    assert len([p for p in canais.pedidos if p[1].endswith("/send")]) == 1
    # resposta da Ana chega pelo webhook
    ev = {"type": "message.created", "event_id": "e1", "conversation": {"external_id": "5562999990001", "contact": {"name": "Ana"}},
          "message": {"external_id": "m1", "direction": "incoming", "text": "Oi Lucas, quero sim"}}
    assert mandar(ev).json() == {"ok": True}
    mandar(ev)  # repetido não duplica
    msgs = c.get("/api/painel/zap/conversas?tel=62999990001").json()["mensagens"]
    assert [(m["direcao"], m["texto"]) for m in msgs] == [("out", "Oi, Ana!"), ("in", "Oi Lucas, quero sim")]
    conv = c.get("/api/painel/zap/conversas").json()["conversas"]
    assert len(conv) == 1 and conv[0]["lead"] == "Ana Parou" and conv[0]["total"] == 2
    assert c.get("/api/painel/pessoas?filtro=parou").json()["pessoas"][0]["msgs"] == 2
    assert c.get("/api/painel/resumo").json()["hoje"]["msgs_novas"] == 1
    assert c.post("/api/painel/zap/desconectar", headers=H).json()["estado"] == "disconnected"
