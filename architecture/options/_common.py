"""Peças comuns aos diagramas das opções (a), (b) e (c) da NovaPay em 10x.

Estilo copiado de architecture/diagram.py (2026-12-14): ícones AWS reais da biblioteca `diagrams`, rótulo de cada
caixa numa tabela HTML do graphviz (a caixa cresce com o texto, então o texto cabe no quadro), todas as setas no
layout, riscos em vermelho, moldura vermelha cheia para ponto único de falha, legenda, e o mesmo desenho exportado
para draw.io com as posições do PNG.

Este arquivo NÃO descreve o servidor antigo de payouts: as caixas dele só existem em options/a/diagram.py.
Assim o `grep` do id e do nome do servidor dá 0 em options/b e options/c, inclusive no que elas importam.

Somente leitura: nada aqui chama a AWS. Os números vieram de comandos de leitura e da AWS Price List, citados em
SOURCES e em PRICE (2026-12-16, conta 890364039232, us-east-1).
"""
import html
import json
import os
import sys
import textwrap
import xml.dom.minidom
from decimal import ROUND_HALF_UP, Decimal as D

from diagrams import Cluster, Diagram, Edge
from diagrams.aws.compute import Lambda
from diagrams.aws.cost import Budgets
from diagrams.aws.database import DynamodbTable
from diagrams.aws.general import MobileClient
from diagrams.aws.integration import EventbridgeCustomEventBusResource, EventbridgeScheduler
from diagrams.aws.management import CloudwatchAlarm, CloudwatchLogs, SystemsManagerParameterStore
from diagrams.aws.network import APIGateway, CloudFront
from diagrams.aws.security import IAM, SecretsManager
from diagrams.aws.storage import SimpleStorageServiceS3Bucket
from diagrams.generic.blank import Blank

RED = "#D0021B"
INK = "#232F3E"
AMBER = "#9A5B00"   # premissa ou conflito: precisa do OK de alguém
GREEN = "#1E7B34"   # peça proposta (não existe na conta hoje)
ICON_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(sys.modules["diagrams"].__file__)))
WRAP = 30  # caracteres por linha de rótulo (igual ao diagram.py): o texto cabe nos quadros
SPOF_LABEL = "SINGLE POINT OF FAILURE"
CODES = ("R1", "R2", "R3", "R4", "A1", "N1", "N2", "N3", "N4", "N5", "N6")

# Grupos que se repetem. Estilo = (fundo, borda, estilo, tamanho da fonte).
STACK = "Stack novapay (CloudFormation, managed-by=platform)"
UNTAGGED = "Fora da stack e SEM tag (achado pelo nome)"
PROPOSED = "PROPOSTO: payouts serverless (não existe na conta hoje)"
STYLE = {
    STACK: ("#EAF3FB", "#5A6B86", "rounded", "18"),
    UNTAGGED: ("#FFF1F0", RED, "rounded,dashed", "18"),
    PROPOSED: ("#EAF7EC", GREEN, "rounded,dashed", "18"),
}
ENTRADA = "1 · Entrada: site e API"
APP = "2 · Aplicação"
DADOS = "3 · Dados"
OPER = "4 · Operação, controle e plataforma"
LAYERS = (ENTRADA, APP, DADOS, OPER)
LAYER = {
    "cdn": ENTRADA, "web": ENTRADA, "apigw": ENTRADA,
    "api": APP, "robot": APP, "status_sched": APP, "status_fn": APP, "bus": APP,
    "payments": DADOS, "ledger": DADOS, "refunds": DADOS, "payouts": DADOS, "receipts": DADOS, "backups": DADOS,
    "logs": OPER, "alarms": OPER, "platform": OPER, "budget": OPER, "identity": OPER, "secret": OPER,
}

# 10x: a API precisa de mais execuções simultâneas do que a conta tem hoje (vale para as 3 opções).
CONC = ("N1 · 10x: ~29 Lambdas simultâneas em média; a conta permite 10")


def risks(risk):
    return () if not risk else (risk,) if isinstance(risk, str) else tuple(risk)


# ----------------------------------------------------------------------------------------------
# Caixas que existem hoje e ficam nas 3 opções (descoberta de 2026-12-14, conferida em 2026-12-16).
# (id, passo, grupo, ícone diagrams, ícone draw.io, nome simples, detalhe, risco)
# Linhas do detalhe que começam com "PREMISSA" ou "CONFLITO" saem em âmbar.
# ----------------------------------------------------------------------------------------------
def base_nodes():
    return {
        "cliente": ("cliente", 1, None, MobileClient, "mobile_client",
                    "Celular do cliente", "compra um café em /pay", None),
        "cdn": ("cdn", 2, STACK, CloudFront, "cloudfront",
                "Site e CDN", "CloudFront E2YB5ID3OIR5GS\n+ função novapay-rewrite", None),
        "web": ("web", 3, STACK, SimpleStorageServiceS3Bucket, "bucket",
                "Páginas do site", "S3 novapay-web-890364039232", None),
        "apigw": ("apigw", 4, STACK, APIGateway, "api_gateway",
                  "Porta da API", "HTTP API bz90swxuzg\nANY /api/{proxy+}, auth NONE",
                  ("R3 · Sem access log",)),
        "api": ("api", 5, STACK, Lambda, "lambda",
                "Cérebro dos pagamentos", "Lambda novapay-api\n(payments, refunds, payouts, status)",
                ("A1 · Perde centavo (float)", CONC)),
        "payments": ("payments", 6, STACK, DynamodbTable, "table",
                     "Tabela de pagamentos", "DynamoDB novapay-payments (714 itens)",
                     "sem backup contínuo (PITR) nem proteção contra exclusão"),
        "ledger": ("ledger", 7, STACK, DynamodbTable, "table",
                   "Livro-razão", "DynamoDB novapay-ledger",
                   "sem backup contínuo (PITR) nem proteção contra exclusão"),
        "refunds": ("refunds", 8, STACK, DynamodbTable, "table",
                    "Tabela de estornos", "DynamoDB novapay-refunds",
                    "sem backup contínuo (PITR) nem proteção contra exclusão"),
        "payouts": ("payouts", 9, STACK, DynamodbTable, "table",
                    "Tabela de repasses ao lojista", "DynamoDB novapay-payouts",
                    "sem PITR; repasses em dobro já gravados"),
        "receipts": ("receipts", 10, STACK, SimpleStorageServiceS3Bucket, "bucket",
                     "Recibos dos clientes", "S3 novapay-receipts-890364039232",
                     "público: qualquer um com o link lê o recibo"),
        "bus": ("bus", 11, STACK, EventbridgeCustomEventBusResource, "eventbridge_custom_event_bus",
                "Barramento de eventos", "EventBridge novapay\n0 regras: ninguém escuta", None),
        "logs": ("logs", 12, STACK, CloudwatchLogs, "cloudwatch_logs",
                 "Logs das Lambdas", "log groups /aws/lambda/novapay-*\n(novapay-api sem retenção)", None),
        "robot": ("robot", 13, STACK, EventbridgeScheduler, "eventbridge_scheduler",
                  "Robô de tráfego", "Scheduler novapay-traffic-robot\nrate(20 minutes)", None),
        "status_sched": ("status_sched", 14, STACK, EventbridgeScheduler, "eventbridge_scheduler",
                         "Relógio da página de status", "Scheduler novapay-status-checks\nrate(5 minutes)", None),
        "status_fn": ("status_fn", 15, STACK, Lambda, "lambda",
                      "Checagens da página /status", "Lambda novapay-status", None),
        "alarms": ("alarms", 20, STACK, CloudwatchAlarm, "alarm",
                   "Alarmes", "8 alarmes CloudWatch novapay-*",
                   ("R3 · Alarmes não avisam ninguém", "R3 · Sem CloudTrail na conta", "nenhum alarme na API")),
        "backups": ("backups", 21, STACK, SimpleStorageServiceS3Bucket, "bucket",
                    "Cofre de backups", "S3 novapay-backups-890364039232",
                    ("R3 · Último backup há 44 dias",)),
        "ssm": ("ssm", 23, UNTAGGED, SystemsManagerParameterStore, "parameter_store",
                "Parâmetros SSM", "/novapay/module, /novapay/track,\n/novapay/checks/*",
                "fora da stack e sem tag: sem dono declarado"),
        "platform": ("platform", 24, STACK, Lambda, "lambda",
                     "Ferramenta novapay (plataforma)", "Lambda novapay-platform\n(só leitura para agentes)", None),
        "budget": ("budget", 25, STACK, Budgets, "budgets",
                   "Orçamento de US$ 50", "Budget novapay-budget\n2 ações de hard stop", None),
        "identity": ("identity", 26, STACK, IAM, "identity_and_access_management",
                     "Identidade do agente",
                     "user novapay-agent\npolíticas NovaPayAgent, NovaPayBoundary\nroles NovaPayStackRole-*", None),
        "secret": ("secret", 27, STACK, SecretsManager, "secrets_manager",
                   "Cofre da chave do agente", "Secrets Manager novapay-agent-key\n(valor nunca lido)", None),
    }


# Setas que existem hoje e ficam nas 3 opções: (origem, destino, rótulo, risco?, tracejada?)
BASE_EDGES = [
    ("cliente", "cdn", "1. abre /pay (HTTPS)", False, False),
    ("cdn", "web", "páginas: / e /assets/*", False, False),
    ("cdn", "apigw", "2. /api/*", False, False),
    ("apigw", "api", "3. chama (AWS_PROXY)", False, False),
    ("api", "payments", "4. grava o pagamento", False, False),
    ("api", "ledger", "4. lança no razão", False, False),
    ("api", "refunds", "estornos", False, False),
    ("api", "receipts", "5. gera recibo HTML", False, False),
    ("cliente", "receipts", "lê recibo por link público", True, True),
    ("api", "bus", "publica evento (EVENT_BUS)", False, True),
    ("api", "logs", "logs", False, True),
    ("robot", "api", "clientes de teste a cada 20 min", False, False),
    ("status_sched", "status_fn", "a cada 5 min", False, False),
    ("status_fn", "logs", "logs", False, True),
    ("status_fn", "backups", "confere backups", False, True),
    ("platform", "ssm", "grava /novapay/module", True, True),
    ("platform", "web", "publica páginas (WEB_BUCKET)", False, True),
    ("platform", "logs", "logs", False, True),
    ("status_fn", "budget", "confere gasto", False, True),
    ("budget", "identity", "US$ 50: tira permissões (HardStopAgent)", False, True),
    ("secret", "identity", "guarda a chave de acesso", False, True),
]

# Fonte de cada caixa comum (todos comandos de leitura).
BASE_SOURCES = {
    "cliente": "aws cloudformation describe-stacks --stack-name novapay -> Output BuyACoffee (/pay)",
    "cdn": "list-stack-resources -> Distribution E2YB5ID3OIR5GS; cloudfront get-distribution-config",
    "web": "list-stack-resources -> WebBucket novapay-web-890364039232",
    "apigw": "apigatewayv2 get-routes -> ANY /api/{proxy+} NONE; get-stages -> sem access log",
    "api": "lambda get-function-configuration novapay-api (256 MB, 15 s, sem VPC); "
           "lambda get-account-settings -> ConcurrentExecutions 10 (2026-12-16)",
    "payments": "dynamodb describe-table novapay-payments -> PAY_PER_REQUEST, 714 itens, 290.322 bytes (2026-12-16)",
    "ledger": "dynamodb describe-table novapay-ledger; describe-continuous-backups -> PITR DISABLED",
    "refunds": "dynamodb describe-table novapay-refunds; PITR DISABLED",
    "payouts": "dynamodb describe-table novapay-payouts; curl GET /api/payouts -> 2 repasses por noite",
    "receipts": "s3api get-bucket-policy-status -> IsPublic True",
    "bus": "events list-rules --event-bus-name novapay -> []",
    "logs": "logs describe-log-groups -> /aws/lambda/novapay-api sem retenção",
    "robot": "scheduler list-schedules / get-schedule novapay-traffic-robot",
    "status_sched": "scheduler get-schedule novapay-status-checks",
    "status_fn": "lambda get-function-configuration novapay-status",
    "alarms": "cloudwatch describe-alarms --alarm-name-prefix novapay- -> 8 alarmes (2026-12-16)",
    "backups": "s3api list-objects-v2 -> 0 objetos",
    "ssm": "ssm describe-parameters -> /novapay/* (2026-12-16); sem tags",
    "platform": "list-stack-resources -> PlatformFunction novapay-platform",
    "budget": "list-stack-resources -> Budget novapay-budget, HardStopAgent",
    "identity": "list-stack-resources + sts get-caller-identity",
    "secret": "secretsmanager list-secrets (só o nome)",
}
BASE_SHORT = {
    "cliente": "Output BuyACoffee da stack", "cdn": "cloudfront get-distribution-config",
    "web": "list-stack-resources", "apigw": "apigatewayv2 get-routes",
    "api": "lambda get-function-configuration + get-account-settings", "payments": "dynamodb describe-table",
    "ledger": "dynamodb describe-table", "refunds": "dynamodb describe-table",
    "payouts": "dynamodb describe-table + GET /api/payouts", "receipts": "s3api get-bucket-policy-status",
    "bus": "events list-rules (0 regras)", "logs": "logs describe-log-groups",
    "robot": "scheduler get-schedule", "status_sched": "scheduler get-schedule",
    "status_fn": "lambda get-function-configuration", "alarms": "cloudwatch describe-alarms",
    "backups": "s3api list-objects-v2 (0 objetos)", "ssm": "ssm describe-parameters (sem tag)",
    "platform": "list-stack-resources", "budget": "list-stack-resources", "identity": "list-stack-resources + sts",
    "secret": "secretsmanager list-secrets (só o nome)",
}

# ==============================================================================================
# PREÇO (rascunho do passo 3 da spec; o passo 3 ainda espera o OK da Dana e da Rachel Kim).
# Tudo em Decimal; o total vira centavos inteiros (POLICY.md seção 4). Mês = 30,4167 dias (PRICES.md:7).
# Volumes do Financeiro (spec, "Premissa de volume"): 1x = 75.000 pagamentos, 450 estornos, 4.820 payouts por dia;
# 10x = 750.000, 4.500, 48.200 (10x-brief.md:14-17).
# Preço unitário: AWS Price List, us-east-1 (e us-west-2 na opção c), consultado em 2026-12-16 (SKU ao lado).
# ==============================================================================================
MONTH = D("30.4167")
PRICE = {
    "lambda_gbs": (D("0.0000133334"), "AWSLambda Lambda-GB-Second-ARM SKU 72SBSFWPMDTH8S3J"),
    "lambda_req": (D("0.0000002"), "AWSLambda Request-ARM SKU K7BX6567RJ67A2KE"),
    "apigw_req": (D("0.000001"), "AmazonApiGateway ApiGatewayHttpRequest SKU FC2TWT2UEPTBKVBX"),
    "ddb_wru": (D("0.000000625"), "AmazonDynamoDB WriteRequestUnits SKU FGXVD96DKJMUASY3"),
    "ddb_rru": (D("0.000000125"), "AmazonDynamoDB ReadRequestUnits SKU 4W4ZMC46EHE8XTTZ"),
    "ddb_gb": (D("0.25"), "AmazonDynamoDB TimedStorage-ByteHrs SKU F3E2EDSYC6ZNW7XP"),
    "cf_req": (D("0.000001"), "AmazonCloudFront US-Requests-Tier2-HTTPS SKU NPFD6SEH9MXS8M4J"),
    "cf_gb": (D("0.085"), "AmazonCloudFront US-DataTransfer-Out-Bytes SKU GV2WFGX37Q9PDSHF"),
    "s3_put": (D("0.000005"), "AmazonS3 Requests-Tier1 SKU E9YHNFENF4XQBZR6"),
    "s3_gb": (D("0.023"), "AmazonS3 TimedStorage-ByteHrs SKU WP9ANXZGBYYSGJEA"),
    "eb_event": (D("0.000001"), "AWSEvents Event-64K-Chunks SKU ZA92ERYNKX457AJD"),
    "sched": (D("0.000001"), "AWSEvents ScheduledInvocation SKU UYXR5PNB8BYSVPGV"),
    "logs_gb": (D("0.50"), "AmazonCloudWatch VendedLog-Bytes SKU GHRXAWYBWDN7X39F"),
    "t4g_small": (D("0.0168"), "AmazonEC2 BoxUsage:t4g.small SKU 9GWX7R3VJUG9P8Y8"),
    "ipv4": (D("0.005"), "AmazonVPC PublicIPv4:InUseAddress SKU 4GQUNXTFWVSGPUZK"),
    "gp3_gb": (D("0.08"), "AmazonEC2 EBS:VolumeUsage.gp3 SKU JG3KUJMBRGHV3N8G"),
    "usw2_rwru": (D("0.000000625"), "AmazonDynamoDB USW2-ReplWriteRequestUnits SKU 3VHHM5XHVVVUCGAJ"),
    "usw2_ddb_gb": (D("0.25"), "AmazonDynamoDB USW2-TimedStorage-ByteHrs SKU UNCJFSHZ2ZQGDPJV"),
    "use1_rwru": (D("0.000000625"), "AmazonDynamoDB ReplWriteRequestUnits SKU 3XWM5KJM296GT93W"),
    "xfer_usw2": (D("0.02"), "AWSDataTransfer USE1-USW2-AWS-Out-Bytes SKU XGXYRYWGNXSSEUVT"),
}
# Uso por pagamento, medido na amostra (PRICES.md):
LAMBDA_S = D("3.279")       # 265.630 ms/dia / 81 chamadas (PRICES.md:29); alto por cold start: é um teto
CF_REQ_PER_PAY = 5          # PREMISSA: /pay + 3 arquivos + 1 chamada /api por pagamento
CF_BYTES_PER_REQ = 11733    # 1.760.022 B / 150 requisições (PRICES.md:37)
PAY_BYTES = 407             # 290.322 B / 714 itens (describe-table, 2026-12-16)
LEDGER_BYTES = 136          # 50.961 B / 376 itens (PRICES.md:36 e diagram.py)
RECEIPT_BYTES = 1242        # 720.395 B / 580 recibos (PRICES.md:30)
LOG_BYTES_PER_CALL = 640    # 51.850 B/dia / 81 chamadas (PRICES.md:32)
PAYOUT_S = D("0.436")       # 35 min / 4.820 payouts (10x-brief.md:16,18)
# Linhas fixas de PRICES.md que não crescem com o tráfego e não dependem do servidor antigo:
# orçamento 3,041667 + 8 alarmes 0,80 + segredo 0,400070 + status 0,328631 + cofre de backups 0,043800
# + relógio de status 0,008760 + robô 0,002190 + ferramenta 0,000132 (PRICES.md:22-38).
FIXED = D("3.041667") + D("0.80") + D("0.400070") + D("0.328631") + D("0.043800") + D("0.008760") \
    + D("0.002190") + D("0.000132")


def p(k):
    return PRICE[k][0]


def volumes(mult):
    return 75000 * mult, 450 * mult, 4820 * mult


def checkout_cost(mult):
    """Peças serverless do Checkout (iguais nas 3 opções), em US$/mês."""
    pay, ref, _ = volumes(mult)
    calls = (pay + ref) * MONTH
    paym = pay * MONTH
    cf = paym * CF_REQ_PER_PAY * p("cf_req") + paym * CF_REQ_PER_PAY * CF_BYTES_PER_REQ / D(10**9) * p("cf_gb")
    apigw = calls * p("apigw_req")
    lam = calls * (LAMBDA_S * D("0.25") * p("lambda_gbs") + p("lambda_req"))
    ddb = calls * 2 * p("ddb_wru") + paym * (PAY_BYTES + LEDGER_BYTES) / D(10**9) * p("ddb_gb")
    s3 = paym * p("s3_put") + paym * RECEIPT_BYTES / D(10**9) * p("s3_gb")
    other = paym * p("eb_event") + calls * LOG_BYTES_PER_CALL / D(10**9) * p("logs_gb")
    return {"CloudFront (site e CDN)": cf, "API Gateway (porta da API)": apigw,
            "Lambda novapay-api": lam, "DynamoDB (pagamentos, razão, estornos)": ddb,
            "S3 recibos": s3, "EventBridge + logs": other}


def cents(usd):
    return int((usd * 100).quantize(D("1"), rounding=ROUND_HALF_UP))


def money(c):
    """centavos inteiros -> 'US$ 1.234,56'"""
    s = f"{c // 100:,}".replace(",", ".")
    return f"US$ {s},{c % 100:02d}"


def price_rows(extra):
    """extra(mult) -> {linha: US$}. Devolve linhas da tabela e os totais em centavos (1x, 10x)."""
    rows, tot = [], {1: 0, 10: 0}
    lines = {}
    for mult in (1, 10):
        d = {"Fixos da plataforma (PRICES.md:22-38)": FIXED, **checkout_cost(mult), **extra(mult)}
        for k, v in d.items():
            lines.setdefault(k, {})[mult] = cents(v)
            tot[mult] += cents(v)
    for k, v in lines.items():
        rows.append([html.escape(k), money(v[1]), money(v[10])])
    over = "" if tot[10] <= 300000 else " ACIMA DO TETO"
    rows.append(["<B>Total por mês</B>", f"<B>{money(tot[1])}</B>", f"<B>{money(tot[10])}{over}</B>"])
    rows.append(["Teto da Dana em 10x (spec, resposta 1)", "", "US$ 3.000,00"])
    return rows, tot


# ==============================================================================================
# Desenho
# ==============================================================================================
def _tone(line):
    if line.startswith(("PREMISSA", "CONFLITO", "SÓ NO PAPEL")):
        return AMBER
    if line.startswith("PROPOSTO"):
        return GREEN
    return INK


def label_lines(name, detail, risk, short):
    lines = [(name, INK), *((d, _tone(d)) for d in detail.split("\n")), (f"fonte: {short}", INK)]
    for r in risks(risk):
        lines.append((r if r[:2] in CODES else f"RISCO: {r}", RED))
    out = []
    for line, color in lines:
        for w in textwrap.wrap(line, WRAP, break_on_hyphens=False):
            out.append((w, color))
    return out


def html_label(icon, lines):
    img = os.path.join(ICON_ROOT, icon._icon_dir, icon._icon)
    rows = "<BR/>".join(f'<FONT COLOR="{c}">{html.escape(t)}</FONT>' for t, c in lines)
    return (f'<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="2">'
            f'<TR><TD FIXEDSIZE="TRUE" WIDTH="64" HEIGHT="64"><IMG SRC="{img}" SCALE="TRUE"/></TD></TR>'
            f'<TR><TD>{rows}</TD></TR></TABLE>>')


def html_box(title, rows, color, fill, border):
    cell = '<TD ALIGN="LEFT">{}</TD>'
    body = "".join("<TR>" + "".join(cell.format(c) for c in r) + "</TR>" for r in rows)
    span = max(len(r) for r in rows)
    return (f'<<TABLE BORDER="1" COLOR="{border}" BGCOLOR="{fill}" CELLBORDER="0" CELLSPACING="0" '
            f'CELLPADDING="5"><TR><TD COLSPAN="{span}" ALIGN="LEFT"><FONT COLOR="{color}" POINT-SIZE="14">'
            f'<B>{html.escape(title)}</B></FONT></TD></TR>{body}</TABLE>>')


def render(cfg):
    """cfg: out, title, nodes (lista), edges, layout, groups [(nome, pai, estilo)], spof, sources, short,
    risk_costs, legend_extra, boxes [(título, linhas, cor, fundo, borda)].
    save_layout: grava as posições finais (JSON) para outras opções usarem como molde.
    pin_to + place: usa o molde: o que existe no molde fica no MESMO lugar; place diz onde vai o que é novo."""
    nodes, edges = cfg["nodes"], cfg["edges"]
    ids = {n[0] for n in nodes}
    for a, b, *_ in edges:
        assert a in ids and b in ids, (a, b)
    miss = [n[0] for n in nodes if n[0] not in cfg["sources"] or n[0] not in cfg["short"]]
    assert not miss, f"caixas sem fonte: {miss}"

    d, made = _build(cfg, None)
    if cfg.get("pin_to"):
        # 2ª passada: mesmas posições do molde; o graphviz só desenha (neato -n2), sem refazer o layout
        with open(cfg["pin_to"], encoding="utf-8") as f:
            ref = json.load(f)
        pins = _pins(cfg, ref, _read_layout(d.dot.pipe(format="json", quiet=True)))
        d, made = _build(cfg, pins)
        with open(f"{cfg['out']}.png", "wb") as f:
            f.write(d.dot.pipe(format="png", engine="neato", neato_no_op=2, quiet=True))
        plain = d.dot.pipe(format="plain", engine="neato", neato_no_op=2, quiet=True).decode()
    else:
        plain = d.dot.pipe(format="plain", quiet=True).decode()
        if cfg.get("save_layout"):
            with open(cfg["save_layout"], "w", encoding="utf-8") as f:
                json.dump(_read_layout(d.dot.pipe(format="json", quiet=True)), f, indent=1, sort_keys=True)

    write_drawio(cfg, made, plain)
    print(f"ok: {len(nodes)} caixas, {len(edges)} setas -> {cfg['out']}.png e {cfg['out']}.drawio")


def _read_layout(raw):
    """posições do graphviz (pontos, y para cima): nós (centro, largura, altura), grupos (bb) e setas (curva)."""
    g = json.loads(raw)
    objs = g.get("objects", [])
    names = [o["name"] for o in objs]
    out = {"bb": g["bb"], "nodes": {}, "clusters": {}, "edges": {}}
    for o in objs:
        if "pos" in o:
            x, y = (float(v) for v in o["pos"].split(","))
            out["nodes"][o["name"]] = [x, y, float(o["width"]) * 72, float(o["height"]) * 72]
        elif "bb" in o:
            out["clusters"][o["name"]] = o["bb"]
    for e in g.get("edges", []):
        if e.get("style") == "invis":
            continue
        out["edges"][_ekey(names[e["tail"]], names[e["head"]], e.get("label", ""))] = [e.get("pos"), e.get("lp")]
    return out


def _ekey(a, b, label):
    return f"{a}|{b}|{label}"


def _pins(cfg, ref, mine):
    """Posições desta opção no sistema de coordenadas do molde."""
    rn, sz = ref["nodes"], mine["nodes"]
    pos = {}
    for nid in (n[0] for n in cfg["nodes"]):
        if nid in rn:
            # alinhado pelo topo: o ícone fica no mesmo lugar do molde e o texto a mais cresce para baixo
            x, y, _, h = rn[nid]
            pos[nid] = [x, y + h / 2 - sz[nid][3] / 2]
    # o que é novo: ("at", nó do molde) = no lugar dele; ("below", nó do molde) = faixa nova abaixo de tudo,
    # alinhado na vertical com aquele nó
    low = min(min(float(c.split(",")[1]) for c in ref["clusters"].values()),
              min(v[1] - v[3] / 2 for v in rn.values()))
    row_h = max([sz[k][3] for k, r in cfg.get("place", {}).items() if r[0] == "below"] or [0])
    for nid, (kind, anchor, *row) in cfg.get("place", {}).items():
        # ("below", nó, n): n-ésima faixa abaixo de tudo (0 = a primeira), para peças com a mesma coluna
        x, y = rn[anchor][:2]
        n = row[0] if row else 0
        pos[nid] = [x, y] if kind == "at" else [x, low - 260 - row_h / 2 - n * (row_h + 80)]
    missing = [n[0] for n in cfg["nodes"] if n[0] not in pos]
    assert not missing, f"sem lugar no molde (use 'place'): {missing}"
    # quadros de texto (legenda, riscos, preço): numa linha, no topo, a partir de onde começava a legenda do molde
    boxes = sorted((k for k in sz if k.startswith("box")), key=lambda k: int(k[3:]))
    x = rn["box0"][0] - rn["box0"][2] / 2
    top = max(rn[k][1] + rn[k][3] / 2 for k in rn if k.startswith("box"))
    for k in boxes:
        w, h = sz[k][2:]
        pos[k] = [x + w / 2, top - h / 2]
        x += w + 40

    def ext(nid):
        x, y = pos[nid]
        w, h = sz[nid][2:]
        return [x - w / 2, y - h / 2, x + w / 2, y + h / 2]

    # grupos: o do molde fica igual, só cresce se um texto maior passaria da borda;
    # o novo é desenhado em volta do que tem dentro
    bb = {}
    parent = {g: p for g, p, _ in cfg["groups"]}
    layer_of = cfg.get("layer", LAYER)

    def around(parts, m, top):
        return [min(e[0] for e in parts) - m, min(e[1] for e in parts) - m,
                max(e[2] for e in parts) + m, max(e[3] for e in parts) + m + top]

    def keep_or_grow(key, parts, m, top):
        if key not in ref["clusters"]:
            return around(parts, m, top)
        r = [float(v) for v in ref["clusters"][key].split(",")]
        need = around(parts, 12, 0)
        return [min(r[0], need[0]), min(r[1], need[1]), max(r[2], need[2]), max(r[3], need[3])]

    for g in parent:
        for layer in LAYERS:
            inner = [n[0] for n in cfg["nodes"] if n[2] == g and layer_of.get(n[0]) == layer]
            if inner:
                bb[(g, layer)] = keep_or_grow(f"cluster_{layer}", [ext(i) for i in inner], 24, 26)

    def group_bb(g):
        parts = [ext(n[0]) for n in cfg["nodes"] if n[2] == g and layer_of.get(n[0]) is None]
        parts += [bb[(g, layer)] for layer in LAYERS if (g, layer) in bb]
        parts += [group_bb(c) for c, p in parent.items() if p == g]
        return keep_or_grow(f"cluster_{g}", parts, 30 if parent.get(g) is None else 24, 34)

    for g in parent:
        bb[g] = group_bb(g)
    allb = list(bb.values()) + [ext(k) for k in pos]
    graph_bb = [min(b[0] for b in allb) - 40, min(b[1] for b in allb) - 80,
                max(b[2] for b in allb) + 40, max(b[3] for b in allb) + 40]
    return {"pos": pos, "bb": bb, "graph_bb": graph_bb, "edges": ref["edges"]}


def _fmt(b):
    return ",".join(f"{v:.2f}" for v in b)


def _build(cfg, pins):
    """Monta o grafo. pins=None: o graphviz faz o layout (dot). pins: posições fixas do molde."""
    nodes, edges = cfg["nodes"], cfg["edges"]
    groups = cfg["groups"]  # lista ordenada: (nome, pai ou None, (fundo, borda, estilo, fonte))
    children = {}
    for g, parent, _ in groups:
        children.setdefault(parent, []).append(g)
    style = {g: s for g, _, s in groups}

    graph_attr = {"fontsize": "30", "pad": "1.0", "nodesep": "0.7", "ranksep": "1.4", "splines": "spline",
                  "newrank": "true", "labelloc": "t", "fontcolor": INK}
    if pins:
        graph_attr.update({"bb": _fmt(pins["graph_bb"]), "splines": "true"})
    cfg = {**cfg, "_pins": pins}
    made = {}
    with Diagram(cfg["title"], filename=cfg["out"], show=False, direction="LR", outformat="png",
                 graph_attr=graph_attr, node_attr={"fontsize": "11"}) as d:
        for n in nodes:
            if n[2] is None:
                made[n[0]] = _mk(n, cfg)

        def draw_group(g):
            bg, pen, st, fs = style[g]
            ga = {"bgcolor": bg, "fontsize": fs, "pencolor": pen, "margin": "30",
                  "style": st, "fontcolor": pen if pen != "#5A6B86" else INK}
            if pins:
                ga["bb"] = _fmt(pins["bb"][g])
            with Cluster(g, graph_attr=ga):
                for child in children.get(g, []):
                    draw_group(child)
                members = [n for n in nodes if n[2] == g]
                for layer in (*LAYERS, None):
                    inner = [n for n in members if cfg.get("layer", LAYER).get(n[0]) == layer]
                    if not inner:
                        continue
                    if layer is None:
                        for n in inner:
                            _place(n, made, cfg)
                        continue
                    la = {"bgcolor": "#FFFFFF", "pencolor": "#9AA8BC", "fontsize": "15", "margin": "24",
                          "style": "rounded"}
                    if pins:
                        la["bb"] = _fmt(pins["bb"][(g, layer)])
                    with Cluster(layer, graph_attr=la):
                        for n in inner:
                            _place(n, made, cfg)

        for g in children.get(None, []):
            draw_group(g)

        box = {"shape": "plain", "fixedsize": "false", "width": "0", "height": "0", "fontsize": "12"}
        red = '<FONT COLOR="%s">{}</FONT>' % RED
        amber = '<FONT COLOR="%s">{}</FONT>' % AMBER
        green = '<FONT COLOR="%s">{}</FONT>' % GREEN
        legend_rows = [[red.format("Texto vermelho = RISCO (cada um com uma frase)")],
                       [red.format(f"Moldura vermelha cheia = {SPOF_LABEL}")],
                       ["Seta vermelha = fluxo com risco"], ["Tracejado = chamada de apoio"],
                       ["Caixa rosa = fora da stack"],
                       [amber.format("Texto âmbar = PREMISSA ou CONFLITO: precisa de OK")],
                       [green.format("Grupo verde tracejado = PROPOSTO, não existe na conta")]]
        legend_rows += [[x] for x in cfg.get("legend_extra", [])]
        def blank(i, label):
            kw = {**box, "nodeid": f"box{i}"}
            if pins:
                kw["pos"] = "%.2f,%.2f!" % tuple(pins["pos"][f"box{i}"])
            return Blank(label, **kw)

        prev = blank(0, html_box("Legenda", legend_rows, INK, "#FFFFFF", "#9AA8BC"))
        extra = [("Riscos e quanto custariam (premissas: comentário de RISK_COSTS)",
                  [[red.format(f"<B>{c}</B>"), red.format(html.escape(w)), red.format(html.escape(k))]
                   for c, w, k in cfg["risk_costs"]], RED, "#FFF1F0", RED)] + cfg.get("boxes", [])
        for i, (title, rows, color, fill, border) in enumerate(extra, 1):
            b = blank(i, html_box(title, rows, color, fill, border))
            prev >> Edge(style="invis") >> b
            prev = b
        for a, b in cfg.get("layout", []):
            if a in made and b in made:
                made[a] >> Edge(style="invis") >> made[b]
        for e in edges:
            a, b, text, risk, dashed = e[:5]
            both = len(e) > 5 and e[5]
            kw = {}
            if pins and _ekey(a, b, text) in pins["edges"]:
                # a mesma seta do molde: a mesma curva e o rótulo no mesmo lugar
                kw = dict(zip(("pos", "lp"), pins["edges"][_ekey(a, b, text)]))
                kw = {k: v for k, v in kw.items() if v}
            made[a] >> Edge(label=text, color=RED if risk else "#3B4A5E",
                            fontcolor=RED if risk else "#3B4A5E", fontsize="10",
                            style="dashed" if dashed else "solid", dir="both" if both else "forward",
                            penwidth="2" if risk else "1.2", **kw) >> made[b]
    return d, made


def _place(n, made, cfg):
    if n[0] in cfg.get("spof", set()):
        with Cluster(SPOF_LABEL, graph_attr={"bgcolor": "#F8B4B4", "pencolor": RED, "penwidth": "4",
                                             "fontcolor": RED, "fontsize": "18", "style": "rounded,bold",
                                             "margin": "24"}):
            made[n[0]] = _mk(n, cfg)
    else:
        made[n[0]] = _mk(n, cfg)


def _mk(n, cfg):
    nid, _, _, icon, _, name, detail, risk = n
    kw = {}
    if cfg.get("_pins"):
        kw["pos"] = "%.2f,%.2f!" % tuple(cfg["_pins"]["pos"][nid])
    return icon(html_label(icon, label_lines(name, detail, risk, cfg["short"][nid])), nodeid=nid, image="",
                fixedsize="false", width="0", height="0", margin="0.05", **kw)


# ---------------------------------------------------------------- draw.io (mesmas posições do PNG)
def write_drawio(cfg, made, plain):
    nodes, edges = cfg["nodes"], cfg["edges"]
    scale, pos, H = 72.0, {}, 0
    for line in plain.splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "graph":
            H = float(parts[3])
        elif parts[0] == "node":
            pos[parts[1].strip("\"")] = (float(parts[2]), float(parts[3]))
    by_id = {n[0]: n for n in nodes}
    cells, xy = [], {}
    for nid in by_id:
        x, y = pos[made[nid]._id]
        xy[nid] = (x * scale - 39, (H - y) * scale - 39)

    def text(nid):
        return [t for t, _ in label_lines(*by_id[nid][5:8], cfg["short"][nid])]

    def extent(nid):
        lines = text(nid)
        w = max(78, max(len(t) for t in lines) * 6.6)
        x, y = xy[nid]
        return (x + 39 - w / 2, y, x + 39 + w / 2, y + 84 + len(lines) * 14)

    def box(ids, pad, top):
        ext = [extent(i) for i in ids]
        return (min(e[0] for e in ext) - pad, min(e[1] for e in ext) - pad - top,
                max(e[2] for e in ext) + pad, max(e[3] for e in ext) + pad)

    def group_cell(gid, title, b, fill, stroke, dash, size, width=1):
        x0, y0, x1, y1 = b
        cells.append(
            f'<mxCell id="{gid}" value="{html.escape(title)}" style="rounded=1;arcSize=3;whiteSpace=wrap;'
            f'html=1;verticalAlign=top;align=left;spacingLeft=8;fontStyle=1;fontSize={size};fillColor={fill};'
            f'strokeColor={stroke};strokeWidth={width};dashed={dash};" vertex="1" parent="1">'
            f'<mxGeometry x="{x0:.0f}" y="{y0:.0f}" width="{x1 - x0:.0f}" height="{y1 - y0:.0f}" '
            f'as="geometry"/></mxCell>')

    parent = {g: par for g, par, _ in cfg["groups"]}

    def depth(g):
        return 0 if parent.get(g) is None else 1 + depth(parent[g])

    def members(g):
        out = [n[0] for n in nodes if n[2] == g]
        for c, par, _ in cfg["groups"]:
            if par == g:
                out += members(c)
        return out

    for gi, (g, _, (bg, pen, st, fs)) in enumerate(sorted(cfg["groups"], key=lambda x: depth(x[0]))):
        ids = members(g)
        if ids:
            group_cell(f"grp{gi}", g, box(ids, 90 - 25 * depth(g), 30), bg, pen, 1 if "dashed" in st else 0, 14)
    li = 0
    for g, _, _ in cfg["groups"]:
        for layer in LAYERS:
            ids = [n[0] for n in nodes if n[2] == g and cfg.get("layer", LAYER).get(n[0]) == layer]
            if ids:
                group_cell(f"layer{li}", layer, box(ids, 20, 24), "#FFFFFF", "#9AA8BC", 0, 12)
                li += 1
    for nid in cfg.get("spof", set()) & by_id.keys():
        group_cell(f"spof_{nid}", SPOF_LABEL, box([nid], 18, 26), "#F8B4B4", RED, 0, 15, width=4)
    for nid, n in by_id.items():
        _, _, _, _, res, name, detail, risk = n
        fill = RED if risk else _color(res)
        font = RED if risk else INK
        value = html.escape("\n".join(text(nid))).replace("\n", "&lt;br&gt;")
        if res in ("ec2", "lambda", "vpc", "cloudfront", "api_gateway", "eventbridge_scheduler",
                   "cloudwatch_logs", "budgets", "identity_and_access_management", "secrets_manager"):
            shape = f"shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.{res};"
        else:
            shape = f"shape=mxgraph.aws4.{res};"
        cells.append(
            f'<mxCell id="{nid}" value="{value}" style="sketch=0;outlineConnect=0;fontColor={font};'
            f'gradientColor=none;fillColor={fill};strokeColor={"#ffffff" if "resourceIcon" in shape else "none"};'
            f'dashed=0;verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;fontSize=11;'
            f'aspect=fixed;{shape}" vertex="1" parent="1">'
            f'<mxGeometry x="{xy[nid][0]:.0f}" y="{xy[nid][1]:.0f}" width="78" height="78" as="geometry"/>'
            f'</mxCell>')
    for i, e in enumerate(edges):
        a, b, txt, risk, dashed = e[:5]
        both = len(e) > 5 and e[5]
        color = RED if risk else "#3B4A5E"
        cells.append(
            f'<mxCell id="e{i}" value="{html.escape(txt)}" style="edgeStyle=orthogonalEdgeStyle;rounded=1;'
            f'html=1;endArrow=block;{"startArrow=block;" if both else ""}strokeColor={color};fontColor={color};'
            f'fontSize=10;strokeWidth={2 if risk else 1};dashed={1 if dashed else 0};" edge="1" parent="1" '
            f'source="{a}" target="{b}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    # título e quadros de texto (legenda, riscos, preço, conta da janela, premissas) à direita
    lx = max(p[0] for p in xy.values()) + 300
    cells.append(
        f'<mxCell id="title" value="{html.escape(cfg["title"])}" style="text;html=1;fontSize=24;fontStyle=1;'
        f'align=left;" vertex="1" parent="1"><mxGeometry x="0" y="-120" width="1800" height="40" as="geometry"/>'
        f'</mxCell>')
    y = 20
    legend = ("Legenda", ["Vermelho = RISCO (uma frase cada)", f"Moldura vermelha cheia = {SPOF_LABEL}",
                          "Seta vermelha = fluxo com risco", "Tracejado = chamada de apoio",
                          "Caixa rosa = fora da stack", "Âmbar = PREMISSA ou CONFLITO (precisa de OK)",
                          "Verde tracejado = PROPOSTO (não existe na conta)", *cfg.get("legend_extra", [])],
              INK, "#FFFFFF", "#5A6B86")
    risks_box = ("Riscos e quanto custariam", [f"{c} · {w}: {k}" for c, w, k in cfg["risk_costs"]],
                 RED, "#FFF1F0", RED)
    others = [(t, [" | ".join(_strip(c) for c in r) for r in rows], color, fill, border)
              for t, rows, color, fill, border in cfg.get("boxes", [])]
    for bi, (t, rows, color, fill, border) in enumerate([legend, risks_box, *others]):
        body = "&lt;br&gt;".join(html.escape(html.escape(_strip(r))) for r in rows)
        h = 40 + 18 * len(rows)
        cells.append(
            f'<mxCell id="box{bi}" value="&lt;b&gt;{html.escape(html.escape(t))}&lt;/b&gt;&lt;br&gt;{body}" '
            f'style="rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=top;spacingLeft=8;'
            f'fillColor={fill};fontColor={color};strokeColor={border};" vertex="1" parent="1">'
            f'<mxGeometry x="{lx:.0f}" y="{y}" width="760" height="{h}" as="geometry"/></mxCell>')
        y += h + 20
    doc = ('<mxfile host="diagram.py"><diagram id="novapay" name="NovaPay"><mxGraphModel dx="1600" dy="1000" '
           'grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="0" '
           'pageScale="1" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
           + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")
    pretty = xml.dom.minidom.parseString(doc).toprettyxml(indent="  ")
    with open(f"{cfg['out']}.drawio", "w", encoding="utf-8") as f:
        f.write(pretty)


def _strip(s):
    """tira as marcas HTML usadas no PNG (<B>, <FONT>) para o texto do draw.io."""
    import re
    return html.unescape(re.sub(r"<[^>]+>", "", s))


def _color(res):
    if res in ("cloudfront", "api_gateway", "vpc"):
        return "#8C4FFF"
    if res in ("lambda", "ec2", "volume"):
        return "#ED7100"
    if res in ("table",):
        return "#C925D1"
    if res in ("bucket", "budgets"):
        return "#7AA116"
    if res in ("identity_and_access_management", "secrets_manager", "security_group"):
        return "#DD344C"
    if res in ("mobile_client",):
        return "#232F3D"
    return "#E7157B"
