"""Opção (b): aposentar o servidor antigo de payouts.

Rode a partir da raiz do repo:
    ~/.venvs/diagrams/bin/python architecture/options/b/diagram.py
Gera architecture/options/b/novapay-b.png e architecture/options/b/novapay-b.drawio.

Parte de architecture/diagram.py (2026-12-14). Sem servidor de payouts: uma regra do EventBridge Scheduler acorda uma
função Lambda de payouts toda noite às 18:00 America/Chicago.

O que SAIU (porque só existia para o servidor; lido em 2026-12-16, somente leitura):
- a máquina, o firewall dela (portas 22 e 8081), o disco de 8 GiB e o despertador das 17:55;
- a VPC, as 2 subnets, o internet gateway e as rotas: `ec2 describe-network-interfaces` na VPC mostra uma única
  interface, a da máquina; nenhuma Lambda da NovaPay usa VPC (`lambda get-function-configuration` -> VpcConfig None);
- os 4 alarmes do servidor (cpu, disco, status, idle-stop): `cloudwatch describe-alarms` mostra 4 alarmes AWS/EC2 ou
  NovaPay/Legacy e 4 de DynamoDB; ficam os 4 de DynamoDB e entram 4 novos para a função de payouts (PREMISSA);
- o parâmetro SSM de heartbeat do servidor, a rota POST /api/payouts/run com o token fixo (variável LEGACY_TOKEN da
  novapay-api) e a ação de orçamento HardStopLegacy (ficaria sem alvo).
Atenção: o servidor e o despertador nascem da stack `novapay`, que agentes não mudam (POLICY.md seção 1). Na conta do
bootcamp a (b) é só desenho; na NovaPay real, quem tira é o time dono (Priya Raman, Luis Ortega; Mei Chen no código).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from _common import (BASE_EDGES, BASE_SHORT, BASE_SOURCES, GREEN, INK, LAYER, MONTH, PROPOSED, RED, STACK,  # noqa
                     STYLE, UNTAGGED, D, base_nodes, p, price_rows, render, volumes, PAYOUT_S)
from diagrams.aws.compute import Lambda
from diagrams.aws.integration import EventbridgeScheduler

OUT = "architecture/options/b/novapay-b"
MOLDE = "architecture/options/a/layout.json"  # gere a opção (a) antes: as partes iguais ficam no mesmo lugar
# as peças novas dos payouts ficam onde estavam o servidor antigo e o firewall dele
PLACE = {"payout_sched": ("at", "legacy_sg"), "payout_fn": ("at", "legacy")}
TITLE = "Opção (b): aposentar o servidor antigo de payouts"


def proposed_nodes():
    """As 2 peças novas dos payouts (usadas também pela opção c)."""
    return {
        "payout_sched": ("payout_sched", 30, PROPOSED, EventbridgeScheduler, "eventbridge_scheduler",
                         "Relógio dos payouts (NOVO)",
                         "PROPOSTO: EventBridge Scheduler\nnovapay-payouts-nightly\ncron(0 18 * * ? *)\n"
                         "America/Chicago (horário de verão incluso)\ncom retry e fila de erros (DLQ)", None),
        "payout_fn": ("payout_fn", 31, PROPOSED, Lambda, "lambda",
                      "Função de payouts (NOVA)",
                      "PROPOSTO: Lambda novapay-payouts\narm64, 512 MB, até 15 min por execução\n"
                      "1 payout por lojista por dia: grava com condição (chave lojista + data)\n"
                      "PREMISSA: divide em 49 lotes de até 1.000 lojistas, 5 ao mesmo tempo (10x)",
                      ("N3 · Código novo de dinheiro (Mei Chen): sem a condição, retry paga em dobro",
                       "N4 · Lote que falha sem alarme = lojista sem payout")),
    }


N = base_nodes()
N["api"] = N["api"][:6] + ("Lambda novapay-api\n(payments, refunds, status)\nsem rota /payouts/run e sem token fixo",) \
    + N["api"][7:]
N["payouts"] = N["payouts"][:7] + ("sem PITR; repasses em dobro antigos continuam gravados",)
N["alarms"] = N["alarms"][:6] + ("4 alarmes DynamoDB (ficam)\nPREMISSA: + 4 novos na função de payouts\n"
                                 "(erros, duração, DLQ, 'nenhum payout até 19:30')",) + N["alarms"][7:]
N["budget"] = N["budget"][:6] + ("Budget novapay-budget\n1 ação de hard stop (HardStopAgent)",) + N["budget"][7:]
NEW = proposed_nodes()
ORDER = ["cliente", "cdn", "web", "apigw", "api", "payments", "ledger", "refunds", "payouts", "receipts", "bus",
         "logs", "robot", "status_sched", "status_fn", "payout_sched", "payout_fn", "alarms", "backups", "ssm",
         "platform", "budget", "identity", "secret"]
NODES = [{**N, **NEW}[k] for k in ORDER]

PAYOUT_EDGES = [
    ("payout_sched", "payout_fn", "18:00 CT: acorda (retry + DLQ)", False, False),
    ("payout_fn", "payments", "lê os pagamentos do dia", False, False),
    ("payout_fn", "payouts", "grava 1 payout por lojista/dia (condicional)", False, False),
    ("payout_fn", "ledger", "lança o payout no razão", False, False),
    ("payout_fn", "logs", "logs", False, True),
    ("payout_fn", "alarms", "métricas: erros, duração", False, True),
]
EDGES = BASE_EDGES + PAYOUT_EDGES + [("api", "payouts", "lê payouts (GET /api/payouts)", False, True)]
LAYOUT = [("api", "bus"), ("status_fn", "backups"), ("secret", "identity"), ("identity", "budget"),
          ("budget", "platform"), ("payments", "payouts"), ("ledger", "refunds"), ("receipts", "backups"),
          ("payout_sched", "alarms")]

PROPOSED_SOURCES = {
    "payout_sched": "PROPOSTO (não existe). Preço: Price List AWSEvents SKU UYXR5PNB8BYSVPGV. Horário: brief "
                    "(18:00 CT) e spec resposta 2 (até 22:00 CT)",
    "payout_fn": "PROPOSTO (não existe). Tempo por payout 35 min / 4.820 = 0,436 s (10x-brief.md:16,18); "
                 "limite de 15 min da Lambda; lambda get-account-settings -> 10 simultâneas",
}
SOURCES = {**BASE_SOURCES, **PROPOSED_SOURCES}
SHORT = {**BASE_SHORT, "payout_sched": "proposta + Price List", "payout_fn": "proposta + brief:16,18"}

# PREMISSAS dos custos dos riscos: iguais às da opção (a) (10x-brief.md:15; ARCHITECTURE.md:64-87).
RISK_COSTS = [
    ("N3", "Payout novo precisa ser idempotente",
     "sem a condição lojista+data, cada retry paga de novo: ~US$ 2,0M (1x) / ~US$ 20M (10x) por noite"),
    ("N4", "Lambda para em 15 min; rodada em lotes",
     "lote que falha e ninguém vê = até 1.000 lojistas sem payout; a DLQ e o alarme das 19:30 avisam"),
    ("R3", "Alarmes ainda não avisam ninguém; sem CloudTrail", "o erro dura dias sem ser visto"),
    ("N1", "Conta permite 10 Lambdas simultâneas",
     "10x: API (~29) + 5 lotes de payout; sem cota maior, pagamento recusado = venda perdida"),
    ("A1", "int(price*100) perde 1 centavo", "33 de 200 pagamentos da amostra; o código da API não muda aqui"),
]
GONE = [
    [f'<FONT COLOR="{GREEN}">Saiu: o servidor de payouts (fecha R4: ponto único em 1 AZ)</FONT>'],
    [f'<FONT COLOR="{GREEN}">Saiu: o firewall com 22 e 8081 abertos (fecha R1)</FONT>'],
    [f'<FONT COLOR="{GREEN}">Saiu: o disco de 8 GiB 93% cheio, sem snapshot</FONT>'],
    [f'<FONT COLOR="{GREEN}">Saiu: o despertador das 17:55 e os 2 crons que pagam em dobro</FONT>'],
    [f'<FONT COLOR="{GREEN}">Saiu: o token fixo e a rota POST /api/payouts/run sem login (fecha R2)</FONT>'],
    [f'<FONT COLOR="{GREEN}">Saiu: a VPC (só o servidor usava), 4 alarmes, o heartbeat, HardStopLegacy</FONT>'],
    ["Quem tira: Priya Raman (servidor), Luis Ortega (stack), Mei Chen (código). Nada foi mudado."],
]


def payouts_cost(mult):
    pay, _, out = volumes(mult)
    lots = -(-out // 1000) + 1          # lotes de até 1.000 lojistas + a execução que divide
    return {
        "Scheduler 18:00 CT": MONTH * p("sched"),
        "Lambda novapay-payouts (512 MB)":
            out * MONTH * PAYOUT_S * D("0.5") * p("lambda_gbs") + lots * MONTH * p("lambda_req"),
        "DynamoDB dos payouts (1 payout + 1 razão; lê o dia)":
            out * MONTH * 2 * p("ddb_wru") + pay * MONTH * D("0.5") * p("ddb_rru"),
    }


def window_rows():
    return [
        ["Tempo por payout: 35 min / 4.820 = 0,436 s (10x-brief.md:16,18)"],
        ["1x: 5 lotes de até 1.000 em paralelo, 1.000 × 0,436 s = 7,3 min → termina ~18:08 CT"],
        [f'<FONT COLOR="{RED}">10x em série: 48.200 × 0,436 s = 5,8 h (passa de 22:00 e do limite de 15 min)</FONT>'],
        ["10x em 49 lotes, 5 ao mesmo tempo: 10 rodadas × 7,3 min = 73 min → termina ~19:13 CT"],
        ["Folga até 22:00 CT: ~2 h 47 min para refazer lotes que falharem (retry + DLQ)"],
        [f'<FONT COLOR="#9A5B00">PREMISSA: cota de Lambdas simultâneas acima de 10 (hoje 10), 5 reservadas aos payouts</FONT>'],
    ]


ROWS, TOTAL = price_rows(payouts_cost)

if __name__ == "__main__":
    render({
        "out": OUT, "title": TITLE, "nodes": NODES, "edges": EDGES, "layout": LAYOUT,
        "pin_to": MOLDE, "place": PLACE,
        "groups": [(STACK, None, STYLE[STACK]), (PROPOSED, None, STYLE[PROPOSED]), (UNTAGGED, None, STYLE[UNTAGGED])],
        "spof": set(), "sources": SOURCES, "short": SHORT, "risk_costs": RISK_COSTS,
        "boxes": [
            ("O que saiu com o servidor (e por quê)", GONE, GREEN, "#EAF7EC", GREEN),
            ("Payouts até 22:00 CT? (a conta)", window_rows(), INK, "#FFFFFF", "#9AA8BC"),
            ("Preço por mês, us-east-1, Price List (RASCUNHO do passo 3: aguarda OK da Dana e da Rachel Kim)",
             [["<B>Peça</B>", "<B>1x</B>", "<B>10x</B>"]] + ROWS, INK, "#FFFFFF", "#9AA8BC"),
        ],
    })
    print("total 1x/10x em centavos:", TOTAL)
