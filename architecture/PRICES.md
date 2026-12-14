# Quanto custa a NovaPay hoje

- **Data:** 2026-12-14 · **Região:** us-east-1 (US East, N. Virginia) · **Conta:** 890364039232
- **Preço:** preço público cheio da tabela oficial da AWS (`aws pricing get-products`, us-east-1). **Sem desconto
  de free tier em nenhuma linha.** Quando a própria tabela traz uma primeira faixa de US$ 0 (DynamoDB armazenamento,
  CloudFront Functions, Scheduler, Budgets com ações), usamos o preço da faixa paga.
- **Mês = 730 horas = 30,4167 dias.**
- **Janela de medição:** CloudWatch de 2026-11-14 00:00 a 2026-12-14 18:13 UTC (30 dias). A stack `novapay` só existe
  desde **2026-12-09 12:14 UTC**, então há dados de pouco mais de 5 dias.
  - Uso que se repete todo dia (robô de tráfego, checagens a cada 5 min, servidor antigo, logs): **média dos 4 dias
    completos (10 a 13/12) x 30,4167 dias**.
  - Uso esporádico (cliques de pessoas no site, carga inicial, ferramenta `novapay`): **total medido nos 30 dias**,
    usado como se fosse o mês.
- **Peças:** as 27 caixas de `NODES` em `architecture/diagram.py` menos `cliente` (não é recurso) = **26 linhas**.
- **Contas feitas com números decimais exatos** (sem ponto flutuante); valores por linha com 6 casas, total em centavos.
- **Tráfego de hoje:** ~81 chamadas por dia à API (72 do robô de tráfego + poucas pessoas), ~73 pagamentos por dia.

## A tabela (do mais caro para o mais barato)

| Peça | Preço unitário | Quanto usamos | Conta | US$/mês | Fonte do preço |
|---|---|---|---|---|---|
| Orçamento de US$ 50 (Budget `novapay-budget`, 2 ações de hard stop) | US$ 0,10 por dia de orçamento com ações | 1 orçamento com ações (`describe-budget-actions-for-account`: APPLY_IAM_POLICY e RUN_SSM_DOCUMENTS), ligado o mês todo | 0,10 x 1 x 30,4167 dias | **3,041667** | AWSBudgets, usagetype `ActionEnabledBudgetsUsage`, SKU H8ZKA3NDUDG5HWHM (faixa paga; a tabela dá 62 dias de orçamento grátis por mês, não descontados) |
| Alarmes (8 alarmes CloudWatch `novapay-*`) | US$ 0,10 por alarme-mês (resolução padrão) | 8 alarmes, todos de 1 métrica, período 300 s | 0,10 x 8 | **0,800000** | AmazonCloudWatch, regionCode us-east-1, usagetype `CW:AlarmMonitorUsage`, SKU EVETVUGEN3MUTMXM |
| Disco do servidor antigo (EBS `vol-08bcfc332922a2cb9`, 8 GiB gp3) | US$ 0,08 por GB-mês; IOPS e vazão só cobram acima de 3.000 IOPS / 125 MiB/s | 8 GiB, 3.000 IOPS, 125 MiB/s (o mínimo do gp3), cobrado o mês inteiro mesmo com o servidor desligado | 0,08 x 8 GB + 0 IOPS extra + 0 vazão extra | **0,640000** | AmazonEC2, `volumeApiName=gp3`, usagetype `EBS:VolumeUsage.gp3`, SKU JG3KUJMBRGHV3N8G (IOPS: SKU 7Q58NR58VQEASA4W; vazão: SKU SQUFRQX4K92S4SBB, US$ 0 por estar no mínimo) |
| Cofre da chave do agente (Secrets Manager `novapay-agent-key`) | US$ 0,40 por segredo-mês + US$ 0,05 por 10.000 chamadas | 1 segredo; 14 chamadas à API em 30 dias (CloudTrail: 1 Create, 9 Describe, 1 Get, 3 outras) | 0,40 x 1 + 0,000005 x 14 | **0,400070** | AWSSecretsManager, usagetype `USE1-AWSSecretsManager-Secrets` SKU BJ3PQ9BYGU6P632F; `USE1-AWSSecretsManagerAPIRequest` SKU 4MDZ5VNEJPMUTG9B |
| Checagens da página /status (Lambda `novapay-status`, arm64, 256 MB) | Computação US$ 0,0000133334 por GB-segundo; US$ 0,20 por milhão de chamadas; CloudWatch API US$ 0,01 por 1.000 | 288 chamadas/dia (8.760/mês); 632.009 ms/dia → 19.223,6 s/mês x 0,25 GB = 4.805,90 GB-s. Cada chamada faz 3 `GetMetricStatistics` (código da função) = 26.280/mês | 4.805,90 x 0,0000133334 = 0,064079 + 8.760 x 0,0000002 = 0,001752 + 26.280 x 0,00001 = 0,262800 | **0,328631** | AWSLambda, regionCode us-east-1, `Lambda-GB-Second-ARM` SKU 72SBSFWPMDTH8S3J (faixa 1), `Request-ARM` SKU K7BX6567RJ67A2KE; AmazonCloudWatch `CW:Requests` SKU UTXVGKBT732UDP5N |
| Servidor antigo de repasses (EC2 `i-05bff278c47705165`, t4g.micro) = horas + IPv4 público + métrica de disco + saída de dados | t4g.micro US$ 0,0084/h; IPv4 público US$ 0,005/h; métrica personalizada US$ 0,30 por métrica-mês (proporcional por hora); PutMetricData US$ 0,01 por 1.000; saída para internet US$ 0,09/GB | Liga 17:55 Chicago (23:55 UTC) e o alarme idle-stop desliga ~25,5 min depois: **1.528 s/dia** (CloudTrail Start/StopInstances, 5 dias iguais; alarme ALARM às 00:21 UTC todo dia) → 12,91 h/mês. Subnet com IP público automático = IPv4 pelas mesmas horas. Métrica `NovaPay/Legacy DiskUsedPercent` enviada em ~2 horas de relógio/dia = 60,83 h; ~6 envios/dia = 182,5/mês. NetworkOut 221 KB/dia = 0,00627 GB/mês (teto) | 0,0084 x 12,91 = 0,108446 + 0,005 x 12,91 = 0,064551 + 0,30 x 60,83/730 = 0,025000 + 182,5 x 0,00001 = 0,001825 + 0,09 x 0,00627 = 0,000564 | **0,200385** | AmazonEC2 `BoxUsage:t4g.micro` SKU 6U8TKDT6A9WNJNP5; AmazonVPC `USE1-PublicIPv4:InUseAddress` SKU 4GQUNXTFWVSGPUZK; AmazonCloudWatch `CW:MetricMonitorUsage` SKU KG586CTNGQ4VRZKZ e `CW:Requests` SKU UTXVGKBT732UDP5N; AWSDataTransfer `DataTransfer-Out-Bytes` SKU HQEH3ZWJVT46JHRG |
| Cofre de backups (S3 `novapay-backups-890364039232`) | Armazenamento US$ 0,023/GB-mês; LIST US$ 0,005 por 1.000 | 0 objetos, 0 bytes. Mas a função de status faz 1 `ListObjectsV2` nele a cada 5 min = 8.760/mês | 0 x 0,023 + 8.760 x 0,000005 | **0,043800** | AmazonS3, `TimedStorage-ByteHrs` SKU WP9ANXZGBYYSGJEA; `Requests-Tier1` SKU E9YHNFENF4XQBZR6 |
| Cérebro dos pagamentos (Lambda `novapay-api`, arm64, 256 MB) | US$ 0,0000133334 por GB-s; US$ 0,20 por milhão de chamadas | 81 chamadas/dia → 2.463,75/mês; 265.630 ms/dia → 8.079,6 s/mês x 0,25 GB = 2.019,90 GB-s | 2.019,90 x 0,0000133334 = 0,026932 + 2.463,75 x 0,0000002 = 0,000493 | **0,027425** | AWSLambda `Lambda-GB-Second-ARM` SKU 72SBSFWPMDTH8S3J; `Request-ARM` SKU K7BX6567RJ67A2KE |
| Recibos dos clientes (S3 `novapay-receipts-890364039232`) | US$ 0,023/GB-mês; PUT US$ 0,005 por 1.000; outras US$ 0,004 por 10.000 | 720.395 bytes (580 objetos hoje); +73,67 recibos novos/dia (NumberOfObjects) = 2.240,7 PUT/mês; 8.760 `GetBucketPolicyStatus`/mês da função de status | 0,000671 GB x 0,023 = 0,000015 + 2.240,7 x 0,000005 = 0,011203 + 8.760 x 0,0000004 = 0,003504 | **0,014723** | AmazonS3 `TimedStorage-ByteHrs` SKU WP9ANXZGBYYSGJEA; `Requests-Tier1` SKU E9YHNFENF4XQBZR6; `Requests-Tier2` SKU ZWQ6Q48CRJXX4FXE |
| Relógio da página de status (Scheduler `novapay-status-checks`, rate(5 minutes)) | US$ 1,00 por milhão de execuções agendadas | 12 x 24 x 30,4167 = 8.760/mês (confere com AWS/Scheduler: ~361/dia no total dos 3 agendamentos) | 8.760 x 0,000001 | **0,008760** | AWSEvents, usagetype `USE1-ScheduledInvocation`, SKU UYXR5PNB8BYSVPGV (faixa paga; a tabela dá 14 milhões grátis, não descontados) |
| Logs das Lambdas (3 log groups `/aws/lambda/novapay-*`) | Entrada US$ 0,50/GB; guarda US$ 0,03/GB-mês | Entrada (AWS/Logs IncomingBytes): api 51.850 B/dia + status 158.424 B/dia + platform 3.072 B em 30 dias = 6.398.899 B/mês = 0,005959 GB. Guardado hoje (storedBytes) 786.672 B = 0,000733 GB | 0,005959 x 0,50 = 0,002980 + 0,000733 x 0,03 = 0,000022 | **0,003002** | AmazonCloudWatch `USE1-VendedLog-Bytes` SKU GHRXAWYBWDN7X39F (logs de Lambda; mesmo preço de `USE1-DataProcessing-Bytes` SKU S8QGXX5R2BKKMDSJ); `USE1-TimedStorage-ByteHrs` SKU 6K9ADYQAHV5KX9KZ |
| Barramento de eventos (EventBridge `novapay`, 0 regras) | US$ 1,00 por milhão de eventos personalizados recebidos | A API publica 1 evento por pagamento: 74,25/dia (PutEventsEntriesCount) = 2.258,4/mês. Paga-se por evento recebido, mesmo sem ninguém escutando | 2.258,4 x 0,000001 | **0,002258** | AWSEvents, usagetype `USE1-Event-64K-Chunks`, operation PutEvents, SKU ZA92ERYNKX457AJD |
| Robô de tráfego (Scheduler `novapay-traffic-robot`, rate(20 minutes)) | US$ 1,00 por milhão de execuções agendadas | 3 x 24 x 30,4167 = 2.190/mês | 2.190 x 0,000001 | **0,002190** | AWSEvents `USE1-ScheduledInvocation` SKU UYXR5PNB8BYSVPGV |
| Tabela de pagamentos (DynamoDB `novapay-payments`, sob demanda) | Escrita US$ 0,625 por milhão; leitura US$ 0,125 por milhão; armazenamento US$ 0,25/GB-mês | 72,25 escritas/dia = 2.197,6/mês; 0,125 leitura/dia = 3,8/mês; 230.506 bytes = 0,000215 GB | 2.197,6 x 0,000000625 = 0,001374 + 3,8 x 0,000000125 = 0,0000005 + 0,000215 x 0,25 = 0,000054 | **0,001428** | AmazonDynamoDB `WriteRequestUnits` SKU FGXVD96DKJMUASY3; `ReadRequestUnits` SKU 4W4ZMC46EHE8XTTZ; `TimedStorage-ByteHrs` SKU F3E2EDSYC6ZNW7XP (faixa paga; a tabela dá 25 GB grátis, não descontados) |
| Livro-razão (DynamoDB `novapay-ledger`) | Iguais aos da linha acima | 74,25 escritas/dia = 2.258,4/mês; 0 leituras; 50.961 bytes = 0,000047 GB | 2.258,4 x 0,000000625 = 0,001412 + 0,000047 x 0,25 = 0,000012 | **0,001423** | AmazonDynamoDB SKUs FGXVD96DKJMUASY3, 4W4ZMC46EHE8XTTZ, F3E2EDSYC6ZNW7XP |
| Site e CDN (CloudFront `E2YB5ID3OIR5GS` + função `novapay-rewrite`) = requisições + saída + função | HTTPS US$ 0,01 por 10.000; saída EUA US$ 0,085/GB; saída para a origem US$ 0,02/GB; CloudFront Functions US$ 0,10 por milhão | Em 30 dias (cliques de pessoas): 150 requisições, 1.760.022 bytes saindo = 0,001639 GB, 817 bytes para a origem, 40 execuções da função | 150 x 0,000001 = 0,000150 + 0,001639 x 0,085 = 0,000139 + 40 x 0,0000001 = 0,000004 + ~0 origem | **0,000293** | AmazonCloudFront `US-Requests-Tier2-HTTPS` SKU NPFD6SEH9MXS8M4J; `US-DataTransfer-Out-Bytes` SKU GV2WFGX37Q9PDSHF; `US-DataTransfer-Out-OBytes` SKU AGSZEF5XC2MG4FUH; `Executions-CloudFrontFunctions` SKU QAZUUEJG8GARJCET (faixa paga) |
| Ferramenta novapay (Lambda `novapay-platform`, arm64, 512 MB) | US$ 0,0000133334 por GB-s; US$ 0,20 por milhão | 5 chamadas em 30 dias, 19.654,8 ms → 19,65 s x 0,5 GB = 9,83 GB-s | 9,83 x 0,0000133334 = 0,000131 + 5 x 0,0000002 = 0,000001 | **0,000132** | AWSLambda SKUs 72SBSFWPMDTH8S3J e K7BX6567RJ67A2KE |
| Porta da API (API Gateway HTTP API `bz90swxuzg`) | US$ 1,00 por milhão de requisições | 97 requisições em 30 dias (AWS/ApiGateway Count), 1,6 MB; o robô chama a Lambda direto e não passa aqui | 97 x 0,000001 | **0,000097** | AmazonApiGateway, usagetype `USE1-ApiGatewayHttpRequest`, SKU FC2TWT2UEPTBKVBX |
| Páginas do site (S3 `novapay-web-890364039232`) | US$ 0,023/GB-mês; PUT US$ 0,005 por 1.000; GET US$ 0,004 por 10.000 | 107.954 bytes, 14 objetos; 14 PUT ao publicar; no máximo 53 GET (150 pedidos ao CloudFront menos 97 que foram para a API) | 0,000101 GB x 0,023 = 0,000002 + 14 x 0,000005 = 0,000070 + 53 x 0,0000004 = 0,000021 | **0,000094** | AmazonS3 SKUs WP9ANXZGBYYSGJEA, E9YHNFENF4XQBZR6, ZWQ6Q48CRJXX4FXE |
| Tabela de repasses (DynamoDB `novapay-payouts`) | Iguais às do DynamoDB | 2 escritas/dia (os 2 crons) = 60,8/mês; 1 leitura em 30 dias; 4.708 bytes | 60,8 x 0,000000625 = 0,000038 + 1 x 0,000000125 + 0,0000044 GB x 0,25 = 0,000001 | **0,000039** | AmazonDynamoDB SKUs FGXVD96DKJMUASY3, 4W4ZMC46EHE8XTTZ, F3E2EDSYC6ZNW7XP |
| Despertador do servidor antigo (Scheduler `novapay-wake-legacy`, 17:55 America/Chicago) | US$ 1,00 por milhão | 1 por dia = 30,42/mês | 30,42 x 0,000001 | **0,000030** | AWSEvents `USE1-ScheduledInvocation` SKU UYXR5PNB8BYSVPGV |
| Tabela de estornos (DynamoDB `novapay-refunds`) | Iguais às do DynamoDB | 4 escritas em 30 dias (só na carga inicial); 0 leituras; 563 bytes | 4 x 0,000000625 = 0,0000025 + 0,0000000013 GB x 0,25 | **0,000003** | AmazonDynamoDB SKUs FGXVD96DKJMUASY3, F3E2EDSYC6ZNW7XP |
| Firewall do servidor antigo (security group `novapay-legacy-sg`) | US$ 0 | 1 security group | não cobrado | **0,000000** | A AWS não cobra security groups: não existe SKU para eles no Price List (AmazonEC2/AmazonVPC) |
| Rede da NovaPay (VPC `novapay-vpc`, 2 subnets, IGW, rotas) | US$ 0 | 1 VPC, 2 subnets, 1 internet gateway, 1 tabela de rotas | não cobrado | **0,000000** | Não existe SKU de VPC, subnet, IGW ou rota em AmazonVPC (`get-attribute-values usagetype` só lista NAT, endpoints, IPv4, peering etc.). O IPv4 público já está na linha do servidor |
| Parâmetros SSM (`/novapay/legacy/heartbeat`, `/novapay/module`) | US$ 0 (tier Standard) | 2 parâmetros Standard; throughput padrão (`high-throughput-enabled` = false) | não cobrado | **0,000000** | AWSSystemsManager só tem SKU para Advanced (`USE1-PS-Advanced-Param-Tier1` SKU 3XW4UVEQHA78KWS2, US$ 0,05/mês) e alto throughput (SKU MB4F8NNCDVWUBKDE); Standard não tem SKU |
| Identidade do agente (IAM user, políticas, roles) | US$ 0 | 1 usuário, 2 políticas, 5 roles | não cobrado | **0,000000** | IAM não tem código de serviço no Price List (`describe-services` só traz AWSIAMAccessAnalyzer); a página oficial do IAM diz "sem custo adicional" |
| **Total do mês** | | | soma das 26 linhas = 5,516450 | **US$ 5,52** (552 centavos) | |

**Sem o orçamento com ações**, o resto da NovaPay custa **US$ 2,47 por mês** a preço cheio.

## Pago por uso: quase zero hoje, e com 10x o tráfego

As peças serverless (Lambda da API, DynamoDB, recibos, barramento, CloudFront, API Gateway) custam frações de
centavo porque **paga-se por chamada, não por hora**: com ~81 chamadas por dia, a API inteira (Lambda + 4 tabelas +
recibos + barramento + porta + CDN) soma **US$ 0,047 por mês**.

Com **10x o tráfego** (810 chamadas por dia), só essas linhas crescem: de US$ 0,047 para US$ 0,471 (+US$ 0,42).
O total iria de **US$ 5,52 para cerca de US$ 5,94**. Orçamento, alarmes, disco, segredo, checagens de status e o
servidor antigo não mudam com o tráfego: são custos fixos.

## Calculado x real

Uma única chamada `aws ce get-cost-and-usage` (2026-11-14 a 2026-12-15, mensal, por SERVICE; custou US$ 0,01).
**Ela mostra a conta inteira, não só a NovaPay.** `novapay status` mostra "This month so far: $0.22", o que bate com
dezembro abaixo.

Dezembro (1 a 14, estimado pela AWS; a NovaPay viveu ~5,25 dias disso):

| Serviço no Cost Explorer | Real (US$) | O que a nossa conta diz | Por que é diferente |
|---|---|---|---|
| EC2 - Other (disco EBS) | 0,092043 | 0,08/GB-mês, 1,15 GB-mês | Bate: mesmo preço; só cobre os dias desde 09/12 |
| AWS Secrets Manager | 0,059662 | 0,40 x ~0,149 mês + 13 chamadas | Bate (proporcional aos dias) |
| Amazon EC2 - Compute | 0,021863 | 2,60 h x 0,0084 | Bate: CloudTrail dá 2,59 h; a diferença é o arredondamento por segundo e o tempo "parando" |
| Amazon VPC (IPv4 público) | 0,013169 | 2,63 h x 0,005 | Bate: mesmas horas do servidor |
| Amazon S3 | 0,010256 | a nossa conta para 5,25 dias dá ~0,0101 | Bate; confirma a premissa de 1 LIST no cofre de backups a cada 5 min |
| Amazon DynamoDB | 0,001318 | ~0,6 centavo por mil escritas | Mesma ordem; inclui a carga inicial de 09/12 |
| CloudWatch Events | 0,000351 | barramento + agendamentos | Só os eventos do barramento são cobrados; os agendamentos entram nos 14 milhões grátis |
| Amazon API Gateway | 0,000089 | 89 requisições x US$ 1/milhão | Bate exatamente |
| Amazon CloudFront | 0,0000000152 | ~0,03 centavo/mês | Free tier do CloudFront aplicado na fatura |
| AWS Lambda | 0,00 | ~0,36 centavo pelos dias | Free tier da Lambda (400 mil GB-s e 1 milhão de chamadas por mês) aplicado na fatura |
| AmazonCloudWatch | 0,00 | alarmes 0,80 + API 0,26 + logs + métrica, por mês | Free tier: 10 alarmes, 1 milhão de chamadas de API, 5 GB de logs e 10 métricas por mês |
| AWS Budgets | 0,00 | 3,04 por mês a preço cheio | A própria tabela marca os primeiros 62 dias de orçamento com ações por mês como grátis ("free tier") |
| Tax | 0,02 | (não está no Price List) | Imposto sobre vendas na fatura |
| **Total dezembro** | **0,2188** | | Igual ao US$ 0,22 do `novapay status` |

Novembro (14 a 30) mostra US$ 0,1907 em EC2, VPC, S3, Polly e outros. **Isso é de antes da stack atual existir
(09/12)** e não entra no preço da NovaPay de hoje.

**Em resumo:** a nossa tabela (US$ 5,52) é o preço de lista cheio. A fatura real deve ficar perto de
**US$ 1,28 por mês + impostos** (disco 0,64 + segredo 0,40 + servidor e IPv4 0,17 + S3 0,06 + o resto), porque a
AWS dá de graça os alarmes, a Lambda, os logs, a CDN e o orçamento com ações neste tamanho de conta.

## O que foi estimado (e não medido diretamente)

- **Pedidos ao S3:** o bucket não tem métricas de pedido ligadas. Contamos pelo código da função `novapay-status`
  (1 `ListObjectsV2` no cofre de backups e 1 `GetBucketPolicyStatus` nos recibos a cada execução) e 1 PUT por
  recibo novo. O S3 real de dezembro confirma a conta.
- **Chamadas de API do CloudWatch:** 3 `GetMetricStatistics` por checagem, lidas no código da função de status.
- **Horas do servidor antigo:** medidas pelo CloudTrail (25,5 min por dia), não pelos 30 min do alarme. O alarme
  idle-stop conta 6 períodos de 5 min, e o primeiro já começa logo depois do boot, por isso ele desliga antes de
  30 min. Com 35 min por dia (17:55 + 30 min) o servidor custaria US$ 0,24 em vez de US$ 0,20.
- **Saída de dados do servidor:** usamos todo o NetworkOut como se fosse para a internet (é um teto).
- **Saída do CloudFront:** supomos que todos os visitantes estão nos EUA (preço da região "US").
- **Logs guardados:** usamos o tamanho de hoje. O log da API fica guardado para sempre e cresce ~1,6 MB por mês
  (ainda menos de 0,01 centavo).
- **Recibos:** usamos o tamanho de hoje (0,7 MB). Crescem ~2,9 MB por mês, o que ainda fica abaixo de 0,01 centavo.

## A peça que custa mais

A peça mais cara é o **orçamento de US$ 50 com ações de hard stop (US$ 3,04 por mês a preço cheio)**, porque a AWS
cobra US$ 0,10 por dia por orçamento que tem ações automáticas. Na fatura real ele sai de graça (até 2 orçamentos com
ações), e o maior gasto real passa a ser o **disco de 8 GiB do servidor antigo (US$ 0,64 por mês)**, que é cobrado o
mês inteiro mesmo com o servidor desligado 23,5 horas por dia.
