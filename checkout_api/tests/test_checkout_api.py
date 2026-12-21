"""Checkout transparente da loja: a Cakto é simulada (httpx.MockTransport)."""
import json
import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app as api  # noqa: E402
import pagamento  # noqa: E402

CPF = "529.982.247-25"       # CPF válido de exemplo
CNPJ = "11.222.333/0001-81"  # CNPJ válido de exemplo


class FakeCakto:
    def __init__(self):
        self.pagamentos, self.status, self.fees_falha = [], "waiting_payment", False

    def handler(self, req: httpx.Request) -> httpx.Response:
        p = req.url.path
        if p == "/public_api/token/":
            return httpx.Response(200, json={"access_token": "tok", "expires_in": 36000})
        assert req.headers.get("authorization") == "Bearer tok"
        if p == "/public_api/fees/":
            if self.fees_falha:
                return httpx.Response(500, json={})
            return httpx.Response(200, json={
                "creditCardInstallments": [{"installments": 1, "interestPercentage": 4.99}, {"installments": 2, "interestPercentage": 8.99},
                                           {"installments": 5, "interestPercentage": 14.99}, {"installments": 12, "interestPercentage": 23.94}],
                "customerFees": [{"name": "Taxa de serviço", "amount": "0.99", "paymentMethod": None}]})
        if p == "/public_api/payments/" and req.method == "POST":
            assert req.headers.get("x-idempotency-key")
            corpo = json.loads(req.content)
            self.pagamentos.append(corpo)
            if corpo["paymentMethod"] == "pix":
                return httpx.Response(201, json={"id": "11111111-2222-3333-4444-555555555555", "status": "waiting_payment", "paymentMethod": "pix",
                                                 "amount": "4900.99", "pix": {"qrCode": "00020126PIXCOPIAECOLA", "expirationDate": "2026-12-14 22:00:00+00:00"}})
            return httpx.Response(201, json={"id": "aaaaaaaa-2222-3333-4444-555555555555", "status": "paid", "paymentMethod": "credit_card", "amount": "6073.05"})
        if p.startswith("/public_api/orders/"):
            return httpx.Response(200, json={"id": p.split("/")[-2], "status": self.status})
        return httpx.Response(404, json={})


@pytest.fixture
def ck():
    fake = FakeCakto()
    return TestClient(api.criar_app("cid-rt", "sec", httpx.MockTransport(fake.handler))), fake


def cliente(**k):
    return {"nome": "Ana Souza", "email": "ana@exemplo.com", "whatsapp": "(62) 99999-9999", "documento": CPF, **k}


def test_dados_do_produto_com_parcelas_iguais_as_da_cakto(ck):
    c, _ = ck
    assert c.get("/health").json() == {"ok": True}
    d = c.get("/api/checkout/agentes").json()
    assert d["valor"] == 4900.0 and d["sdk_client_id"] == "cid-rt" and d["ativo"] and d["taxa_servico"] == 0.99
    ps = {p["n"]: p for p in d["parcelas"]}
    assert ps[1] == {"n": 1, "parcela": 4900.0, "total": 4900.0}       # à vista sem juro
    assert ps[2]["parcela"] == 2670.26 and ps[12]["parcela"] == 506.09  # mesmos números do checkout da Cakto
    assert ps[5]["parcela"] == 1126.91                                  # a Cakto arredonda a parcela para cima
    assert len(d["parcelas"]) == 12
    assert c.get("/api/checkout/nao-existe").status_code == 404


def test_sem_tabela_de_juros_so_mostra_a_vista(ck):
    c, fake = ck
    fake.fees_falha = True
    assert [p["n"] for p in c.get("/api/checkout/caixai").json()["parcelas"]] == [1]


def test_pix_mostra_qr_e_acompanha_o_status(ck):
    c, fake = ck
    r = c.post("/api/checkout/agentes/pagar", json={"metodo": "pix", "cliente": cliente(), "fingerprint": "fp-abcdef123"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["pix"]["copia_e_cola"] == "00020126PIXCOPIAECOLA" and j["pix"]["qr_svg"].startswith("<svg")
    corpo = fake.pagamentos[-1]
    assert corpo["items"] == [{"offerId": "os9kkng", "quantity": 1}] and corpo["customer"]["phone"] == "5562999999999"
    assert corpo["customer"]["docType"] == "cpf" and corpo["customer"]["docNumber"] == "52998224725"
    assert corpo["metadata"] == {"origem": "rangeltech.net", "produto": "agentes"}
    assert c.get(f"/api/checkout/status/{j['id']}").json() == {"status": "waiting_payment", "pago": False, "recusado": False}
    fake.status = "paid"
    assert c.get(f"/api/checkout/status/{j['id']}").json()["pago"] is True
    assert c.get("/api/checkout/status/../../x").status_code == 404


def test_empresa_compra_com_cnpj_no_cartao_parcelado(ck):
    c, fake = ck
    sem_token = c.post("/api/checkout/agentes/pagar", json={"metodo": "credit_card", "cliente": cliente(documento=CNPJ), "fingerprint": "fp-abcdef123"})
    assert sem_token.status_code == 400
    r = c.post("/api/checkout/agentes/pagar", json={"metodo": "credit_card", "cliente": cliente(documento=CNPJ), "fingerprint": "fp-abcdef123",
                                                    "card_token": "ctk_1", "antifraude": "ref-1", "parcelas": 12})
    assert r.json()["status"] == "paid"
    corpo = fake.pagamentos[-1]
    assert corpo["card"] == {"token": "ctk_1"} and corpo["antifraud_profiling_attempt_reference"] == "ref-1" and corpo["installments"] == 12
    assert corpo["customer"]["docType"] == "cnpj" and corpo["customer"]["docNumber"] == "11222333000181"
    assert "cardNumber" not in json.dumps(corpo)


def test_assinatura_e_teste_gratis_so_na_pagina_da_cakto(ck):
    c, fake = ck
    r = c.post("/api/checkout/gesthor-essencial-teste/pagar", json={"metodo": "pix", "cliente": cliente(), "fingerprint": "fp-abcdef123"})
    assert r.status_code == 400 and not fake.pagamentos
    # assinatura nunca passa pela nossa cobrança: a API de pagamento cobraria uma vez só e não criaria a mensalidade (spec 114)
    r = c.post("/api/checkout/gesthor-essencial/pagar", json={"metodo": "credit_card", "cliente": cliente(), "fingerprint": "fp-abcdef123",
                                                             "card_token": "ctk_1", "antifraude": "ref-1", "parcelas": 12})
    assert r.status_code == 400 and not fake.pagamentos


@pytest.mark.parametrize("muda,erro", [({"documento": "111.111.111-11"}, "CPF ou CNPJ"), ({"nome": "Ana"}, "nome completo"),
                                        ({"email": "ana@"}, "e-mail"), ({"whatsapp": "999"}, "WhatsApp")])
def test_dados_invalidos_nao_chegam_na_cakto(ck, muda, erro):
    c, fake = ck
    r = c.post("/api/checkout/cortai/pagar", json={"metodo": "pix", "cliente": cliente(**muda), "fingerprint": "fp-abcdef123"})
    assert r.status_code == 400 and erro in r.json()["detail"] and not fake.pagamentos


def test_limite_de_tentativas_por_ip(ck):
    c, _ = ck
    for _ in range(8):
        c.post("/api/checkout/cortai/pagar", json={"metodo": "pix", "cliente": cliente(), "fingerprint": "fp-abcdef123"})
    assert c.post("/api/checkout/cortai/pagar", json={"metodo": "pix", "cliente": cliente(), "fingerprint": "fp-abcdef123"}).status_code == 429


def test_sem_credencial_fica_indisponivel():
    c = TestClient(api.criar_app("", ""))
    assert c.get("/api/checkout/shape").json()["ativo"] is False
    assert c.post("/api/checkout/shape/pagar", json={}).status_code == 503


def test_cnpj_e_parcelas():
    assert pagamento.cnpj_valido(CNPJ) and not pagamento.cnpj_valido("11.222.333/0001-80")
    assert pagamento.parcelas(100.0, {}, 3)[2] == {"n": 3, "parcela": 33.34, "total": 100.0}
    assert pagamento.parcelas(90.0, {}, 3)[2]["parcela"] == 30.0
