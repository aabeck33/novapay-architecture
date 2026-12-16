"""Opção (a): manter o servidor antigo de payouts, só que maior.

Rode a partir da raiz do repo:
    ~/.venvs/diagrams/bin/python architecture/options/a/diagram.py
Gera architecture/options/a/novapay-a.png e architecture/options/a/novapay-a.drawio.

Parte de architecture/diagram.py (2026-12-14): a mesma NovaPay de hoje, com o servidor de payouts um tamanho maior
(t4g.micro -> t4g.small). Os riscos que continuam ficam em vermelho.

POR QUE t4g.small (lido na conta em 2026-12-16, somente leitura):
- aws ec2 describe-instance-credit-specifications -> CpuCredits "unlimited": a máquina nunca fica presa por crédito.
- aws cloudwatch get-metric-statistics CPUUtilization (12 a 15/12, 5 min) -> CPU máxima 1,95% durante a rodada.
  Ou seja, a rodada espera a rede (uma chamada HTTP por payout), não a CPU. Nenhum tamanho maior encurta as ~6 h.
- Então escolhemos o menor passo acima: t4g.small (2 vCPU, 2 GiB; o dobro da memória do t4g.micro, 1 GiB) a
  US$ 0,0168/h (SKU 9GWX7R3VJUG9P8Y8). Compra folga de memória para 10x mais lojistas em memória; não compra tempo.
  A memória não é medida hoje (não há métrica de memória), por isso ela é uma PREMISSA.
- t4g.medium (US$ 0,0336/h, SKU E2KFUE6DHVS3HDJM) custaria o dobro sem nenhum ganho medido.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from _common import (APP, BASE_EDGES, BASE_SHORT, BASE_SOURCES, INK, LAYER, MONTH, OPER, RED, STACK, STYLE,  # noqa
                     UNTAGGED, AMBER, D, base_nodes, p, price_rows, render, volumes, PAYOUT_S, LAMBDA_S)
from diagrams.aws.compute import EC2
from diagrams.aws.general import GenericFirewall
from diagrams.aws.integration import EventbridgeScheduler
from diagrams.aws.network import VPC
from diagrams.aws.storage import ElasticBlockStoreEBSVolume

OUT = "architecture/options/a/novapay-a"
LAYOUT_JSON = "architecture/options/a/layout.json"
TITLE = "Opção (a): manter o servidor antigo de payouts, só que maior"
TAGGED = "Fora da stack (achado pela tag)"

N = base_nodes()
N["apigw"] = N["apigw"][:7] + (("R2 · Rota sem autenticação", "R3 · Sem access log"),)
N["api"] = N["api"][:7] + (("R2 · Só confere x-legacy-token", "A1 · Perde centavo (float)",
                            "N1 · 10x: ~29 Lambdas simultâneas em média; a conta permite 10"),)
N["payouts"] = N["payouts"][:7] + (("R2 · Repasse sem idempotência", "sem PITR; repasses em dobro gravados"),)
N["ssm"] = N["ssm"][:6] + ("/novapay/legacy/heartbeat,\n/novapay/module e outros",) + N["ssm"][7:]
N["budget"] = N["budget"][:6] + ("Budget novapay-budget\n2 ações de hard stop",) + N["budget"][7:]
NEW = {
    "legacy": ("legacy", 16, TAGGED, EC2, "ec2",
               "Servidor antigo de repasses",
               "EC2 i-05bff278c47705165 (novapay-payouts-legacy)\nMAIOR: t4g.micro -> t4g.small\n"
               "(2 vCPU, 2 GiB; US$ 0,0168/h)\nus-east-1a, managed-by=hand\n"
               "PREMISSA: small = menor passo acima. CPU máx. 1,95% na rodada e crédito unlimited: "
               "maior não acelera, só dá memória",
               ("R4 · Ponto único: cai = ninguém recebe", "N2 · 10x: rodada ~6 h, passa de 22:00 CT",
                "R2 · 2 crons pagam em dobro", "R2 · Token em texto aberto",
                "R1 · Admin e root expostos (a confirmar)")),
    "legacy_sg": ("legacy_sg", 17, TAGGED, GenericFirewall, "security_group",
                  "Firewall do servidor antigo", "SG novapay-legacy-sg (sg-054a438d892546d5d)",
                  ("R1 · SSH (22) e 8081 abertos para a internet",)),
    "legacy_vol": ("legacy_vol", 18, TAGGED, ElasticBlockStoreEBSVolume, "volume",
                   "Disco do servidor antigo", "EBS vol-08bcfc332922a2cb9, 8 GiB gp3\n(não muda com o tamanho)",
                   ("R4 · 93% cheio: cheio trava o payout", "R3 · Sem criptografia nem snapshot")),
    "wake": ("wake", 19, STACK, EventbridgeScheduler, "eventbridge_scheduler",
             "Despertador do servidor antigo", "Scheduler novapay-wake-legacy\n17:55 America/Chicago",
             "sem DLQ: se não acordar, ninguém sabe"),
    "vpc": ("vpc", 22, STACK, VPC, "vpc",
            "Rede da NovaPay", "VPC novapay-vpc 10.42.0.0/16\n2 subnets (1a, 1b) + IGW + rotas\n(só o servidor usa)",
            ("R1 · IP público automático", "R3 · Sem VPC flow logs")),
}
ORDER = ["cliente", "cdn", "web", "apigw", "api", "payments", "ledger", "refunds", "payouts", "receipts", "bus",
         "logs", "robot", "status_sched", "status_fn", "legacy", "legacy_sg", "legacy_vol", "wake", "alarms",
         "backups", "vpc", "ssm", "platform", "budget", "identity", "secret"]
NODES = [{**N, **NEW}[k] for k in ORDER]

EDGES = BASE_EDGES + [
    ("api", "payouts", "R2: cria 1 repasse por chamada", True, False),
    ("legacy", "apigw", "18:00 CT: 2 crons POST /api/payouts/run (x-legacy-token)\n"
                        "R4 · único caminho, sem retry · N2 · 10x termina ~00:00", True, False),
    ("legacy_sg", "legacy", "R1 · 22 e 8081 de 0.0.0.0/0", True, False),
    ("legacy", "legacy_vol", "disco raiz 93%", True, False),
    ("wake", "legacy", "17:55 liga (ec2:StartInstances)", False, False),
    ("legacy", "alarms", "métricas CPU, disco, status", False, True),
    ("alarms", "legacy", "ocioso 30 min: desliga (ec2:stop)", False, False),
    ("legacy", "backups", "deveria copiar backups (vazio)", True, True),
    ("legacy", "vpc", "roda na subnet de us-east-1a", False, True),
    ("legacy", "ssm", "batimento (heartbeat)", True, True),
    ("budget", "legacy", "US$ 50: desliga (HardStopLegacy)", False, True),
]
LAYOUT = [("api", "bus"), ("status_fn", "backups"), ("legacy", "ssm"), ("secret", "identity"),
          ("identity", "budget"), ("budget", "platform"), ("vpc", "logs"), ("wake", "alarms"),
          ("payments", "payouts"), ("ledger", "refunds"), ("receipts", "backups")]

SOURCES = {**BASE_SOURCES,
           "legacy": "Output LegacyServer da stack; ec2 describe-instances -> t4g.micro, us-east-1a; "
                     "describe-instance-credit-specifications -> unlimited; CloudWatch CPUUtilization máx. 1,95%; "
                     "tamanho novo = proposta (Price List SKU 9GWX7R3VJUG9P8Y8)",
           "legacy_sg": "ec2 describe-security-groups -> tcp 22 e 8081 de 0.0.0.0/0",
           "legacy_vol": "ec2 describe-volumes -> 8 GiB gp3, Encrypted False; heartbeat SSM disk 93",
           "wake": "scheduler get-schedule novapay-wake-legacy -> cron(55 17 * * ? *) America/Chicago",
           "vpc": "list-stack-resources; ec2 describe-network-interfaces -> só a ENI do servidor na VPC"}
SHORT = {**BASE_SHORT, "legacy": "describe-instances + CloudWatch CPU", "legacy_sg": "ec2 describe-security-groups",
         "legacy_vol": "ec2 describe-volumes + heartbeat", "wake": "scheduler get-schedule",
         "vpc": "describe-network-interfaces"}

# PREMISSAS dos custos dos riscos (centavos inteiros, fontes):
# - Amostra: dobro de US$ 2.230,71 em 7 dias = ~US$ 318,67/dia (ARCHITECTURE.md:64-71, GET /api/payouts).
# - Base do Financeiro: ~US$ 2,0M pagos por dia em 1x e ~US$ 20M em 10x (10x-brief.md:15). PREMISSA: o que é pago
#   por dia é o que vai para os lojistas na rodada da noite.
# - Janela: rodada de ~6 h em 10x (10x-brief.md:18) começando 18:00 CT termina ~00:00; até 22:00 cabem 4 h = 2/3
#   dos lojistas; 1/3 de 48.200 = ~16.067 lojistas e ~US$ 6,7M atrasados por noite.
RISK_COSTS = [
    ("R1", "Portas 22 e 8081 abertas para a internet",
     "invasão leva ao token (R2); máquina ocupada não desliga: até 730 h x US$ 0,0218 = US$ 15,91/mês"),
    ("R2", "2 crons + token fixo + repasse sem idempotência",
     "amostra: ~US$ 318,67/dia pagos a mais; se valer para todos: ~US$ 2,0M (1x) / ~US$ 20M (10x) por noite"),
    ("R3", "Ninguém é avisado; sem trilha; disco sem cópia", "o erro de cima dura dias sem ser visto"),
    ("R4", "Ponto único em 1 AZ; disco 93% cheio",
     "noite sem payout: ~US$ 2,0M (1x) / ~US$ 20M (10x) atrasados; o dia perdido não é pago sozinho"),
    ("N2", "Janela até 22:00 CT estourada em 10x",
     "~6 h de rodada: ~16.067 lojistas e ~US$ 6,7M atrasados toda noite; servidor maior não resolve"),
    ("N1", "Conta permite 10 Lambdas simultâneas",
     "10x precisa de ~29: pagamento recusado = venda perdida (pedir cota; não medido)"),
    ("A1", "int(price*100) perde 1 centavo", "33 de 200 pagamentos da amostra; em 10x, ~1 centavo em 16,5% deles"),
]


def payouts_cost(mult):
    pay, _, out = volumes(mult)
    run_min = 35 * mult                                    # 10x-brief.md:18 (35 min hoje, ~6 h em 10x)
    hours_day = (D(5) + D(run_min) + D("25.5")) / 60       # liga 17:55 + rodada + ~25,5 min até o idle-stop
    return {
        "Servidor t4g.small + IPv4 público": hours_day * MONTH * (p("t4g_small") + p("ipv4")),
        "Disco 8 GiB gp3 + métrica de disco": D("0.64") + D("0.026825"),        # PRICES.md:24 e :27
        "Payouts pela API (2 crons = 2x chamadas)":
            2 * out * MONTH * (p("apigw_req") + LAMBDA_S * D("0.25") * p("lambda_gbs") + p("lambda_req")
                               + p("ddb_wru")) + 2 * pay * MONTH * D("0.5") * p("ddb_rru"),
        "Despertador 17:55": MONTH * p("sched"),
    }


ROWS, TOTAL = price_rows(payouts_cost)
WINDOW = [
    ["1x: 4.820 payouts em ~35 min (10x-brief.md:18) → termina ~18:35 CT: dentro do limite"],
    [f'<FONT COLOR="{RED}">10x: ~6 h (10x-brief.md:18) → termina ~00:00 CT: 2 h depois das 22:00 (spec, resposta 2)</FONT>'],
    [f'<FONT COLOR="{RED}">Em 10x, às 22:00 só ~2/3 receberam: ~16.067 lojistas atrasados por noite</FONT>'],
    ["t4g.small não muda a conta: CPU máx. 1,95% na rodada (CloudWatch, 12 a 15/12),"],
    ["crédito unlimited. A rodada espera a rede (1 chamada por payout), não a CPU."],
]

if __name__ == "__main__":
    render({
        "out": OUT, "title": TITLE, "nodes": NODES, "edges": EDGES, "layout": LAYOUT,
        "save_layout": LAYOUT_JSON,  # molde: as opções (b) e (c) põem as partes iguais no mesmo lugar
        "groups": [(STACK, None, STYLE[STACK]), (TAGGED, None, ("#FFF1F0", RED, "rounded,dashed", "18")),
                   (UNTAGGED, None, STYLE[UNTAGGED])],
        "layer": {**LAYER, "wake": OPER, "vpc": OPER}, "spof": {"legacy"},
        "sources": SOURCES, "short": SHORT, "risk_costs": RISK_COSTS,
        "boxes": [
            ("Payouts até 22:00 CT? (a conta)", WINDOW, INK, "#FFFFFF", "#9AA8BC"),
            ("Preço por mês, us-east-1, Price List (RASCUNHO do passo 3: aguarda OK da Dana e da Rachel Kim)",
             [["<B>Peça</B>", "<B>1x</B>", "<B>10x</B>"]] + ROWS, INK, "#FFFFFF", "#9AA8BC"),
        ],
    })
    print("total 1x/10x em centavos:", TOTAL)
