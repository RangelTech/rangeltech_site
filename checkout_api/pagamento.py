"""Checkout transparente da loja rangeltech.net (pedido do Lucas 14/12/2026), no molde do Viralizaí (app/pagamento.py de lá).
O pagamento acontece na nossa página, pela API da Cakto da Rangel Tech. O cartão é tokenizado no navegador pelo SDK da Cakto
(número e CVV nunca passam aqui); o Pix volta como copia-e-cola. A Cakto avisa a venda pelos webhooks de sempre.
Docs: https://docs.cakto.com.br/api-reference/payments/create-pix, create-card e fees/retrieve."""
from __future__ import annotations

import math
import re
import threading
import time
import uuid

import httpx

API = "https://api.cakto.com.br"
UA = "curl/8.5.0"  # o Cloudflare da Cakto barra o User-Agent padrão do Python (1010)
METODOS = ("pix", "credit_card")


class PagamentoErro(Exception):
    def __init__(self, msg: str, status: int = 400):
        super().__init__(msg)
        self.status = status


class Cakto:
    """Cliente da API pública da Cakto com o token em cache (vale 10 h; pedir toda hora dá 429)."""

    def __init__(self, client_id: str, client_secret: str, transport: httpx.BaseTransport | None = None):
        self.cid, self.sec = client_id, client_secret
        self.http = httpx.Client(timeout=40.0, transport=transport, headers={"User-Agent": UA})
        self._tok: tuple[str, float] | None = None
        self._trava = threading.Lock()

    @property
    def configurado(self) -> bool:
        return bool(self.cid and self.sec)

    def _token(self) -> str:
        with self._trava:
            if self._tok and self._tok[1] > time.time() + 60:
                return self._tok[0]
            r = self.http.post(API + "/public_api/token/", data={"client_id": self.cid, "client_secret": self.sec})
            if r.status_code != 200:
                raise PagamentoErro("O pagamento está indisponível agora. Tente de novo em instantes.", 503)
            j = r.json()
            self._tok = (j["access_token"], time.time() + int(j.get("expires_in", 3600)))
            return self._tok[0]

    def criar(self, corpo: dict) -> dict:
        r = self.http.post(API + "/public_api/payments/", json=corpo, headers={
            "Authorization": "Bearer " + self._token(), "X-Idempotency-Key": str(uuid.uuid4())})
        if r.status_code >= 500:
            raise PagamentoErro("O pagamento está indisponível agora. Tente de novo em instantes.", 503)
        j = r.json() if r.content else {}
        if r.status_code >= 300:
            raise PagamentoErro(_erro_legivel(j), 422)
        return j

    def taxas(self) -> tuple[dict[int, float], float]:
        """(juro-base por número de parcelas, taxa de serviço que o comprador paga por pedido), de GET /public_api/fees/:
        os mesmos números que o checkout da Cakto mostra."""
        r = self.http.get(API + "/public_api/fees/", headers={"Authorization": "Bearer " + self._token()})
        if r.status_code >= 300:
            raise PagamentoErro("Não consegui consultar as parcelas agora.", 503)
        j = r.json()
        juros = {int(x["installments"]): float(x["interestPercentage"] or 0) for x in j.get("creditCardInstallments") or []}
        taxa = sum(float(x.get("amount") or 0) for x in j.get("customerFees") or [] if not x.get("paymentMethod"))
        return juros, round(taxa, 2)

    def pedido(self, pedido_id: str) -> dict:
        r = self.http.get(API + f"/public_api/orders/{pedido_id}/", headers={"Authorization": "Bearer " + self._token()})
        if r.status_code == 404:
            raise PagamentoErro("Pagamento não encontrado.", 404)
        if r.status_code >= 300:
            raise PagamentoErro("Não consegui consultar o pagamento agora.", 503)
        return r.json()


def _erro_legivel(j) -> str:
    """Erro da Cakto em português simples para a pessoa (sem jargão nem nome de campo)."""
    texto = str(j)
    if "disponível para venda" in texto or "disponivel para venda" in texto:
        return "Este produto está indisponível para compra neste momento. Fale com a gente no WhatsApp que resolvemos."
    if "docNumber" in texto or "cpf" in texto.lower() or "cnpj" in texto.lower():
        return "Confira o CPF ou CNPJ: ele precisa ser válido."
    if "phone" in texto:
        return "Confira o WhatsApp com DDD."
    if "email" in texto:
        return "Confira o e-mail."
    if "card" in texto or "token" in texto:
        return "Não deu para usar esse cartão. Confira os dados ou tente outro."
    return "Não deu para concluir o pagamento. Confira os dados e tente de novo."


def so_digitos(v) -> str:
    return re.sub(r"\D", "", str(v or ""))


def cpf_valido(cpf: str) -> bool:
    c = so_digitos(cpf)
    if len(c) != 11 or c == c[0] * 11:
        return False
    for n in (9, 10):
        s = sum(int(c[i]) * (n + 1 - i) for i in range(n))
        if int(c[n]) != (s * 10 % 11) % 10:
            return False
    return True


def cnpj_valido(cnpj: str) -> bool:
    c = so_digitos(cnpj)
    if len(c) != 14 or c == c[0] * 14:
        return False
    for n in (12, 13):
        pesos = list(range(n - 7, 1, -1)) + list(range(9, 1, -1))
        s = sum(int(c[i]) * pesos[i] for i in range(n))
        dv = 11 - s % 11
        if int(c[n]) != (0 if dv >= 10 else dv):
            return False
    return True


def documento(doc: str) -> tuple[str, str]:
    """CPF ou CNPJ (empresa que compra projeto) -> (docType, só dígitos)."""
    d = so_digitos(doc)
    if len(d) == 11 and cpf_valido(d):
        return "cpf", d
    if len(d) == 14 and cnpj_valido(d):
        return "cnpj", d
    raise PagamentoErro("Confira o CPF ou CNPJ: ele precisa ser válido.")


def parcelas(valor: float, juros: dict[int, float], maximo: int) -> list[dict]:
    """Opções de parcelamento iguais às do checkout da Cakto: 1x sem juro; de 2x em diante, valor * (1 + juro) / n, centavo para cima."""
    ops = []
    for n in range(1, max(1, maximo) + 1):
        total = valor if n == 1 else valor * (1 + juros.get(n, 0.0) / 100)
        parcela = math.ceil(round(total / n * 100, 6)) / 100  # a Cakto arredonda a parcela para cima, no centavo
        ops.append({"n": n, "parcela": parcela, "total": round(total, 2)})
    return ops


def telefone_e164(tel: str) -> str:
    d = so_digitos(tel)
    if len(d) in (10, 11):
        d = "55" + d
    if not (12 <= len(d) <= 13 and d.startswith("55")):
        raise PagamentoErro("Confira o WhatsApp com DDD.")
    return d


def montar(oferta: str, metodo: str, cliente: dict, fingerprint: str, ip: str, card_token: str = "", antifraude: str = "",
           parcelas: int = 1, max_parcelas: int = 12, metodos: tuple = METODOS) -> dict:
    """Corpo do POST /public_api/payments/ (contrato público da Cakto)."""
    if metodo not in METODOS or metodo not in metodos:
        raise PagamentoErro("Escolha Pix ou cartão.")
    nome = str(cliente.get("nome") or "").strip()[:120]
    email = str(cliente.get("email") or "").strip().lower()[:160]
    if len(nome.split()) < 2:
        raise PagamentoErro("Escreva o nome completo.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise PagamentoErro("Confira o e-mail.")
    doc_tipo, doc = documento(cliente.get("documento") or cliente.get("cpf"))
    if not re.fullmatch(r"[\w-]{8,120}", fingerprint or ""):
        raise PagamentoErro("Recarregue a página e tente de novo.")
    corpo = {"paymentMethod": metodo, "items": [{"offerId": oferta, "quantity": 1}],
             "customer": {"name": nome, "email": email, "phone": telefone_e164(cliente.get("whatsapp")), "fingerprint": fingerprint,
                          "docType": doc_tipo, "docNumber": doc, **({"ip": ip} if ip else {})}}
    if metodo == "credit_card":
        if not card_token or not antifraude:
            raise PagamentoErro("Não deu para validar o cartão. Confira os dados e tente de novo.")
        corpo["card"] = {"token": card_token}
        corpo["antifraud_profiling_attempt_reference"] = antifraude
        corpo["installments"] = max(1, min(max_parcelas, 12, int(parcelas or 1)))
    else:
        corpo["pixExpiresIn"] = 30 * 60
    return corpo


def resumo(p: dict) -> dict:
    """O que a página precisa saber do pagamento (sem dados pessoais)."""
    pix = p.get("pix") or {}
    return {"id": p.get("id"), "status": p.get("status"), "metodo": p.get("paymentMethod"), "valor": p.get("amount"),
            "pix": {"copia_e_cola": pix.get("qrCode"), "expira": pix.get("expirationDate")} if pix.get("qrCode") else None}


PAGO = ("paid", "authorized")
RECUSADO = ("refused", "declined", "canceled", "chargedback", "blocked", "acquirer_error")
