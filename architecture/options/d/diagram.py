"""Opção (d): a opção (c), mais a NovaPay inteira na segunda região, com os payouts também.

Rode a partir da raiz do repo, depois da opção (a) (o molde):
    ~/.venvs/diagrams/bin/python architecture/options/d/diagram.py
Gera architecture/options/d/novapay-d.png e architecture/options/d/novapay-d.drawio.

Parte da opção (c) (options/c/diagram.py, carregada abaixo), que parte da (b). Em us-west-2, além do Checkout da (c),
fica uma cópia da NovaPay inteira: a porta da API e a função com todas as rotas, as 4 tabelas como tabelas globais,
os recibos (replicação do S3) e os payouts (relógio + função), prontos para assumir se us-east-1 cair.

Pedido da própria Dana (2026-12-16): a resposta 3 dela ("a segunda região é só para o Checkout") vale para a (c),
não para a (d). As outras respostas da spec valem (architecture/specs/10x-spec.md:25-31): teto de US$ 3.000/mês em
10x e payouts até 22:00 CT.

SÓ NO PAPEL: o POLICY.md seção 1 permite uma região só (us-east-1). Nada disto pode ser criado nesta conta.

PREMISSAS a aprovar (Dana Brooks; Mei Chen no que mexe com dinheiro):
- Região: us-west-2, a mesma da (c) (c/diagram.py:14). A spec não fixou.
- Ativo-passivo: só uma região roda os payouts por noite. O relógio de us-west-2 fica DESLIGADO e só é ligado
  quando us-east-1 é dada como fora. Ligar os dois relógios ao mesmo tempo paga em dobro (risco N7).
- O CloudFront é o mesmo, global (c/diagram.py:16-18), com failover de /api/* para us-west-2.
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from _common import AMBER, GREEN, INK, LAYER, RED, STACK, STYLE, render  # noqa
from diagrams.aws.compute import Lambda
from diagrams.aws.database import DynamodbTable
from diagrams.aws.integration import EventbridgeScheduler
from diagrams.aws.storage import SimpleStorageServiceS3Bucket

_spec = importlib.util.spec_from_file_location("option_c", os.path.join(os.path.dirname(HERE), "c", "diagram.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)
B = C.B

OUT = "architecture/options/d/novapay-d"
TITLE = "Opção (d): a opção (c) mais a NovaPay inteira na segunda região, com os payouts"
REGION2 = C.REGION2
WEST = f"{REGION2} · Oregon · NovaPay inteira em espera · SÓ NO PAPEL (POLICY.md permite 1 região) · região = PREMISSA"
PAPER = C.PAPER
REPL = "PROPOSTO: tabela global, réplica de us-east-1"

N = {n[0]: n for n in C.NODES if n[0] != "checkout_w"}
N["cdn"] = N["cdn"][:6] + ("CloudFront E2YB5ID3OIR5GS (global, sem região)\n+ função novapay-rewrite\n"
                           f"PROPOSTO: grupo de origens /api/*: us-east-1 primeiro, {REGION2} se der erro",) + N["cdn"][7:]
for k in ("payments", "ledger", "refunds", "payouts"):
    detail = N[k][6].replace("\nsó us-east-1 (NÃO replicada)", "")
    detail = detail.split("\nPROPOSTO")[0] + f"\nPROPOSTO: vira tabela global, réplica em {REGION2}"
    N[k] = N[k][:6] + (detail,) + N[k][7:]
N["receipts"] = N["receipts"][:6] + (N["receipts"][6] + f"\nPROPOSTO: replicação do S3 para {REGION2}",) + N["receipts"][7:]
N["payout_fn"] = N["payout_fn"][:7] + (tuple(r for r in N["payout_fn"][7] if not r.startswith("N6")),)
N["apigw_w"] = N["apigw_w"][:2] + (WEST,) + N["apigw_w"][3:5] + (f"Porta da API ({REGION2})",
                                   f"PROPOSTO: HTTP API\nANY /api/{{proxy+}} (todas as rotas)\n{PAPER}", None)
NEW = {
    "api_w": ("api_w", 41, WEST, Lambda, "lambda", f"Cérebro dos pagamentos ({REGION2})",
              f"PROPOSTO: Lambda novapay-api\nmesmo código, todas as rotas\n{PAPER}",
              ("A1 · Mesmo código: perde centavo",)),
    "payments_w": ("payments_w", 42, WEST, DynamodbTable, "table", f"Tabela de pagamentos ({REGION2})",
                   f"{REPL}\nnovapay-payments\n{PAPER}", None),
    "ledger_w": ("ledger_w", 43, WEST, DynamodbTable, "table", f"Livro-razão ({REGION2})",
                 f"{REPL}\nnovapay-ledger\n{PAPER}", None),
    "refunds_w": ("refunds_w", 44, WEST, DynamodbTable, "table", f"Tabela de estornos ({REGION2})",
                  f"{REPL}\nnovapay-refunds\n{PAPER}", None),
    "payouts_w": ("payouts_w", 45, WEST, DynamodbTable, "table", f"Tabela de repasses ({REGION2})",
                  f"{REPL}\nnovapay-payouts\n{PAPER}",
                  ("N7 · A condição 'lojista + data' vale só dentro de uma região",)),
    "receipts_w": ("receipts_w", 46, WEST, SimpleStorageServiceS3Bucket, "bucket", f"Recibos ({REGION2})",
                   f"PROPOSTO: bucket com replicação do S3\nnovapay-receipts-*-usw2\n{PAPER}",
                   "público como o de us-east-1, se copiado igual"),
    "payout_sched_w": ("payout_sched_w", 47, WEST, EventbridgeScheduler, "eventbridge_scheduler",
                       f"Relógio dos payouts ({REGION2})",
                       f"PROPOSTO: EventBridge Scheduler\ncron(0 18 * * ? *) America/Chicago\nDESLIGADO: só liga se "
                       f"us-east-1 cair\nPREMISSA: ativo-passivo\n{PAPER}",
                       ("N7 · Os 2 relógios ligados = payout em dobro",)),
    "payout_fn_w": ("payout_fn_w", 48, WEST, Lambda, "lambda", f"Função de payouts ({REGION2})",
                    f"PROPOSTO: Lambda novapay-payouts\nmesmo código da de us-east-1\n{PAPER}",
                    ("N8 · Réplica atrasada no failover: payout menor ou repetido",)),
}
NODES = list(N.values()) + list(NEW.values())

GONE_EDGES = {("apigw_w", "checkout_w"), ("checkout_w", "payments_w"), ("cdn", "apigw_w")}
EDGES = [e for e in C.EDGES if (e[0], e[1]) not in GONE_EDGES] + [
    ("cdn", "apigw_w", f"2b. failover: /api/* para {REGION2} se us-east-1 der erro", False, True),
    ("apigw_w", "api_w", "3b. chama (AWS_PROXY)", False, False),
    ("api_w", "payments_w", "4b. grava o pagamento", False, False),
    ("api_w", "ledger_w", "4b. lança no razão", False, False),
    ("api_w", "refunds_w", "estornos", False, False),
    ("api_w", "receipts_w", "5b. gera recibo", False, False),
    ("ledger", "ledger_w", "tabela global (nos 2 sentidos)", False, False, True),
    ("refunds", "refunds_w", "tabela global (nos 2 sentidos)", False, False, True),
    ("payouts", "payouts_w", "tabela global (nos 2 sentidos)", True, False, True),
    ("receipts", "receipts_w", "replicação do S3", False, True),
    ("payout_sched_w", "payout_fn_w", "18:00 CT, só se ligado no failover", True, True),
    ("payout_fn_w", "payouts_w", "grava 1 payout por lojista/dia", True, False),
    ("payout_fn_w", "payments_w", "lê os pagamentos do dia", False, False),
]
LAYOUT = C.LAYOUT

SOURCES = {**C.SOURCES,
           **{k: f"PROPOSTO (não existe). Pedido da Dana (opção d); preço no passo 5 da skill design-option"
              for k in NEW},
           "apigw_w": "PROPOSTO (não existe). Preço: Price List USW2-ApiGatewayHttpRequest SKU 3SQQ3927Z9JFR3Z7"}
SOURCES.pop("checkout_w", None)
SHORT = {**C.SHORT, **{k: "proposta (opção d)" for k in NEW}}
SHORT.pop("checkout_w", None)

# PREMISSAS dos custos dos riscos: iguais às da (b) e da (c); ~US$ 2,0M (1x) / ~US$ 20M (10x) pagos por noite
# (10x-brief.md:15). Global tables do DynamoDB copiam em segundos, sem garantia; uma escrita condicional só é
# checada na região onde acontece (premissa do time, a confirmar com a Mei Chen).
RISK_COSTS = [r for r in C.RISK_COSTS if r[0] not in ("N5", "N6")] + [
    ("N7", "Payout rodando nas 2 regiões na mesma noite",
     "a condição lojista+data não vê a outra região: paga em dobro, ~US$ 2,0M (1x) / ~US$ 20M (10x) por noite"),
    ("N8", "Réplica atrasada quando us-east-1 cai",
     "pagamentos dos últimos segundos podem não ter chegado: payout da noite sai menor, ou se repete depois"),
]
WHY = [
    ["O que o dinheiro a mais compra: se us-east-1 cair, a NovaPay inteira continua, inclusive os payouts."],
    ["Na (c), us-east-1 fora às 18:00 CT para os payouts até ela voltar (risco N6 da c)."],
    [f'<FONT COLOR="{AMBER}">Pedido da Dana: a resposta 3 (só Checkout) vale para a (c), não para a (d).</FONT>'],
    [f'<FONT COLOR="{AMBER}">PREMISSA: ativo-passivo, só uma região roda os payouts por noite.</FONT>'],
    [f'<FONT COLOR="{AMBER}">PREMISSA: região {REGION2}, a mesma da (c). SÓ NO PAPEL: POLICY.md permite 1 região.</FONT>'],
]
PRICE = [  # options/PRICES-1x-10x.md, seção "Opção (d)" e resumo (linha da (d))
    ["<B>Total por mês</B>", "<B>1x: US$ 120,49</B>", "<B>10x: US$ 1.126,01</B>"],
    ["Teto da Dana em 10x (spec, resposta 1)", "", "US$ 3.000,00: dentro"],
    ["A mais que a (c), em 10x", "", "US$ 189,27"],
    ["Maior peça própria: cópia dos recibos em us-west-2", "", "US$ 114,06"],
    ["Fonte: architecture/options/PRICES-1x-10x.md (Price List, preço cheio)", "", ""],
]
GIVE_UP = [  # do que a (d) abre mão em relação às outras opções
    ["Custa US$ 286,70/mês a mais que a (b) e US$ 189,27 a mais que a (c) em 10x (PRICES-1x-10x.md)."],
    ["Mais peças para manter iguais nas 2 regiões: cada mudança de código vai para as duas."],
    [f'<FONT COLOR="{RED}">Payouts em 2 regiões exigem uma trava que valha entre regiões (N7): código novo (Mei Chen).</FONT>'],
    [f'<FONT COLOR="{AMBER}">SÓ NO PAPEL: precisa de uma exceção ao POLICY.md seção 1 para existir.</FONT>'],
]

if __name__ == "__main__":
    render({
        "out": OUT, "title": TITLE, "nodes": NODES, "edges": EDGES, "layout": LAYOUT,
        "groups": [(C.EAST, None, ("#F7F9FC", INK, "rounded,bold", "22")),
                   (STACK, C.EAST, STYLE[STACK]), (C.PROPOSED, C.EAST, STYLE[C.PROPOSED]),
                   (C.UNTAGGED, C.EAST, STYLE[C.UNTAGGED]),
                   (WEST, None, ("#FFF8E6", AMBER, "rounded,dashed,bold", "22"))],
        "pin_to": B.MOLDE,
        # us-west-2 numa faixa nova embaixo, cada peça alinhada com a sua par em us-east-1;
        # peças com a mesma coluna vão para a faixa seguinte
        "place": {**B.PLACE,
                  "payout_sched_w": ("below", "legacy_sg"), "payout_fn_w": ("below", "legacy"),
                  "apigw_w": ("below", "apigw"), "api_w": ("below", "api"),
                  "payments_w": ("below", "payments"), "payouts_w": ("below", "payouts"),
                  "ledger_w": ("below", "ledger", 1), "refunds_w": ("below", "refunds", 1),
                  "receipts_w": ("below", "receipts", 2)},
        "layer": LAYER, "spof": set(), "sources": SOURCES, "short": SHORT, "risk_costs": RISK_COSTS,
        "legend_extra": [f'<FONT COLOR="{AMBER}">Grupo âmbar tracejado = segunda região, SÓ NO PAPEL</FONT>'],
        "boxes": [
            ("O que saiu com o servidor (igual à opção b)", B.GONE, GREEN, "#EAF7EC", GREEN),
            ("Payouts até 22:00 CT? (a conta; igual à opção b, em uma região por noite)", B.window_rows(), INK,
             "#FFFFFF", "#9AA8BC"),
            ("Segunda região inteira: por quê e premissas", WHY, INK, "#FFF8E6", AMBER),
            ("Do que a (d) abre mão", GIVE_UP, INK, "#FFFFFF", "#9AA8BC"),
            ("Preço por mês, us-east-1 + us-west-2, Price List", PRICE, INK, "#FFFFFF", "#9AA8BC"),
        ],
    })
