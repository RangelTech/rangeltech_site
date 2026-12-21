"""Chat Raio-X (spec 111 §18): IA, lead, agenda, eventos, entrega do bump. Tudo simulado (sem rede)."""
import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app as api  # noqa: E402
import raiox  # noqa: E402


class Fakes:
    def __init__(self):
        self.ia_resposta, self.ia_status, self.ia_pedidos = "Boa, dono de oficina em Goiânia que já fatura sai na frente.", 200, []
        self.capi, self.ocupado, self.marcados = [], [], []
        self.pedido_status, self.pedido_oferta = "paid", "3fp3mje"

    def ia(self, req):
        self.ia_pedidos.append(json.loads(req.content))
        if self.ia_status != 200:
            return httpx.Response(self.ia_status, json={})
        return httpx.Response(200, json={"content": [{"type": "text", "text": self.ia_resposta}]})

    def meta(self, req):
        self.capi.append(dict(httpx.QueryParams(req.content.decode())))
        return httpx.Response(200, json={"events_received": 1})

    def agenda(self, req):
        b = json.loads(req.content)
        assert b["segredo"] == "seg"
        if b["acao"] == "ocupado":
            return httpx.Response(200, json={"ocupado": self.ocupado})
        if b["acao"] == "marcar":
            self.marcados.append(b)
            return httpx.Response(200, json={"id": "ev1", "meet": "https://meet.google.com/abc", "link": "x"})
        return httpx.Response(200, json={"erro": "acao"})

    def cakto(self, req):
        p = req.url.path
        if p == "/public_api/token/":
            return httpx.Response(200, json={"access_token": "tok", "expires_in": 36000})
        if p.startswith("/public_api/orders/"):
            return httpx.Response(200, json={"id": p.split("/")[-2], "status": self.pedido_status, "offer": {"id": self.pedido_oferta}})
        return httpx.Response(404, json={})


@pytest.fixture
def rx():
    f = Fakes()
    correio = raiox.Correio("", 465, "", "", "comercial@rangeltech.net")
    app = api.criar_app("cid", "sec", httpx.MockTransport(f.cakto),
                        ia=raiox.IA("https://ia/v1/messages", "k", httpx.MockTransport(f.ia)),
                        meta=raiox.Meta("px", "tk", httpx.MockTransport(f.meta)), correio=correio,
                        entregas={"claude": "https://e/claude/", "prompts": "https://e/prompts/", "agentes9": "https://e/a9/"},
                        segredo_webhook="wh", agenda=raiox.Agenda("https://agenda", "seg", httpx.MockTransport(f.agenda)),
                        banco=raiox.Banco(""))
    return TestClient(app), f, correio


def esperar(cond, s=2.0):
    t = time.time()
    while time.time() - t < s:
        if cond():
            return True
        time.sleep(0.02)
    return False


def test_fala_ajustada_pela_ia_e_cai_na_pronta_se_falhar(rx):
    c, f, _ = rx
    r = c.post("/api/raiox/fala", json={"base": "Boa. Dono que procura IA sai na frente.", "contexto": {"ramo": "oficina", "cidade": "Goiânia"}})
    assert r.json()["texto"].startswith("Boa, dono de oficina")
    assert f.ia_pedidos[-1]["model"] == "rt-site-claude"  # fala tem pressa: combo Claude (Qwen é reserva dentro dele)
    f.ia_status = 500
    assert c.post("/api/raiox/fala", json={"base": "Fala pronta que vale sempre."}).json()["texto"] == "Fala pronta que vale sempre."


def test_fala_tira_emoji_e_travessao(rx):
    c, f, _ = rx
    f.ia_resposta = "Boa — você está no caminho certo 🚀 e sai na frente."
    t = c.post("/api/raiox/fala", json={"base": "Boa, caminho certo."}).json()["texto"]
    assert "—" not in t and "🚀" not in t


def test_texto_livre_encaixa_opcao_ou_responde_duvida(rx):
    c, f, _ = rx
    f.ia_resposta = 'ok {"opcao": 1, "duvida": false, "texto": "Boa, comércio é onde a IA paga mais rápido."}'
    r = c.post("/api/raiox/livre", json={"pergunta": "Qual o ramo?", "opcoes": ["Serviço", "Comércio"], "texto": "tenho uma loja de roupa"}).json()
    assert r["opcao"] == 1 and not r["duvida"]
    f.ia_resposta = '{"opcao": null, "duvida": true, "texto": "Não é golpe: a Rangel Tech tem CNPJ ativo em Goiânia."}'
    r = c.post("/api/raiox/livre", json={"pergunta": "Qual o ramo?", "opcoes": ["Serviço"], "texto": "isso é golpe?"}).json()
    assert r["opcao"] is None and r["duvida"] and "CNPJ" in r["texto"]
    f.ia_resposta = '{"opcao": 9}'
    assert c.post("/api/raiox/livre", json={"opcoes": ["a"], "texto": "x"}).json()["opcao"] is None
    assert c.post("/api/raiox/livre", json={"opcoes": ["a"], "texto": ""}).status_code == 400


def test_resultado_tres_passos(rx):
    c, f, _ = rx
    f.ia_resposta = '{"passos": ["Mapear onde o caixa vaza hoje", "Colocar o agente no WhatsApp das vendas", "Marcar o Raio-X para fechar o plano"]}'
    assert len(c.post("/api/raiox/resultado", json={"contexto": {}, "oferta": "Raio-X"}).json()["passos"]) == 3
    f.ia_status = 500
    assert c.post("/api/raiox/resultado", json={"contexto": {}}).json()["passos"] == []


def test_nota_do_lead():
    assert raiox.nota({"perfil": "A", "investe": "15kmais", "fatura": "1mmais", "dores": ["a", "b", "c", "d"], "perda": "50kmais", "prazo": "30d"}) == 100
    assert raiox.nota({"investe": "ate100"}) == 5
    assert raiox.nota({}) == 0


def test_lead_manda_ficha_e_evento(rx):
    c, f, correio = rx
    r = c.post("/api/raiox/lead", json={"nome": "Marcos Lima", "whatsapp": "(62) 98888-7777", "oferta": "Raio-X → projeto",
                                        "respostas": {"perfil": "A", "investe": "15kmais", "fatura": "ate200k", "ramo": "oficina"},
                                        "rotulos": {"ramo": "Oficina mecânica"}, "event_id": "ev-1", "fbp": "fb.1.1.1"})
    assert r.status_code == 200 and r.json()["nota"] == 76
    m = correio.enviados[-1]
    assert "[Raio-X 76] Marcos Lima" in m["Subject"] and "Oficina mecânica" in m.get_body(("html",)).get_content()
    assert esperar(lambda: f.capi)
    ev = json.loads(f.capi[-1]["data"])[0]
    assert ev["event_name"] == "Lead" and ev["event_id"] == "ev-1" and len(ev["user_data"]["ph"][0]) == 64
    assert c.post("/api/raiox/lead", json={"nome": "A", "whatsapp": "1"}).status_code == 400


def test_lead_limite_por_ip(rx):
    c, _, _ = rx
    for _ in range(6):
        c.post("/api/raiox/lead", json={"nome": "Ana Souza", "whatsapp": "62999999999"})
    assert c.post("/api/raiox/lead", json={"nome": "Ana Souza", "whatsapp": "62999999999"}).status_code == 429


def test_evento_so_da_lista(rx):
    c, f, _ = rx
    assert c.post("/api/raiox/evento", json={"evento": "RaioXPasso", "event_id": "e", "dados": {"passo": 3}}).status_code == 200
    assert c.post("/api/raiox/evento", json={"evento": "Purchase"}).status_code == 400


def test_horarios_respeitam_janela_folga_e_ocupado():
    f = Fakes()
    ag = raiox.Agenda("https://agenda", "seg", httpx.MockTransport(f.agenda))
    seg = datetime(2026, 12, 21, 8, 0, tzinfo=raiox.BRT)  # segunda 8h
    f.ocupado = [["2026-12-21T15:30:00-03:00", "2026-12-21T16:00:00-03:00"]]
    dias = ag.horarios(agora=seg, dias_uteis=3)
    hoje = dias[0]["horarios"]
    horas = [h["hora"] for h in hoje]
    assert horas[0] == "14:00"  # aviso mínimo de 4 h: antes das 12h não dá
    assert "15:00" not in horas and "15:30" not in horas and "16:00" not in horas and "16:30" in horas  # folga de 15 min
    assert dias[1]["rotulo"] == "terça, 22/12" and len(dias[1]["horarios"]) == 14
    assert [d["data"] for d in dias] == ["2026-12-21", "2026-12-22", "2026-12-23"]  # 24 e 25 são feriado


def test_agendar_marca_com_meet_e_manda_ficha(rx):
    c, f, correio = rx
    seg = datetime.now(raiox.BRT) + timedelta(days=7)
    while seg.weekday() >= 5 or seg.date() in raiox.FERIADOS:
        seg += timedelta(days=1)
    inicio = seg.replace(hour=10, minute=0, second=0, microsecond=0)
    r = c.post("/api/raiox/agendar", json={"nome": "Marcos Lima", "whatsapp": "62988887777", "email": "marcos@ex.com",
                                           "inicio": inicio.isoformat(), "respostas": {"perfil": "A", "investe": "ate15k"}})
    assert r.status_code == 200, r.text
    assert r.json()["meet"] == "https://meet.google.com/abc" and "10:00" in r.json()["quando"]
    assert f.marcados[-1]["email"] == "marcos@ex.com" and "Nota do lead" in f.marcados[-1]["descricao"]
    assert "Call marcada" in correio.enviados[-1]["Subject"]
    # horário que foi ocupado no meio do caminho
    f.ocupado = [[inicio.isoformat(), (inicio + timedelta(minutes=30)).isoformat()]]
    assert c.post("/api/raiox/agendar", json={"nome": "Ana Souza", "whatsapp": "62999999999", "email": "a@b.com", "inicio": inicio.isoformat()}).status_code == 409
    # sábado, fora da janela, sem e-mail
    sab = inicio + timedelta(days=(5 - inicio.weekday()))
    assert c.post("/api/raiox/agendar", json={"nome": "Ana Souza", "whatsapp": "62999999999", "email": "a@b.com", "inicio": sab.isoformat()}).status_code == 400
    assert c.post("/api/raiox/agendar", json={"nome": "Ana Souza", "whatsapp": "62999999999", "email": "a@b.com",
                                              "inicio": inicio.replace(hour=13).isoformat()}).status_code == 400
    assert c.post("/api/raiox/agendar", json={"nome": "Ana Souza", "whatsapp": "62999999999", "email": "",
                                              "inicio": inicio.isoformat()}).status_code == 400


def test_status_pago_mostra_entregas_do_combo(rx):
    c, f, _ = rx
    pid = "11111111-2222-3333-4444-555555555555"
    e = c.get(f"/api/checkout/status/{pid}?p=claude-code-prompts").json()
    assert e["pago"] and [x["url"] for x in e["entregas"]] == ["https://e/claude/", "https://e/prompts/"]
    # oferta do pedido não bate com o produto pedido: não mostra
    assert "entregas" not in c.get(f"/api/checkout/status/{pid}?p=claude-code").json()
    f.pedido_status = "waiting_payment"
    assert "entregas" not in c.get(f"/api/checkout/status/{pid}?p=claude-code-prompts").json()


def test_webhook_entrega_o_bump_por_email(rx):
    c, f, correio = rx
    corpo = {"secret": "wh", "event": "purchase_approved", "data": {"id": "p1", "amount": 124, "offer": {"id": "3fp3mje"},
                                                                    "customer": {"name": "Ana Souza", "email": "ana@ex.com", "phone": "62999999999"}}}
    assert c.post("/api/checkout/webhook", json={**corpo, "secret": "errado"}).status_code == 403
    assert c.post("/api/checkout/webhook", json=corpo).json() == {"ok": True}
    para = [(m["To"], m["Subject"]) for m in correio.enviados]
    assert any(t == "ana@ex.com" and s.startswith("Seu acesso: Claude Code: do zero ao sistema no ar") and "100 prompts" in s for t, s in para)
    corpo_bump = next(m for m in correio.enviados if m["To"] == "ana@ex.com").get_body(("html",)).get_content()
    assert "https://e/prompts/" in corpo_bump and "https://e/claude/" not in corpo_bump  # o principal a Cakto já entrega
    assert any("[Venda]" in s for _, s in para)
    assert c.post("/api/checkout/webhook", json=corpo).json().get("repetido")
    assert esperar(lambda: any(json.loads(x["data"])[0]["event_name"] == "Purchase" for x in f.capi))


def test_ofertas_tem_bumps_e_pos_compra():
    o = api.OFERTAS
    for base, combo in (("claude-code", "claude-code-prompts"), ("mentoria-whatsapp", "mentoria-whatsapp-agentes"), ("caixai", "caixai-agentes")):
        assert o[base]["bump"] == combo and o[combo]["valor"] > o[base]["valor"]
    assert o["caixai"]["valor"] == 5990.0 and o["caixai-sem-ia"]["valor"] == 2490.0
    assert o["acompanhamento"]["valor"] == 197.0 and o["acompanhamento-mensal"]["valor"] == 97.0


def test_resultado_alterna_modelos_e_tenta_o_outro_se_falhar():
    pedidos, falha = [], {"modelo": ""}

    def ia(req):
        j = json.loads(req.content); pedidos.append(j["model"])
        if j["model"] == falha["modelo"]:
            return httpx.Response(500)
        return httpx.Response(200, json={"content": [{"type": "text", "text": '{"passos": ["Passo um bem claro", "Passo dois bem claro", "Passo tres bem claro"]}'}]})

    cli = raiox.IA("https://ia/v1/messages", "k", httpx.MockTransport(ia))
    assert len(raiox.resultado(cli, {}, "x")) == 3
    assert len(raiox.resultado(cli, {}, "x")) == 3
    assert set(pedidos) == {"rt-site-claude", "rt-site-qwen"}  # alterna
    pedidos.clear(); falha["modelo"] = "rt-site-qwen"
    raiox.resultado(cli, {}, "x"); raiox.resultado(cli, {}, "x")
    assert len(raiox.resultado(cli, {}, "x")) == 3 and pedidos.count("rt-site-claude") == 3  # Qwen falhou: Claude cobre


def test_texto_livre_aceita_opcao_como_texto():
    cli = raiox.IA("https://ia/v1/messages", "k", httpx.MockTransport(lambda r: httpx.Response(200, json={"content": [{"type": "text", "text": '{"opcao": "0", "duvida": false, "texto": "Boa, dono."}'}]})))
    assert raiox.livre(cli, "Quem é você?", ["Sou dono", "Trabalho"], "tenho uma padaria", {})["opcao"] == 0


def _ia_sequencia(respostas):
    """IA falsa que devolve as respostas em ordem (para testar o revisor + refação)."""
    fila, pedidos = list(respostas), []

    def h(req):
        pedidos.append(json.loads(req.content)["messages"][0]["content"])
        return httpx.Response(200, json={"content": [{"type": "text", "text": fila.pop(0) if fila else ""}]})
    return raiox.IA("https://ia/v1/messages", "k", httpx.MockTransport(h)), pedidos


def test_fala_revisada_refaz_quando_perde_o_numero_e_cai_na_pronta_se_insistir():
    base = "Só 3 em cada 10 donos sabem quanto vão faturar."
    ia, ped = _ia_sequencia(["Poucos donos sabem quanto vão faturar no mês.", "Só 3 em cada 10 donos de oficina sabem quanto vão faturar."])
    assert raiox.fala(ia, base, {"ramo": "oficina"}) == "Só 3 em cada 10 donos de oficina sabem quanto vão faturar."
    assert "faltou manter" in ped[1]
    ia, _ = _ia_sequencia(["Aqui em Goiânia poucos sabem, 3 em cada 10.", "Aqui em Goiânia, 3 em cada 10 sabem."])
    assert raiox.fala(ia, base, {}) == base  # cidade inventada duas vezes: vale a pronta


def test_resultado_revisado_nao_indica_terceiro_nem_call_em_compra_direta():
    ruim = '{"passos": ["Contrate um dev freelancer para o banco", "Teste com usuarios reais por uma semana", "Marque um Raio-X comigo"]}'
    bom = '{"passos": ["Organizar banco e login com o meu passo a passo", "Testar com usuarios reais por uma semana", "Seguir na mentoria comigo no WhatsApp"]}'
    ia, ped = _ia_sequencia([ruim, bom])
    assert raiox.resultado(ia, {}, "Mentoria: Mentoria no WhatsApp (compra direta no site, sem call)")[0].startswith("Organizar")
    assert "freelancer" in ped[1] and "sem call" in ped[1]
    ia, _ = _ia_sequencia([ruim, ruim])
    assert raiox.resultado(ia, {}, "Mentoria (compra direta no site, sem call)") == []  # front usa os passos padrão


def test_texto_livre_revisado_nao_inventa_preco():
    ia, _ = _ia_sequencia(['{"opcao": null, "duvida": true, "texto": "Custa R$ 1.500 por mes."}',
                           '{"opcao": null, "duvida": true, "texto": "O preco certo aparece no seu resultado, em 2 minutos."}'])
    r = raiox.livre(ia, "Quanto fatura?", ["Ate 20 mil"], "quanto custa?", {})
    assert r["duvida"] and "R$" not in r["texto"]


# ------------------------------------------------------------------ §22 régua de quem não marcou call
class BancoFalso:
    def __init__(self):
        self.marcas = []

    def regua_marca(self, lead_id, etapas):
        self.marcas.append((lead_id, list(etapas)))


def _utc(ano, mes, dia, hora_brt):
    return datetime(ano, mes, dia, hora_brt, 0, tzinfo=raiox.BRT)


def test_etapa_regua_24h_72h_e_domingo():
    qua = _utc(2026, 12, 16, 11)  # quarta
    assert raiox.etapa_regua(qua, [], qua + timedelta(hours=10)) == ("", [])
    assert raiox.etapa_regua(qua, [], qua + timedelta(hours=24))[0] == "24h"
    assert raiox.etapa_regua(qua, ["24h"], qua + timedelta(hours=30)) == ("", [])
    assert raiox.etapa_regua(qua, ["24h"], qua + timedelta(hours=73))[0] == "72h"
    dom = _utc(2026, 12, 20, 12)
    e, marca = raiox.etapa_regua(qua, ["24h", "72h"], dom)
    assert e == "domingo" and "domingo-20261220" in marca
    assert raiox.etapa_regua(qua, marca, dom + timedelta(hours=2)) == ("", [])
    # domingo engole os anteriores de quem fez no sábado
    sab = _utc(2026, 12, 19, 9)
    e, marca = raiox.etapa_regua(sab, [], dom)
    assert e == "domingo" and "24h" in marca and "72h" in marca


def test_regua_fala_do_produto_indicado():
    """spec 114: quem recebeu indicação de produto ouve sobre o produto; quem recebeu call ouve o prazo de domingo."""
    for etapa in ("24h", "72h", "domingo"):
        call, prod = raiox.msg_regua(etapa, "ana", "individual · Mentoria individual comigo"), raiox.msg_regua(etapa, "ana", "claude-code · Claude Code: do zero ao sistema no ar")
        assert "horário" in call and "horário" not in prod and prod != call and "Claude Code" in prod
    assert "domingo" in raiox.msg_regua("72h", "ana", "individual · Mentoria individual comigo")
    assert "meia-noite" in raiox.msg_regua("domingo", "ana", "individual · Mentoria individual comigo")


class BancoCalls(raiox.Banco):
    def __init__(self, dias):
        super().__init__("")
        self.dias = dias

    def agendamento(self, *a, **k):
        return None


def _app_agenda(f, banco):
    return TestClient(api.criar_app("cid", "sec", httpx.MockTransport(f.cakto), ia=raiox.IA("", ""), meta=raiox.Meta("", ""),
                                    correio=raiox.Correio("", 465, "", "", "c@x"), entregas={}, segredo_webhook="wh",
                                    agenda=raiox.Agenda("https://agenda", "seg", httpx.MockTransport(f.agenda)), banco=banco))


def test_agenda_sem_limite_por_dia():
    """Lucas (21/12): pode marcar quantas calls couberem na agenda; a escassez é só a da tela."""
    f = Fakes()
    c = _app_agenda(f, BancoCalls({}))
    j = c.get("/api/raiox/horarios").json()
    assert set(j) == {"dias"} and j["dias"]
    r = c.post("/api/raiox/agendar", json={"nome": "Ana Souza", "whatsapp": "62999999999", "email": "a@b.com", "inicio": j["dias"][-1]["horarios"][-1]["inicio"]})
    assert r.status_code == 200 and f.marcados


def test_webhook_de_assinatura_avisa_o_lucas_uma_vez(rx):
    c, _, correio = rx
    corpo = {"secret": "wh", "event": "subscription_created", "data": {"id": "s1", "offer": {"id": api.OFERTAS["acompanhamento-mensal"]["oferta"]},
                                                                        "customer": {"name": "Ana Souza", "email": "ana@ex.com", "phone": "62999999999"}}}
    assert c.post("/api/checkout/webhook", json=corpo).json() == {"ok": True, "assinatura": True}
    c.post("/api/checkout/webhook", json=corpo)
    avisos = [m["Subject"] for m in correio.enviados if m["Subject"].startswith("[Assinatura")]
    assert len(avisos) == 1 and "Acompanhamento" in avisos[0]
    assert c.post("/api/checkout/webhook", json={**corpo, "data": {**corpo["data"], "id": "s2", "offer": {"id": "outra"}}}).json()["assinatura"] is False


def test_assinatura_nao_passa_pela_nossa_cobranca(rx):
    c, _, _ = rx
    for slug in ("acompanhamento-mensal", "gesthor-essencial-teste", "gesthor-pro-teste", "gesthor-avancado-teste", "gesthor-empresa-teste"):
        r = c.post(f"/api/checkout/{slug}/pagar", json={"metodo": "pix", "cliente": {"nome": "Ana Souza", "email": "a@b.com", "cpf": "52998224725", "telefone": "62999999999"}})
        assert r.status_code == 400, slug


def test_regua_rodada_manda_resumo_com_wa_me_e_email_ao_lead():
    c = raiox.Correio("", 465, "", "", "comercial@rangeltech.net")
    b = BancoFalso()
    qua = _utc(2026, 12, 16, 11)
    leads = [{"id": 1, "nome": "joão silva", "whatsapp": "(62) 99999-1111", "email": "j@x.com", "oferta": "implantacao", "nota": 70, "criado": qua, "feitas": []},
             {"id": 2, "nome": "Ana", "whatsapp": "123", "email": "", "oferta": "x", "nota": 10, "criado": qua, "feitas": []},
             {"id": 3, "nome": "Bia", "whatsapp": "62988887777", "email": "", "oferta": "x", "nota": 40, "criado": qua, "feitas": ["24h"]},
             {"id": 4, "nome": "Teste A1", "whatsapp": "62988887766", "email": "t@x.com", "oferta": "x", "nota": 77, "criado": qua, "feitas": []}]
    n = raiox.regua_rodada(b, c, agora=qua + timedelta(hours=24), leads=leads)
    assert n == 1 and b.marcas == [(1, ["24h"])]
    assunto = [m["Subject"] for m in c.enviados]
    assert "Vi o seu Raio-X de IA" in assunto and any(a.startswith("[Régua Raio-X] 1") for a in assunto)
    resumo = [m for m in c.enviados if m["Subject"].startswith("[Régua")][0].get_body(("html",)).get_content()
    assert "https://wa.me/5562999991111?text=Oi%20Jo%C3%A3o" in resumo
    lead = [m for m in c.enviados if m["To"] == "j@x.com"][0]
    assert lead["Reply-To"] == "comercial@rangeltech.net" and "utm_source=regua" in lead.get_body(("html",)).get_content()


def test_regua_nao_roda_de_madrugada():
    c = raiox.Correio("", 465, "", "", "x@y")
    qua = _utc(2026, 12, 16, 11)
    leads = [{"id": 1, "nome": "A B", "whatsapp": "62999991111", "email": "", "oferta": "", "nota": 1, "criado": qua, "feitas": []}]
    assert raiox.regua_rodada(BancoFalso(), c, agora=_utc(2026, 12, 17, 23), leads=leads) == 0 and not c.enviados


def test_ofertas_leve3_e_cadeia_pos():
    o = json.loads((Path(__file__).resolve().parent.parent / "ofertas.json").read_text(encoding="utf-8"))
    assert o["kit-agentes--tudo"]["valor"] == 267.0 and o["kit-agentes--tudo"]["extras"] == ["prompts", "claude"]
    # preço exclusivo da tela depois da compra: oferta própria, sempre abaixo da loja, com a mesma entrega
    pos = [k for k in o if k.endswith("-pos")]
    assert len(pos) == 21
    for k in pos:
        base = o[k[:-4]]
        assert 0 < o[k]["valor"] < base["valor"] and o[k]["oferta"] != base["oferta"] and o[k]["itens"] == base["itens"], k


def test_produto_da_loja_entrega_principal_e_bump_com_nome(rx):
    """spec 112 §6: pacote da loja + bump na mesma cobrança mostra os dois links com o nome do produto."""
    c, f, _ = rx
    app = c.app
    combo = "emissao-fiscal-ia--documentos-corporativos"
    assert combo in api.OFERTAS and api.OFERTAS[combo]["itens"] == ["emissao-fiscal-ia", "documentos-corporativos"]
    assert api.OFERTAS["emissao-fiscal-ia"]["valor"] == 297.0  # §6.10: 3 bumps por combos (o campo "bump" único saiu)
    assert all(k in api.OFERTAS for k in (combo, "emissao-fiscal-ia--tudo"))
    assert api.OFERTAS[combo]["valor"] == 324.0  # bump de R$ 27 (spec 112 §6.10), conferido na Cakto
    f.pedido_oferta = api.OFERTAS[combo]["oferta"]
    c2 = TestClient(api.criar_app("cid", "sec", httpx.MockTransport(f.cakto), meta=app.state.meta, correio=app.state.correio,
                                  entregas={"emissao-fiscal-ia": "https://e/fiscal/", "documentos-corporativos": "https://e/docs/"},
                                  segredo_webhook="wh", banco=raiox.Banco("")))
    e = c2.get(f"/api/checkout/status/11111111-2222-3333-4444-555555555555?p={combo}").json()
    assert e["pago"] and e["entregas"] == [{"nome": "Emissão Fiscal com IA", "url": "https://e/fiscal/"},
                                           {"nome": "Documentos Corporativos com IA", "url": "https://e/docs/"}]


def test_webhook_avisa_area_do_cliente_e_estorno():
    """Spec 113: venda aprovada vai para a área do cliente com os itens e links; estorno tira o botão de baixar."""
    f = Fakes()
    recebidos = []

    def area(req):
        recebidos.append((req.url.path, req.headers.get("authorization"), json.loads(req.content or b"{}")))
        return httpx.Response(200, json={"ok": True})

    aluno = raiox.Aluno("https://area", "tok", httpx.MockTransport(area))
    app = api.criar_app("cid", "sec", httpx.MockTransport(f.cakto), meta=raiox.Meta("px", "tk", httpx.MockTransport(f.meta)),
                        correio=raiox.Correio("", 465, "", "", "x@y"), entregas={"claude": "https://e/claude/", "prompts": "https://e/prompts/"},
                        segredo_webhook="wh", banco=raiox.Banco(""), aluno=aluno)
    c = TestClient(app)
    corpo = {"secret": "wh", "event": "purchase_approved", "data": {"id": "p9", "amount": 124, "offer": {"id": "3fp3mje"},
             "customer": {"name": "Ana Souza", "email": "ana@ex.com", "phone": "62999999999", "docNumber": "52998224725"}}}
    assert c.post("/api/checkout/webhook", json=corpo).json() == {"ok": True}
    assert esperar(lambda: any(p == "/api/compras" for p, _, _ in recebidos))
    _, auth, j = next(r for r in recebidos if r[0] == "/api/compras")
    assert auth == "Bearer tok" and j["pedido"] == "p9" and j["cliente"]["cpf"] == "52998224725"
    assert {i["url"] for i in j["itens"]} == {"https://e/claude/", "https://e/prompts/"}  # o principal e o bump
    est = {"secret": "wh", "event": "refund", "data": {"id": "p9", "offer": {"id": "3fp3mje"}}}
    assert c.post("/api/checkout/webhook", json=est).json() == {"ok": True, "estorno": True}
    assert esperar(lambda: any(p == "/api/compras/p9/estorno" for p, _, _ in recebidos))
