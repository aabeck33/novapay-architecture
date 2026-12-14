"""NovaPay: diagrama de arquitetura como código.

Rode a partir da raiz do repo:
    ~/.venvs/diagrams/bin/python architecture/diagram.py            # tudo
    ~/.venvs/diagrams/bin/python architecture/diagram.py --upto 7   # só os 7 primeiros achados

Gera, a partir da MESMA lista de nós e arestas:
  - architecture/novapay.png    (biblioteca `diagrams`, ícones AWS reais)
  - architecture/novapay.drawio (XML do draw.io, formas mxgraph.aws4.*, mesmas posições do PNG)

Regra: cada caixa veio de algo visto na conta (somente leitura). SOURCES diz onde.
Descoberta feita em 2026-12-14, conta 890364039232, us-east-1, como user/novapay-agent.
Atualizado em 2026-12-14: riscos R1-R3 do security-architect, R4 (servidor antigo cai) e A1 adicional,
com custo na legenda; rótulos em tabela HTML (o texto cabe nos quadros) e todas as setas no layout.
"""
import html
import os
import textwrap
import sys
import xml.dom.minidom

from diagrams import Cluster, Diagram, Edge, getdiagram
from diagrams.aws.compute import EC2, Lambda
from diagrams.aws.cost import Budgets
from diagrams.aws.database import DynamodbTable
from diagrams.aws.general import GenericFirewall, MobileClient
from diagrams.aws.integration import EventbridgeCustomEventBusResource, EventbridgeScheduler
from diagrams.aws.management import CloudwatchAlarm, CloudwatchLogs, SystemsManagerParameterStore
from diagrams.aws.network import VPC, APIGateway, CloudFront
from diagrams.aws.security import IAM, SecretsManager
from diagrams.aws.storage import ElasticBlockStoreEBSVolume, SimpleStorageServiceS3Bucket
from diagrams.generic.blank import Blank

OUT = "architecture/novapay"
RED = "#D0021B"
INK = "#232F3E"
ICON_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(sys.modules["diagrams"].__file__)))

# Grupos (clusters). None = fora de qualquer grupo (o cliente).
STACK = "Stack novapay (CloudFormation, managed-by=platform)"
TAGGED = "Fora da stack (achado pela tag)"
UNTAGGED = "Fora da stack e SEM tag (achado pelo nome)"
# Caixas que sozinhas param a NovaPay: desenhadas dentro de uma moldura vermelha cheia.
SPOF = {"legacy"}
SPOF_LABEL = "SINGLE POINT OF FAILURE"

# Camadas dentro da stack, para o desenho ler da esquerda para a direita como um pagamento anda.
ENTRADA = "1 · Entrada: site e API"
APP = "2 · Aplicação"
DADOS = "3 · Dados"
OPER = "4 · Operação, controle e plataforma"
LAYER = {
    "cdn": ENTRADA, "web": ENTRADA, "apigw": ENTRADA,
    "api": APP, "robot": APP, "status_sched": APP, "status_fn": APP, "bus": APP,
    "payments": DADOS, "ledger": DADOS, "refunds": DADOS, "payouts": DADOS, "receipts": DADOS, "backups": DADOS,
    "logs": OPER, "alarms": OPER, "wake": OPER, "vpc": OPER, "platform": OPER, "budget": OPER,
    "identity": OPER, "secret": OPER,
}
# Ligações invisíveis só para o layout: arrumam cada camada em linhas curtas em vez de uma coluna sem fim.
LAYOUT = [
    ("api", "bus"), ("status_fn", "backups"), ("legacy", "ssm"),
    ("secret", "identity"), ("identity", "budget"), ("budget", "platform"),
    ("vpc", "logs"), ("wake", "alarms"),
    ("payments", "payouts"), ("ledger", "refunds"), ("receipts", "backups"),  # dados em 2 colunas
]
WRAP = 30  # caracteres por linha de rótulo: assim o texto cabe dentro dos quadros

# Riscos com código: R1-R3 = achados do security-architect em 2026-12-14, conferidos aqui (somente leitura);
# A1 = adicional, achado ao desenhar. Riscos sem código = descoberta anterior deste diagrama.
CODES = ("R1", "R2", "R3", "R4", "A1")
# PREMISSAS dos custos (tudo em centavos inteiros; dados lidos em 2026-12-14):
# - Repasses: GET /api/payouts -> 1 repasse/noite em dobro desde 02/12; valores reais de 03 a 13/12 vão de
#   15.119 a 46.909 centavos; 07 a 13/12 somam 223.071 = US$ 2.230,71 (bate com /api/status);
#   média 223.071/7 = 31.867 centavos/dia; x 30,4167 dias = ~969.300 centavos/mês. next_payout hoje = 26.180.
# - R2: código run_payout paga o líquido do dia inteiro a cada POST /api/payouts/run; o stage $default
#   não tem throttling próprio. O dinheiro vai para a conta fixa do lojista (Chase ****6789): é um
#   pagamento a mais que a NovaPay precisa cobrar de volta, não um desvio para outra conta.
# - R1: público 1.528 s/dia (CloudTrail Start/Stop, ver PRICES.md). Se alguém manter a CPU acima de 8%,
#   o alarme idle-stop (CPU máx < 8% por 6x5 min) nunca desliga: 730 h x (US$ 0,0084 t4g.micro +
#   US$ 0,005 IPv4) = US$ 9,78/mês (SKUs 6U8TKDT6A9WNJNP5 e 4GQUNXTFWVSGPUZK).
# - R3: sem aviso, o erro de dobro dura até alguém olhar /status: ~US$ 318,67/dia. Snapshot custaria
#   no máximo 8 GB x US$ 0,05 = US$ 0,40/mês (SKU 7U7TWP44UP36AT3R).
# - R4 (pedido do coordenador): run_payout soma só os pagamentos cuja data de Chicago é a de HOJE; uma
#   noite sem repasse NÃO entra no líquido do dia seguinte e nenhum código paga um dia passado: o valor
#   fica devido ao lojista até alguém pagar à mão. O único chamador de POST /api/payouts/run é payouts.py
#   nos 2 crons do servidor (0 18 * * *); cron não roda o que perdeu. O evento de treino "fire payout" da
#   ferramenta chama run_payout direto, só o humano o digita, e ele gera 2 repasses.
#   Sem ASG (tag aws:autoscaling ausente; DescribeAutoScalingGroups negado), sem launch template, sem
#   AMI própria, sem outra instância, 1 AZ (us-east-1a). AutoRecovery=default só cobre falha de hardware
#   com a máquina ligada (~26 min/dia). novapay-legacy-status-check: AlarmActions/OKActions vazias,
#   TreatMissingData notBreaching (desligado = OK). O despertador tem 185 retries em 24 h e nenhuma DLQ.
#   /status não olha o "at" do heartbeat nem noites sem repasse (só dobro ou 7 dias sem nada).
#   Disco: máx. diário 94 -> 93% de 09 a 14/12 (estável); o cron de debug cresce o log enquanto o servidor
#   está ligado; segundo /status, com o disco cheio o job de repasse para. Recriar: AMI pública AL2023 +
#   legacy/user-data.sh no pacote da novapay-platform; SG e instance profile ainda existem; boot de 60 a 90 s
#   (SKILL novapay-cli). Sem IaC do time (o servidor só é criado pelo custom resource da stack). Estimativa
#   de 1 a 4 h de trabalho manual, depois que alguém perceber; como ninguém é avisado, ~1 dia útil até
#   percebê-lo (estimativa, sem medição). O user data recria os 2 crons (o dobro do R2 volta).
#   Backup de 44 dias pesa pouco aqui: os repasses ficam no DynamoDB; backup.sh lê
#   /var/lib/novapay-payouts-db e envia para s3://novapay-backups-old, que não existe (NoSuchBucket).
# - A1: GET /api/payments -> 33 de 200 com 1 centavo a menos (16,5%); ~73 pagamentos/dia (PRICES.md)
#   x 30,4167 x 0,165 = ~366 centavos/mês.
RISK_COSTS = [
    ("R1", "Servidor público 26 min/dia: SSH e 8081 abertos",
     "invasão leva ao token (R2); máquina ocupada não desliga: até US$ 9,78/mês (730 h)"),
    ("R2", "Token vazado + rota sem auth + sem idempotência",
     "cada chamada = 1 repasse extra de US$ 151,19 a US$ 469,09 (hoje US$ 261,80)"),
    ("R3", "Ninguém é avisado, sem trilha, disco sem cópia",
     "erro dura sem ser visto: dobro = ~US$ 318,67/dia, ~US$ 9.693/mês"),
    ("R4", "Servidor cai ou não sobe às 17:55",
     "cada noite sem repasse = US$ 151,19 a 469,09 (média ~US$ 318,67) devidos ao lojista; não volta sozinho"),
    ("A1", "ADICIONAL: int(price*100) perde 1 centavo",
     "33 de 200 pagamentos: ~US$ 3,66/mês a menos para o lojista"),
]


def risks(risk):
    return () if not risk else (risk,) if isinstance(risk, str) else tuple(risk)

# ----------------------------------------------------------------------------------------------
# NÓS: (id, passo da descoberta, grupo, ícone diagrams, ícone draw.io, nome simples, detalhe, risco)
# risco = None ou uma frase curta -> caixa em vermelho.
# ----------------------------------------------------------------------------------------------
NODES = [
    ("cliente", 1, None, MobileClient, "mobile_client",
     "Celular do cliente", "compra um café em /pay", None),
    ("cdn", 2, STACK, CloudFront, "cloudfront",
     "Site e CDN", "CloudFront E2YB5ID3OIR5GS\n+ função novapay-rewrite", None),
    ("web", 3, STACK, SimpleStorageServiceS3Bucket, "bucket",
     "Páginas do site", "S3 novapay-web-890364039232", None),
    ("apigw", 4, STACK, APIGateway, "api_gateway",
     "Porta da API", "HTTP API bz90swxuzg\nANY /api/{proxy+}, auth NONE",
     ("R2 · Rota sem autenticação", "R3 · Sem access log")),
    ("api", 5, STACK, Lambda, "lambda",
     "Cérebro dos pagamentos", "Lambda novapay-api\n(payments, refunds, payouts, status)",
     ("R2 · Só confere x-legacy-token", "A1 · Perde centavo (float)")),
    ("payments", 6, STACK, DynamodbTable, "table",
     "Tabela de pagamentos", "DynamoDB novapay-payments (566 itens)",
     "sem backup contínuo (PITR) nem proteção contra exclusão"),
    ("ledger", 7, STACK, DynamodbTable, "table",
     "Livro-razão", "DynamoDB novapay-ledger (376 itens)",
     "sem backup contínuo (PITR) nem proteção contra exclusão"),
    ("refunds", 8, STACK, DynamodbTable, "table",
     "Tabela de estornos", "DynamoDB novapay-refunds (4 itens)",
     "sem backup contínuo (PITR) nem proteção contra exclusão"),
    ("payouts", 9, STACK, DynamodbTable, "table",
     "Tabela de repasses ao lojista", "DynamoDB novapay-payouts (24 itens)",
     ("R2 · Repasse sem idempotência", "sem PITR; repasses em dobro gravados")),
    ("receipts", 10, STACK, SimpleStorageServiceS3Bucket, "bucket",
     "Recibos dos clientes", "S3 novapay-receipts-890364039232",
     "público: qualquer um com o link lê o recibo"),
    ("bus", 11, STACK, EventbridgeCustomEventBusResource, "eventbridge_custom_event_bus",
     "Barramento de eventos", "EventBridge novapay\n0 regras: ninguém escuta", None),
    ("logs", 12, STACK, CloudwatchLogs, "cloudwatch_logs",
     "Logs das Lambdas", "3 log groups /aws/lambda/novapay-*\n(novapay-api sem retenção)", None),
    ("robot", 13, STACK, EventbridgeScheduler, "eventbridge_scheduler",
     "Robô de tráfego", "Scheduler novapay-traffic-robot\nrate(20 minutes)", None),
    ("status_sched", 14, STACK, EventbridgeScheduler, "eventbridge_scheduler",
     "Relógio da página de status", "Scheduler novapay-status-checks\nrate(5 minutes)", None),
    ("status_fn", 15, STACK, Lambda, "lambda",
     "Checagens da página /status", "Lambda novapay-status", None),
    ("legacy", 16, TAGGED, EC2, "ec2",
     "Servidor antigo de repasses", "EC2 i-05bff278c47705165 t4g.micro\nus-east-1a, managed-by=hand",
     ("R4 · Cai = repasse não sai", "R1 · Admin e root expostos (a confirmar)", "R2 · Token em texto aberto",
      "servidor único em 1 AZ, feito à mão; 2 crons pagam em dobro")),
    ("legacy_sg", 17, TAGGED, GenericFirewall, "security_group",
     "Firewall do servidor antigo", "SG novapay-legacy-sg (sg-054a438d892546d5d)",
     ("R1 · SSH e 8081 para internet",)),
    ("legacy_vol", 18, TAGGED, ElasticBlockStoreEBSVolume, "volume",
     "Disco do servidor antigo", "EBS vol-08bcfc332922a2cb9, 8 GiB gp3",
     ("R4 · Disco cheio trava repasse", "R3 · Sem criptografia nem snapshot", "93% cheio")),
    ("wake", 19, STACK, EventbridgeScheduler, "eventbridge_scheduler",
     "Despertador do servidor antigo", "Scheduler novapay-wake-legacy\n17:55 America/Chicago", None),
    ("alarms", 20, STACK, CloudwatchAlarm, "alarm",
     "Alarmes", "8 alarmes CloudWatch novapay-*",
     ("R3 · Alarmes não avisam ninguém", "R3 · Sem CloudTrail na conta", "nenhum alarme na API")),
    ("backups", 21, STACK, SimpleStorageServiceS3Bucket, "bucket",
     "Cofre de backups", "S3 novapay-backups-890364039232",
     ("R3 · Último backup há 44 dias",)),
    ("vpc", 22, STACK, VPC, "vpc",
     "Rede da NovaPay", "VPC novapay-vpc 10.42.0.0/16\n2 subnets (1a, 1b) + IGW + rotas",
     ("R1 · IP público automático", "R3 · Sem VPC flow logs")),
    ("ssm", 23, UNTAGGED, SystemsManagerParameterStore, "parameter_store",
     "Parâmetros SSM", "/novapay/legacy/heartbeat\n/novapay/module",
     "fora da stack e sem tag: sem dono declarado"),
    ("platform", 24, STACK, Lambda, "lambda",
     "Ferramenta novapay (plataforma)", "Lambda novapay-platform\n(só leitura para agentes)", None),
    ("budget", 25, STACK, Budgets, "budgets",
     "Orçamento de US$ 50", "Budget novapay-budget\n2 ações de hard stop", None),
    ("identity", 26, STACK, IAM, "identity_and_access_management",
     "Identidade do agente", "user novapay-agent\npolíticas NovaPayAgent, NovaPayBoundary\nroles NovaPayStackRole-*", None),
    ("secret", 27, STACK, SecretsManager, "secrets_manager",
     "Cofre da chave do agente", "Secrets Manager novapay-agent-key\n(valor nunca lido)", None),
]

# ----------------------------------------------------------------------------------------------
# ARESTAS: (origem, destino, rótulo, risco?, tracejada?)  na direção da chamada
# ----------------------------------------------------------------------------------------------
EDGES = [
    ("cliente", "cdn", "1. abre /pay (HTTPS)", False, False),
    ("cdn", "web", "páginas: / e /assets/*", False, False),
    ("cdn", "apigw", "2. /api/*", False, False),
    ("apigw", "api", "3. chama (AWS_PROXY)", False, False),
    ("api", "payments", "4. grava o pagamento", False, False),
    ("api", "ledger", "4. lança no razão", False, False),
    ("api", "refunds", "estornos", False, False),
    ("api", "payouts", "R2: cria 1 repasse por chamada", True, False),
    ("api", "receipts", "5. gera recibo HTML", False, False),
    ("cliente", "receipts", "lê recibo por link público", True, True),
    ("api", "bus", "publica evento (EVENT_BUS)", False, True),
    ("api", "logs", "logs", False, True),
    ("robot", "api", "clientes de teste a cada 20 min", False, False),
    ("status_sched", "status_fn", "a cada 5 min", False, False),
    ("status_fn", "logs", "logs", False, True),
    ("legacy", "apigw", "18:00: 2 crons POST /api/payouts/run (x-legacy-token)\nR4 · Único caminho, sem retry", True, False),
    ("legacy_sg", "legacy", "regras de entrada", True, False),
    ("legacy", "legacy_vol", "disco raiz", True, False),
    ("wake", "legacy", "17:55 liga (ec2:StartInstances)", False, False),
    ("legacy", "alarms", "métricas CPU, disco, status", False, True),
    ("alarms", "legacy", "ocioso 30 min: desliga (ec2:stop)", False, False),
    ("status_fn", "backups", "confere backups", False, True),
    ("legacy", "backups", "deveria copiar backups (vazio)", True, True),
    ("legacy", "vpc", "roda na subnet de us-east-1a", False, True),
    ("legacy", "ssm", "batimento (heartbeat)", True, True),
    ("platform", "ssm", "grava /novapay/module", True, True),
    ("platform", "web", "publica páginas (WEB_BUCKET)", False, True),
    ("platform", "logs", "logs", False, True),
    ("status_fn", "budget", "confere gasto", False, True),
    ("budget", "legacy", "US$ 50: desliga (HardStopLegacy)", False, True),
    ("budget", "identity", "US$ 50: tira permissões (HardStopAgent)", False, True),
    ("secret", "identity", "guarda a chave de acesso", False, True),
]

# ----------------------------------------------------------------------------------------------
# SOURCES: caixa -> comando exato e o que ele mostrou (tudo somente leitura).
# ----------------------------------------------------------------------------------------------
SOURCES = {
    "cliente": "aws cloudformation describe-stacks --stack-name novapay -> Output BuyACoffee "
               "'https://d3fppn9e2v6w8g.cloudfront.net/pay'; curl GET /pay -> 200; config.js apiBase=/api",
    "cdn": "list-stack-resources -> Distribution E2YB5ID3OIR5GS, RewriteFunction novapay-rewrite; "
           "aws cloudfront get-distribution-config --id E2YB5ID3OIR5GS -> origens web (S3) e api "
           "(bz90swxuzg.execute-api), comportamento /api/* -> api, PriceClass_100, sem WAF, sem logging",
    "web": "list-stack-resources -> WebBucket novapay-web-890364039232; "
           "aws s3api list-objects-v2 -> 404.html, assets/app.js ...; origem 'web' com OAC E156X2VM10H76Q",
    "apigw": "list-stack-resources -> HttpApi bz90swxuzg; aws apigatewayv2 get-routes -> "
             "'ANY /api/{proxy+}' AuthorizationType NONE; get-integrations -> AWS_PROXY novapay-api; "
             "get-stages -> $default AccessLogSettings null, sem throttling próprio (R2, R3)",
    "api": "aws lambda list-functions -> novapay-api python3.12 256 MB 15 s; get-function-configuration -> "
           "Description 'NovaPay API (payments, refunds, payouts, status)', nomes das variáveis "
           "EVENT_BUS, RECEIPTS_BUCKET, BACKUPS_BUCKET, LEGACY_TOKEN (valores não lidos); app.js chama "
           "/payments, /refunds, /payouts, /payouts/run, /status; código (lambda get-function, lido sem "
           "imprimir segredos): POST /payouts/run só compara x-legacy-token com LEGACY_TOKEN e run_payout grava "
           "1 repasse novo por chamada (R2); create_payment faz int(price * 100) com float (A1): "
           "GET /api/payments -> 33 de 200 com 1 centavo a menos",
    "payments": "aws dynamodb describe-table novapay-payments -> PAY_PER_REQUEST, 566 itens, "
                "DeletionProtection False; describe-continuous-backups -> PITR DISABLED",
    "ledger": "aws dynamodb describe-table novapay-ledger -> PAY_PER_REQUEST, 376 itens; PITR DISABLED",
    "refunds": "aws dynamodb describe-table novapay-refunds -> PAY_PER_REQUEST, 4 itens; PITR DISABLED",
    "payouts": "aws dynamodb describe-table novapay-payouts -> 24 itens, PITR DISABLED; "
               "aws dynamodb get-item id=po_VbEEUAAd4qGI -> run_by legacy-cron, host novapay-payouts-legacy, "
               "cron_file /etc/cron.d/payouts-old; curl GET /api/payouts -> dois repasses por noite",
    "receipts": "list-stack-resources -> ReceiptsBucket; aws s3api get-bucket-policy-status -> IsPublic True; "
                "get-bucket-policy -> Allow '*' s3:GetObject receipts/*; list-objects-v2 -> 577 recibos HTML",
    "bus": "list-stack-resources -> EventBus novapay; aws events list-rules --event-bus-name novapay -> "
           "Rules []; env EVENT_BUS em novapay-api",
    "logs": "list-stack-resources -> ApiLogs, StatusLogs, PlatformLogs; aws logs describe-log-groups -> "
            "/aws/lambda/novapay-api retenção None (para sempre), as outras 14 dias",
    "robot": "aws scheduler get-schedule --name novapay-traffic-robot -> rate(20 minutes), alvo "
             "novapay-api, 'A few Bean & Bloom customers buy coffee every hour'",
    "status_sched": "aws scheduler get-schedule --name novapay-status-checks -> rate(5 minutes), alvo novapay-status",
    "status_fn": "aws lambda get-function-configuration novapay-status -> 'NovaPay status page checks "
                 "(every 5 minutes)', variáveis RECEIPTS_BUCKET, BACKUPS_BUCKET, BUDGET_NAME",
    "legacy": "Output LegacyServer i-05bff278c47705165 ('made by hand'), NÃO está em list-stack-resources; "
              "tag API -> instance managed-by=hand; aws ec2 describe-instances -> t4g.micro, stopped, "
              "us-east-1a, subnet-04128c346e411d8da; /api/status -> 2 crons "
              "(/etc/cron.d/novapay-payouts e /etc/cron.d/payouts-old), US$ 2.230,71 pagos a mais em 7 dias; "
              "legacy/user-data.sh no pacote da plataforma: LEGACY_TOKEN em /etc/novapay e POST "
              "/api/payouts/run (R2; valor nunca impresso); heartbeat root_login 0, admin_page 0 (R1 não "
              "confirmado com a máquina ligada)",
    "legacy_sg": "tag API -> security-group/sg-054a438d892546d5d managed-by=hand, fora da stack; "
                 "aws ec2 describe-security-groups -> tcp 22 e 8081 de 0.0.0.0/0 (R1)",
    "legacy_vol": "tag API -> volume/vol-08bcfc332922a2cb9 managed-by=hand; aws ec2 describe-volumes -> "
                  "8 GiB gp3, Encrypted False; describe-snapshots -> 0 (R3); SSM heartbeat -> disk 93",
    "wake": "aws scheduler get-schedule --name novapay-wake-legacy -> cron(55 17 * * ? *) America/Chicago, "
            "alvo aws-sdk:ec2:startInstances, 'Wake the old payouts server at 17:55 for the 18:00 payouts'",
    "alarms": "aws cloudwatch describe-alarms -> 8 alarmes novapay-* (legacy cpu/disk/status/idle-stop, "
              "4 throttles DynamoDB); só novapay-legacy-idle-stop tem ação (ec2:stop); /api/status -> "
              "'No alarm on the API (novapay-api)'; AlarmActions vazias em 7 de 8, idle-stop só tem ec2:stop "
              "(CPU máx. < 8% por 6x5 min); aws cloudtrail describe-trails -> [] (R3)",
    "backups": "list-stack-resources -> BackupsBucket; aws s3api list-objects-v2 -> 0 objetos; "
               "SSM heartbeat backup_age_days 44; /api/status -> 'The backups bucket ... is empty'",
    "vpc": "list-stack-resources -> Vpc, SubnetA, SubnetB, Igw, RouteTable, DefaultRoute; "
           "aws ec2 describe-subnets -> 10.42.1.0/24 us-east-1a, 10.42.2.0/24 us-east-1b, IP público automático "
           "(R1); aws ec2 describe-flow-logs -> [] (R3)",
    "ssm": "aws ssm describe-parameters -> /novapay/legacy/heartbeat (gravado por NovaPayStackRole-legacy/"
           "i-05bff278c47705165) e /novapay/module (gravado por novapay-platform); list-tags-for-resource -> "
           "sem tags; não estão em list-stack-resources nem na tag API",
    "platform": "list-stack-resources -> PlatformFunction novapay-platform; get-function-configuration -> "
                "'The NovaPay tool's own function. Agents never change it.', variáveis WEB_BUCKET, "
                "DISTRIBUTION_ID, INSTANCE_PROFILE_ARN (nomes só); POLICY.md seção 1",
    "budget": "list-stack-resources -> Budget novapay-budget, HardStopAgent, HardStopLegacy; "
              "Output Budget 'at $50 the agent loses every right and the old server stops'; novapay status -> US$ 0,22",
    "identity": "list-stack-resources -> AgentUser novapay-agent, NovaPayAgentPolicy, NovaPayBoundary, "
                "ApiRole/LegacyRole/PlatformRole/SchedulerRole/BudgetActionRole; aws sts get-caller-identity",
    "secret": "list-stack-resources -> AgentKeySecret novapay-agent-key; aws secretsmanager list-secrets "
              "(só nome). O valor NUNCA foi lido.",
    "legenda": "legenda do desenho, não é recurso",
}

# Linha curta "fonte:" que aparece em cada caixa (o detalhe completo fica em SOURCES).
SHORT = {
    "cliente": "Output BuyACoffee da stack", "cdn": "cloudfront get-distribution-config",
    "web": "list-stack-resources + s3api list-objects-v2", "apigw": "apigatewayv2 get-routes",
    "api": "lambda get-function-configuration", "payments": "dynamodb describe-table",
    "ledger": "dynamodb describe-table", "refunds": "dynamodb describe-table",
    "payouts": "dynamodb describe-table + get-item", "receipts": "s3api get-bucket-policy(-status)",
    "bus": "events list-rules (0 regras)", "logs": "logs describe-log-groups",
    "robot": "scheduler get-schedule", "status_sched": "scheduler get-schedule",
    "status_fn": "lambda get-function-configuration", "legacy": "Output LegacyServer + tag managed-by=hand",
    "legacy_sg": "ec2 describe-security-groups + tag", "legacy_vol": "ec2 describe-volumes + tag",
    "wake": "scheduler get-schedule", "alarms": "cloudwatch describe-alarms",
    "backups": "s3api list-objects-v2 (0 objetos)", "vpc": "list-stack-resources + describe-subnets",
    "ssm": "ssm describe-parameters (sem tag)", "platform": "list-stack-resources",
    "budget": "list-stack-resources + Output Budget", "identity": "list-stack-resources + sts",
    "secret": "secretsmanager list-secrets (só o nome)",
}

# Cada ARN com tag project=novapay (aws resourcegroupstaggingapi get-resources) -> caixa onde aparece.
TAGGED_ARNS = {
    "arn:aws:apigateway:us-east-1::/apis/bz90swxuzg": "apigw",
    "arn:aws:apigateway:us-east-1::/apis/bz90swxuzg/stages/$default": "apigw",
    "arn:aws:cloudfront::890364039232:distribution/E2YB5ID3OIR5GS": "cdn",
    "arn:aws:dynamodb:us-east-1:890364039232:table/novapay-ledger": "ledger",
    "arn:aws:dynamodb:us-east-1:890364039232:table/novapay-payments": "payments",
    "arn:aws:dynamodb:us-east-1:890364039232:table/novapay-payouts": "payouts",
    "arn:aws:dynamodb:us-east-1:890364039232:table/novapay-refunds": "refunds",
    "arn:aws:ec2:us-east-1:890364039232:instance/i-05bff278c47705165": "legacy",
    "arn:aws:ec2:us-east-1:890364039232:internet-gateway/igw-00eeaecd28e7fd514": "vpc",
    "arn:aws:ec2:us-east-1:890364039232:route-table/rtb-03c3545679f070430": "vpc",
    "arn:aws:ec2:us-east-1:890364039232:security-group/sg-054a438d892546d5d": "legacy_sg",
    "arn:aws:ec2:us-east-1:890364039232:subnet/subnet-04128c346e411d8da": "vpc",
    "arn:aws:ec2:us-east-1:890364039232:subnet/subnet-06900f235d4ba9cf0": "vpc",
    "arn:aws:ec2:us-east-1:890364039232:volume/vol-08bcfc332922a2cb9": "legacy_vol",
    "arn:aws:ec2:us-east-1:890364039232:vpc/vpc-0d937e4bb05de4095": "vpc",
    "arn:aws:events:us-east-1:890364039232:event-bus/novapay": "bus",
    "arn:aws:lambda:us-east-1:890364039232:function:novapay-api": "api",
    "arn:aws:lambda:us-east-1:890364039232:function:novapay-platform": "platform",
    "arn:aws:lambda:us-east-1:890364039232:function:novapay-status": "status_fn",
    "arn:aws:logs:us-east-1:890364039232:log-group:/aws/lambda/novapay-api": "logs",
    "arn:aws:logs:us-east-1:890364039232:log-group:/aws/lambda/novapay-platform": "logs",
    "arn:aws:logs:us-east-1:890364039232:log-group:/aws/lambda/novapay-status": "logs",
    "arn:aws:s3:::novapay-backups-890364039232": "backups",
    "arn:aws:s3:::novapay-receipts-890364039232": "receipts",
    "arn:aws:s3:::novapay-web-890364039232": "web",
    "arn:aws:secretsmanager:us-east-1:890364039232:secret:novapay-agent-key-nmzNNo": "secret",
}


def label_lines(name, detail, risk, src_key):
    """(linha, é risco?) já quebradas em WRAP caracteres."""
    lines = [(name, False), *((d, False) for d in detail.split("\n")), (f"fonte: {SHORT[src_key]}", False)]
    for r in risks(risk):
        lines.append((r if r[:2] in CODES else f"RISCO: {r}", True))
    return [(w, red) for line, red in lines for w in textwrap.wrap(line, WRAP, break_on_hyphens=False)]


def label(name, detail, risk, src_key):
    return "\n".join(t for t, _ in label_lines(name, detail, risk, src_key))


def html_label(icon, lines):
    """Ícone + texto numa tabela HTML do graphviz: a caixa cresce com o texto, então o texto nunca
    vaza do quadro (o rótulo simples do `diagrams` tem largura fixa de 1,4 pol e transbordava)."""
    img = os.path.join(ICON_ROOT, icon._icon_dir, icon._icon)
    rows = "<BR/>".join(f'<FONT COLOR="{RED if red else INK}">{html.escape(t)}</FONT>' for t, red in lines)
    return (f'<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="2">'
            f'<TR><TD FIXEDSIZE="TRUE" WIDTH="64" HEIGHT="64"><IMG SRC="{img}" SCALE="TRUE"/></TD></TR>'
            f'<TR><TD>{rows}</TD></TR></TABLE>>')


def html_box(title, rows, color, fill, border):
    """Legenda e tabela de custos como um único nó HTML que se ajusta ao texto."""
    cell = '<TD ALIGN="LEFT">{}</TD>'
    body = "".join("<TR>" + "".join(cell.format(c) for c in r) + "</TR>" for r in rows)
    span = max(len(r) for r in rows)
    return (f'<<TABLE BORDER="1" COLOR="{border}" BGCOLOR="{fill}" CELLBORDER="0" CELLSPACING="0" '
            f'CELLPADDING="5"><TR><TD COLSPAN="{span}" ALIGN="LEFT"><FONT COLOR="{color}" POINT-SIZE="14">'
            f'<B>{html.escape(title)}</B></FONT></TD></TR>{body}</TABLE>>')


def check(nodes, edges):
    ids = {n[0] for n in nodes}
    missing = [n[0] for n in NODES if n[0] not in SOURCES]
    assert not missing, f"caixas sem SOURCES: {missing}"
    assert all(n[0] in SHORT for n in NODES), "caixa sem fonte curta"
    bad = [a for a, n in TAGGED_ARNS.items() if n not in {x[0] for x in NODES}]
    assert not bad, f"ARNs apontando para caixa inexistente: {bad}"
    for a, b, *_ in edges:
        assert a in ids and b in ids, (a, b)


def main(upto):
    nodes = [n for n in NODES if n[1] <= upto]
    ids = {n[0] for n in nodes}
    edges = [e for e in EDGES if e[0] in ids and e[1] in ids]
    check(nodes, edges)

    graph_attr = {"fontsize": "22", "pad": "1.0", "nodesep": "0.7", "ranksep": "1.4", "splines": "spline",
                  "newrank": "true"}
    node_attr = {"fontsize": "11"}
    title = "NovaPay: como um pagamento anda pela AWS (us-east-1, descoberto somente leitura, 2026-12-14)"
    made = {}
    with Diagram(title, filename=OUT, show=False, direction="LR", outformat="png",
                 graph_attr=graph_attr, node_attr=node_attr):
        for n in nodes:
            if n[2] is None:
                made[n[0]] = _mk(n)
        for grp in (STACK, TAGGED, UNTAGGED):
            members = [n for n in nodes if n[2] == grp]
            if not members:
                continue
            outside = grp != STACK
            with Cluster(grp, graph_attr={"bgcolor": "#FFF1F0" if outside else "#EAF3FB", "fontsize": "18",
                                          "pencolor": RED if outside else "#5A6B86", "margin": "30",
                                          "style": "rounded,dashed" if outside else "rounded"}):
                for layer in (ENTRADA, APP, DADOS, OPER, None):
                    inner = [n for n in members if LAYER.get(n[0]) == layer]
                    if not inner:
                        continue
                    if layer is None:
                        for n in inner:
                            _place(n, made)
                        continue
                    with Cluster(layer, graph_attr={"bgcolor": "#FFFFFF", "pencolor": "#9AA8BC",
                                                    "fontsize": "15", "margin": "24", "style": "rounded"}):
                        for n in inner:
                            _place(n, made)
        box = {"shape": "plain", "fixedsize": "false", "width": "0", "height": "0", "fontsize": "12"}
        red = '<FONT COLOR="%s">{}</FONT>' % RED
        legend = Blank(html_box("Legenda", [
            [red.format("Texto vermelho = RISCO (cada um com uma frase)")],
            [red.format(f"Moldura vermelha cheia = {SPOF_LABEL}")],
            ["Seta vermelha = fluxo com risco"], ["Tracejado = chamada de apoio"],
            ["Caixa rosa = fora da stack"]], INK, "#FFFFFF", "#9AA8BC"), **box)
        costs = Blank(html_box(
            "Riscos e quanto custariam (premissas: comentário acima de RISK_COSTS)",
            [[red.format(f"<B>{c}</B>"), red.format(html.escape(w)), red.format(html.escape(k))]
             for c, w, k in RISK_COSTS], RED, "#FFF1F0", RED), **box)
        legend >> Edge(style="invis") >> costs
        for a, b in LAYOUT:
            if a in made and b in made:
                made[a] >> Edge(style="invis") >> made[b]
        for a, b, text, risk, dashed in edges:
            # toda seta, inclusive as de apoio, entra no layout: assim o graphviz põe cada caixa perto de quem
            # ela chama e as setas tracejadas deixam de dar voltas pelo desenho inteiro
            made[a] >> Edge(label=text, color=RED if risk else "#3B4A5E",
                            fontcolor=RED if risk else "#3B4A5E", fontsize="10",
                            style="dashed" if dashed else "solid",
                            penwidth="2" if risk else "1.2") >> made[b]
        plain = getdiagram().dot.pipe(format="plain", quiet=True).decode()

    write_drawio(nodes, edges, made, plain)
    print(f"ok: {len(nodes)} caixas, {len(edges)} setas -> {OUT}.png e {OUT}.drawio")


def _place(n, made):
    if n[0] in SPOF:
        with Cluster(SPOF_LABEL, graph_attr={"bgcolor": "#F8B4B4", "pencolor": RED, "penwidth": "4",
                                             "fontcolor": RED, "fontsize": "18", "style": "rounded,bold",
                                             "margin": "24"}):
            made[n[0]] = _mk(n)
    else:
        made[n[0]] = _mk(n)


def _mk(n):
    nid, _, _, icon, _, name, detail, risk = n
    # sem image/fixedsize: o ícone vai dentro do rótulo HTML e a caixa se mede pelo texto
    return icon(html_label(icon, label_lines(name, detail, risk, nid)), image="", fixedsize="false",
                width="0", height="0", margin="0.05")


# ---------------------------------------------------------------- draw.io (mesmas posições do PNG)
def write_drawio(nodes, edges, made, plain):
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
    for nid, n in by_id.items():
        x, y = pos[made[nid]._id]
        xy[nid] = (x * scale - 39, (H - y) * scale - 39)
    # caixas de grupo: em volta do ícone E do rótulo de cada membro (assim nada fica para fora)
    def extent(nid):
        lines = label(*by_id[nid][5:8], nid).split("\n")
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

    for gi, grp in enumerate((STACK, TAGGED, UNTAGGED)):
        ids = [n[0] for n in nodes if n[2] == grp]
        if not ids:
            continue
        outside = grp != STACK
        group_cell(f"grp{gi}", grp, box(ids, 60, 30), "#FFF1F0" if outside else "#EAF3FB",
                   RED if outside else "#5A6B86", 1 if outside else 0, 14)
    for li, layer in enumerate((ENTRADA, APP, DADOS, OPER)):
        ids = [n[0] for n in nodes if LAYER.get(n[0]) == layer]
        if ids:
            group_cell(f"layer{li}", layer, box(ids, 20, 24), "#FFFFFF", "#9AA8BC", 0, 12)
    for nid in SPOF & by_id.keys():
        group_cell(f"spof_{nid}", SPOF_LABEL, box([nid], 18, 26), "#F8B4B4", RED, 0, 15, width=4)
    for nid, n in by_id.items():
        _, _, _, _, res, name, detail, risk = n
        fill = RED if risk else _color(res)
        font = RED if risk else "#232F3E"
        value = html.escape(label(name, detail, risk, nid)).replace("\n", "&lt;br&gt;")
        shape = (f"shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.{res};" if res not in
                 ("table", "bucket", "volume", "security_group", "mobile_client", "ec2", "lambda",
                  "parameter_store", "alarm", "vpc", "eventbridge_custom_event_bus")
                 else f"shape=mxgraph.aws4.{res};")
        if res in ("ec2", "lambda", "vpc"):
            shape = f"shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.{res};"
        cells.append(
            f'<mxCell id="{nid}" value="{value}" style="sketch=0;outlineConnect=0;fontColor={font};'
            f'gradientColor=none;fillColor={fill};strokeColor={"#ffffff" if "resourceIcon" in shape else "none"};'
            f'dashed=0;verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;fontSize=11;'
            f'aspect=fixed;{shape}" vertex="1" parent="1">'
            f'<mxGeometry x="{xy[nid][0]:.0f}" y="{xy[nid][1]:.0f}" width="78" height="78" as="geometry"/>'
            f'</mxCell>')
    for i, (a, b, text, risk, dashed) in enumerate(edges):
        color = RED if risk else "#3B4A5E"
        cells.append(
            f'<mxCell id="e{i}" value="{html.escape(text)}" style="edgeStyle=orthogonalEdgeStyle;rounded=1;'
            f'html=1;endArrow=block;strokeColor={color};fontColor={color};fontSize=10;'
            f'strokeWidth={2 if risk else 1};dashed={1 if dashed else 0};" edge="1" parent="1" '
            f'source="{a}" target="{b}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    lx = max(p[0] for p in xy.values()) + 260
    cells.append(
        f'<mxCell id="legend" value="&lt;b&gt;Legenda&lt;/b&gt;&lt;br&gt;&lt;font color=&quot;{RED}&quot;&gt;'
        f'Vermelho = RISCO (uma frase cada)&lt;/font&gt;&lt;br&gt;'
        f'&lt;font color=&quot;{RED}&quot;&gt;Moldura vermelha cheia = {SPOF_LABEL}&lt;/font&gt;&lt;br&gt;Seta vermelha = fluxo com risco&lt;br&gt;'
        f'Tracejado = chamada de apoio&lt;br&gt;Caixa rosa = fora da stack" style="rounded=0;whiteSpace=wrap;'
        f'html=1;align=left;spacingLeft=8;fillColor=#ffffff;strokeColor=#5A6B86;" vertex="1" parent="1">'
        f'<mxGeometry x="{lx:.0f}" y="20" width="280" height="130" as="geometry"/></mxCell>')
    costs = "&lt;br&gt;".join(html.escape(html.escape(f"{c} · {w}: {k}")) for c, w, k in RISK_COSTS)
    cells.append(
        f'<mxCell id="riskcosts" value="&lt;b&gt;Riscos e quanto custariam&lt;/b&gt;&lt;br&gt;{costs}" '
        f'style="rounded=0;whiteSpace=wrap;html=1;align=left;spacingLeft=8;fillColor=#FFF1F0;fontColor={RED};'
        f'strokeColor={RED};" vertex="1" parent="1">'
        f'<mxGeometry x="{lx:.0f}" y="170" width="560" height="150" as="geometry"/></mxCell>')
    doc = ('<mxfile host="diagram.py"><diagram id="novapay" name="NovaPay"><mxGraphModel dx="1600" dy="1000" '
           'grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="0" '
           'pageScale="1" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
           + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")
    pretty = xml.dom.minidom.parseString(doc).toprettyxml(indent="  ")
    with open(f"{OUT}.drawio", "w", encoding="utf-8") as f:
        f.write(pretty)


def _color(res):
    if res in ("cloudfront", "api_gateway", "vpc"):
        return "#8C4FFF"
    if res in ("lambda", "ec2", "volume"):
        return "#ED7100"
    if res in ("table",):
        return "#C925D1"
    if res in ("bucket",):
        return "#7AA116"
    if res in ("eventbridge_custom_event_bus", "eventbridge_scheduler"):
        return "#E7157B"
    if res in ("identity_and_access_management", "secrets_manager", "security_group"):
        return "#DD344C"
    if res in ("budgets",):
        return "#7AA116"
    if res in ("mobile_client",):
        return "#232F3D"
    return "#E7157B"


if __name__ == "__main__":
    upto = int(sys.argv[sys.argv.index("--upto") + 1]) if "--upto" in sys.argv else 10 ** 6
    main(upto)
