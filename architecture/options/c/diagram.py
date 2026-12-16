"""Opção (c): a opção (b) mais uma segunda região para o Checkout.

Rode a partir da raiz do repo:
    ~/.venvs/diagrams/bin/python architecture/options/c/diagram.py
Gera architecture/options/c/novapay-c.png e architecture/options/c/novapay-c.drawio.

Parte de architecture/diagram.py (2026-12-14) através da opção (b) (options/b/diagram.py, carregada abaixo): tudo da
(b) em us-east-1, mais, para o Checkout, uma segunda região com API Gateway, uma função Lambda e uma réplica de tabela
global do DynamoDB, e o CloudFront mandando /api/* para ela quando us-east-1 falha.

SÓ NO PAPEL: o POLICY.md seção 1 permite uma região só (us-east-1). Nada disto pode ser criado nesta conta.

PREMISSAS a aprovar (Dana Brooks):
- Região: a spec não fixou a segunda região. Escolhemos us-west-2 (Oregon): longe de us-east-1, mesmo preço unitário
  para Lambda, API Gateway e DynamoDB na Price List (SKUs T3BEHFG5V4TZDT76, 6SKZPR8753NAAQ4W, 3SQQ3927Z9JFR3Z7,
  3VHHM5XHVVVUCGAJ, consultados em 2026-12-16).
- CloudFront não tem região (é um serviço global). O "CloudFront" da (c) é a mesma distribuição E2YB5ID3OIR5GS com um
  grupo de origens (origin group) com failover: us-east-1 primeiro, us-west-2 se der erro. Fica no mesmo lugar das
  opções (a) e (b), e o rótulo diz que ele é global.

CONFLITO COM A SPEC (anotado, NÃO resolvido aqui; quem decide é a Dana):
- O pedido da (c) inclui uma réplica de tabela global do DynamoDB na segunda região.
- A spec (Contexto, resposta 3) diz "Dados e payouts não vão para ela". Essa frase foi uma interpretação do time; a
  Dana disse só: "A segunda região da opção (c) é só para o Checkout."
- Desenhamos a réplica como pedido, só para a tabela que o Checkout usa (novapay-payments). Os payouts e as tabelas de
  payouts, razão e estornos ficam só em us-east-1.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from _common import (AMBER, GREEN, INK, LAYER, MONTH, PROPOSED, RED, STACK, STYLE, UNTAGGED,  # noqa
                     D, p, price_rows, render, volumes, PAY_BYTES)
from diagrams.aws.compute import Lambda
from diagrams.aws.database import DynamodbTable
from diagrams.aws.network import APIGateway

_spec = importlib.util.spec_from_file_location("option_b", os.path.join(os.path.dirname(HERE), "b", "diagram.py"))
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

OUT = "architecture/options/c/novapay-c"
TITLE = "Opção (c): a opção (b) mais uma segunda região para o Checkout"
REGION2 = "us-west-2"
EAST = "us-east-1 · N. Virginia · a região da NovaPay (POLICY.md seção 1)"
WEST = f"{REGION2} · Oregon · SÓ NO PAPEL (POLICY.md permite 1 região) · região = PREMISSA a aprovar"
PAPER = "SÓ NO PAPEL: POLICY.md seção 1 permite só us-east-1"
CONFLICT = ("CONFLITO COM A SPEC: a spec diz 'Dados e payouts não vão para ela'; a Dana disse só "
            "'a segunda região é só para o Checkout'. Dana decide.")

N = {n[0]: n for n in B.NODES}
N["cdn"] = ("cdn", 2, STACK, N["cdn"][3], "cloudfront", "Site e CDN",
            "CloudFront E2YB5ID3OIR5GS (global, sem região)\n+ função novapay-rewrite\n"
            f"PROPOSTO: grupo de origens /api/*: us-east-1 primeiro, {REGION2} se der erro",
            "páginas (S3) só em us-east-1: se ela cair, o site vive só do cache")
N["payments"] = N["payments"][:6] + ("DynamoDB novapay-payments (714 itens)\n"
                                     f"PROPOSTO: vira tabela global, réplica em {REGION2}",) + N["payments"][7:]
for k in ("ledger", "refunds", "payouts"):
    N[k] = N[k][:6] + (N[k][6] + "\nsó us-east-1 (NÃO replicada)",) + N[k][7:]
N["payout_fn"] = N["payout_fn"][:7] + (N["payout_fn"][7] + (
    f"N6 · Pagamento aceito em {REGION2} só chega aqui quando us-east-1 volta: payout da noite pode sair menor",),)
NEW = {
    "apigw_w": ("apigw_w", 40, WEST, APIGateway, "api_gateway",
                f"Porta da API do Checkout ({REGION2})",
                f"PROPOSTO: HTTP API\nsó POST /api/payments\n{PAPER}", None),
    "checkout_w": ("checkout_w", 41, WEST, Lambda, "lambda",
                   f"Função de Checkout ({REGION2})",
                   f"PROPOSTO: Lambda novapay-checkout\nmesmo código de pagamento da novapay-api\n{PAPER}",
                   ("N5 · Não lança no razão nem gera recibo aqui: fica para quando us-east-1 voltar",
                    "A1 · Mesmo código: perde centavo")),
    "payments_w": ("payments_w", 42, WEST, DynamodbTable, "table",
                   f"Réplica da tabela de pagamentos ({REGION2})",
                   f"PROPOSTO: réplica da tabela global\nnovapay-payments\n{PAPER}\n{CONFLICT}", None),
}
NODES = list(N.values()) + list(NEW.values())

EDGES = B.EDGES + [
    ("cdn", "apigw_w", f"2b. failover: /api/* para {REGION2} se us-east-1 der erro", False, True),
    ("apigw_w", "checkout_w", "3b. chama (AWS_PROXY)", False, False),
    ("checkout_w", "payments_w", "4b. grava o pagamento", False, False),
    ("payments", "payments_w", "réplica da tabela global (nos 2 sentidos)", False, False, True),
]
LAYOUT = B.LAYOUT

SOURCES = {**B.SOURCES,
           "apigw_w": f"PROPOSTO (não existe). Preço: Price List USW2-ApiGatewayHttpRequest SKU 3SQQ3927Z9JFR3Z7",
           "checkout_w": "PROPOSTO (não existe). Preço: Price List USW2-Lambda-GB-Second-ARM SKU T3BEHFG5V4TZDT76",
           "payments_w": "PROPOSTO (não existe). Preço: USW2-ReplWriteRequestUnits SKU 3VHHM5XHVVVUCGAJ, "
                         "USW2-TimedStorage-ByteHrs SKU UNCJFSHZ2ZQGDPJV, USE1-USW2-AWS-Out-Bytes SKU XGXYRYWGNXSSEUVT"}
SHORT = {**B.SHORT, "apigw_w": "proposta + Price List us-west-2", "checkout_w": "proposta + Price List us-west-2",
         "payments_w": "proposta + Price List us-west-2"}

# PREMISSAS dos custos: iguais às da (b); ~US$ 2,0M (1x) / ~US$ 20M (10x) pagos por dia (10x-brief.md:15) é o
# que os lojistas vendem num dia; sem Checkout um dia inteiro, essas vendas não acontecem pela NovaPay.
RISK_COSTS = B.RISK_COSTS + [
    ("N5", f"Pagamento em {REGION2} sem razão e sem recibo",
     "precisa de código para lançar no razão depois (Mei Chen); senão o razão fica menor que os pagamentos"),
    ("N6", "us-east-1 fora às 18:00 CT",
     "payouts param (ficam só em us-east-1); o dia volta quando ela voltar, até 22:00 se for rápido"),
]
WHY = [
    ["O que o dinheiro a mais compra: se us-east-1 tiver um dia ruim, o Checkout continua."],
    ["Na (b), um dia sem us-east-1 = ~US$ 2,0M (1x) / ~US$ 20M (10x) de vendas dos lojistas paradas (10x-brief.md:15)."],
    [f"Na (c), {REGION2} aceita os pagamentos e a réplica os leva para us-east-1 quando ela voltar."],
    [f'<FONT COLOR="{AMBER}">PREMISSA: região {REGION2} (a spec não fixou). CloudFront é global: é a mesma distribuição.</FONT>'],
    [f'<FONT COLOR="{AMBER}">CONFLITO: réplica de dados x spec "Dados e payouts não vão para ela". Desenhado só</FONT>'],
    [f'<FONT COLOR="{AMBER}">novapay-payments; payouts, razão e estornos ficam só em us-east-1. Dana decide.</FONT>'],
    [f'<FONT COLOR="{AMBER}">SÓ NO PAPEL: POLICY.md seção 1 permite uma região só.</FONT>'],
]


def extra_cost(mult):
    pay, _, _ = volumes(mult)
    paym = pay * MONTH
    return {**B.payouts_cost(mult),
            f"Réplica {REGION2}: escrita replicada": paym * p("usw2_rwru"),
            f"Réplica {REGION2}: guarda + transferência": paym * PAY_BYTES / D(10**9) * (p("usw2_ddb_gb")
                                                                                          + p("xfer_usw2")),
            f"API + Lambda em {REGION2} parados (pago por uso)": D(0)}


ROWS, TOTAL = price_rows(extra_cost)

if __name__ == "__main__":
    render({
        "out": OUT, "title": TITLE, "nodes": NODES, "edges": EDGES, "layout": LAYOUT,
        "groups": [(EAST, None, ("#F7F9FC", INK, "rounded,bold", "22")),
                   (STACK, EAST, STYLE[STACK]), (PROPOSED, EAST, STYLE[PROPOSED]), (UNTAGGED, EAST, STYLE[UNTAGGED]),
                   (WEST, None, ("#FFF8E6", AMBER, "rounded,dashed,bold", "22"))],
        "pin_to": B.MOLDE,
        # a segunda região fica numa faixa nova embaixo, cada peça alinhada com a sua par em us-east-1
        "place": {**B.PLACE, "apigw_w": ("below", "apigw"), "checkout_w": ("below", "api"),
                  "payments_w": ("below", "payments")},
        "layer": LAYER, "spof": set(), "sources": SOURCES, "short": SHORT,
        "risk_costs": RISK_COSTS,
        "legend_extra": [f'<FONT COLOR="{AMBER}">Grupo âmbar tracejado = segunda região, SÓ NO PAPEL</FONT>'],
        "boxes": [
            ("O que saiu com o servidor (igual à opção b)", B.GONE, GREEN, "#EAF7EC", GREEN),
            ("Payouts até 22:00 CT? (a conta; igual à opção b, só us-east-1)", B.window_rows(), INK, "#FFFFFF",
             "#9AA8BC"),
            ("Segunda região: por quê, premissas e conflito", WHY, INK, "#FFF8E6", AMBER),
            ("Preço por mês, us-east-1 + us-west-2, Price List (RASCUNHO do passo 3: aguarda OK da Dana e da Rachel Kim)",
             [["<B>Peça</B>", "<B>1x</B>", "<B>10x</B>"]] + ROWS, INK, "#FFFFFF", "#9AA8BC"),
        ],
    })
    print("total 1x/10x em centavos:", TOTAL)
