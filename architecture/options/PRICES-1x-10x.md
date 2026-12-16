# NovaPay em 10×: preço por mês das opções (a), (b), (c) e (d)

- **Data:** 2026-12-16 · **Região:** us-east-1 (a segunda região da (c) e da (d), us-west-2, só no papel) · **Status:** RASCUNHO do passo 3 da spec, aguarda o OK da Dana Brooks e da Rachel Kim.
- **Preço:** AWS Price List (`aws pricing get-products --region us-east-1`), consultada de novo em 2026-12-16. Preço cheio, **sem free tier**: quando a tabela traz uma primeira faixa de US$ 0 (DynamoDB armazenamento, Scheduler, CloudFront Functions, Budgets, health check do Route 53), usamos a faixa paga (`PRICES.md:4-6`).
- **Contas:** em `Decimal`. Cada linha aparece com 4 casas; o total é a soma exata arredondada para **centavos inteiros** (`POLICY.md` seção 4), mostrado com 2 casas. GB = 2^30 bytes.
- **Isto é uma estimativa.** Nada foi criado na AWS. Cost Explorer não foi usado (não há histórico em 10×).

## Premissas

| Premissa | 1× | 10× | Fonte |
|---|---|---|---|
| Lojistas ativos | 4.820 | 48.200 | `10x-brief.md:13` |
| Pagamentos por dia | 75.000 | 750.000 | `10x-brief.md:14` · **base do Financeiro, a confirmar com a Dana** (`10x-spec.md:33-35`) |
| Estornos por dia | 450 | 4.500 | `10x-brief.md:17` |
| Payouts por noite | 4.820 | 48.200 | `10x-brief.md:16`: 1 por lojista, exatamente uma vez (`10x-brief.md:29`) · **na (a), 1 por lojista e não 2× dos crons: a confirmar com a Dana** |
| Mês | 730 h = 30,4167 dias | igual | `PRICES.md:7` |
| Horas do servidor da (a) | 30,67 h/mês | 195,43 h/mês | (5 min de boot desde 17:55 + rodada + 20,5 min até o idle-stop) × 30,4167. Rodada: 35 min / 360 min (`10x-brief.md:18`). Boot + sobra = 25,5 min medidos no CloudTrail (`PRICES.md:27`, `:100-102`) |
| Alarme idle-stop da (a) | precisa mudar | precisa mudar | Hoje desliga com CPU < 8% por 6×5 min (`architecture/diagram.py:79`) e a rodada usa no máx. 1,95% de CPU (`options/a/diagram.py:12`): cortaria a rodada ~18:20 CT. Premissa: o servidor publica uma métrica de fim de rodada e o mesmo alarme passa a usá-la (linha de métricas da (a)) |
| Lambda `novapay-api` por chamada | 3,279 s, 256 MB | igual | `PRICES.md:29`; conferido no CloudWatch 09-16/12/2026: média 3,13 s, p50 3,54 s, mín. ~2,56 s. É a duração normal, não cold start |
| Tempo por payout | 0,436 s | igual | 35 min / 4.820 (`10x-brief.md:16,18`). Teto: era a ida e volta HTTP do servidor |
| CloudFront por pagamento | 5 requisições × 11.733 B | igual | 5 = premissa (`options/_common.py:233`); bytes `PRICES.md:37` |
| Itens do DynamoDB | pagamento 407 B, razão 136 B, estorno 141 B, payout 196 B | igual | `aws dynamodb describe-table`, 2026-12-16. **Toda tabela tem o índice `by_merchant` com projeção ALL**: cada escrita custa 2 WRU (tabela + índice) e cada item é guardado 2× com +100 B de overhead |
| Escritas por evento | pagamento ou estorno: 4 WRU (item + razão, cada um com índice); payout: 4 WRU | igual | describe-table acima |
| Leitura do payout | 1 RRU por lojista por noite | igual | Query no índice `by_merchant` (só leitura eventual): ~15,6 pagamentos × 407 B = 6,3 KB = 2 blocos de 4 KB × 0,5 |
| Armazenamento | **12º mês, com 12 meses de dados acumulados** (365 dias) | igual | Escolha deste estudo: mostra o custo de uma NovaPay com um ano de vida. DynamoDB, recibos no S3 e logs da API (sem retenção, `_common.py:108`) |
| Recibo | 1.242 B; **1 leitura pelo link por pagamento** (premissa) | igual | `PRICES.md:30`; leitura não medida |
| Logs | 640 B por chamada | igual | `PRICES.md:32` |
| Lotes da Lambda de payouts (b, c) | 5 lotes + 1 divisora = 6 por noite | 49 + 1 = 50 por noite, 5 ao mesmo tempo, ~19:13 CT | `options/b/diagram.py:45`, `:110`, `:125` |
| Segunda região (c) | us-west-2, linhas **SÓ NO PAPEL** | igual | **a confirmar com a Dana**; `options/c/diagram.py:14`; `POLICY.md` seção 1 |
| Réplica (c) | só `novapay-payments` (tabela global); razão, estornos e payouts ficam em us-east-1 | igual | **a confirmar com a Dana**; `options/c/diagram.py:21-26` x `10x-spec.md:30-31` |
| Failover do POST (c) | Route 53: 1 zona + 1 health check HTTPS + registros de failover alias; ~46.080 checagens/dia na API (premissa: ~16 verificadores a cada 30 s) | igual | O failover por grupo de origens do CloudFront só vale para GET/HEAD/OPTIONS: o `POST /api/payments` não mudaria de região. Certificado ACM e domínio próprio da API: sem custo no Price List; registro de domínio não incluído |
| Concorrência da Lambda | ~2,85 em média | ~28,5 em média (+5 lotes de payout na b/c) | 75.000 ou 750.000 × 3,279 s / 86.400. A conta permite 10 (`_common.py:168`): pedir aumento de cota é **grátis**; não usamos concorrência provisionada |

## Resumo

| Opção | Total 1× | Total 10× | Dentro do teto de US$ 3.000 em 10×? | Peça que mais pesa em 10× (geral) | Peça própria da opção que mais pesa em 10× |
|---|---|---|---|---|---|
| (a) Servidor antigo maior (t4g.small) | US$ 89,46 | US$ 844,23 | sim | Lambda `novapay-api` (arm64, 256 MB): computação: US$ 250,84 | Payouts pela API: 1 chamada por lojista (API Gateway + Lambda 0,436 s + 4 WRU + 1 RRU + logs): US$ 8,49 |
| (b) Payouts serverless | US$ 88,12 | US$ 839,31 | sim | Lambda `novapay-api` (arm64, 256 MB): computação: US$ 250,84 | Lambda `novapay-payouts` (arm64, 512 MB): computação (0,436 s por payout = teto): US$ 4,26 |
| (c) (b) + Checkout em us-west-2 | US$ 101,56 | US$ 936,74 | sim | Lambda `novapay-api` (arm64, 256 MB): computação: US$ 250,84 | SÓ NO PAPEL · DynamoDB us-west-2: réplica de `novapay-payments` (12 meses, tabela + índice): US$ 64,63 |
| (d) (c) + NovaPay inteira em us-west-2 (ativo-passivo) | US$ 120,49 | US$ 1.126,01 | sim | Lambda `novapay-api` (arm64, 256 MB): computação: US$ 250,84 | SÓ NO PAPEL · S3 us-west-2: cópia dos recibos (replicação = 1 PUT por recibo): US$ 114,06 |

**O que move o custo:** o Checkout, não os payouts. Em 10×, a Lambda `novapay-api` (US$ 250,84) pesa mais porque cada pagamento leva ~3,3 s de Lambda; depois vêm o CloudFront (US$ 223,05 somando requisições e saída), a gravação de um recibo por pagamento no S3 (US$ 114,06) e um ano de dados no DynamoDB (US$ 99,44). Essas linhas são iguais nas três opções: a diferença entre (a) e (b) é de US$ 4,92 por mês em 10×. A (c) custa US$ 97,43 a mais que a (b) em 10×, quase tudo para guardar a réplica da tabela de pagamentos em us-west-2. A (d) custa US$ 189,27 a mais que a (c) e US$ 286,70 a mais que a (b) em 10×: as 4 tabelas e os recibos copiados e guardados em us-west-2 (a maior linha própria é a cópia dos recibos, US$ 114,06).

**Pago por uso:** as peças serverless crescem junto com o tráfego (Checkout de us-east-1: US$ 82,58 em 1× para US$ 825,80 em 10×). As peças paradas custam US$ 0: a API e a Lambda de us-west-2 na (c) e a fila de erros na (b).

## Opção (a) Servidor antigo maior (t4g.small)

Ordenada da mais cara para a mais barata em 10×. Linhas marcadas "(fixo)" não mudam com o tráfego.

| Peça | Preço unitário | Fonte (Price List) | Quantidade 1× | Quantidade 10× | US$/mês 1× | US$/mês 10× |
|---|---|---|---|---|---|---|
| Lambda `novapay-api` (arm64, 256 MB): computação | US$ 0,0000133334 por GB-s (faixa 1) | `AWSLambda` `usagetype=Lambda-GB-Second-ARM` `regionCode=us-east-1` SKU 72SBSFWPMDTH8S3J | 2.294.940 chamadas x 3,279 s x 0,25 GB = 1.881.277 GB-s | 22.949.400 chamadas x 3,279 s x 0,25 GB = 18.812.771 GB-s | US$ 25,0838 | US$ 250,8382 |
| S3 recibos: gravação (PUT) | US$ 0,005 por 1.000 | `AmazonS3` `usagetype=Requests-Tier1` `regionCode=us-east-1` SKU E9YHNFENF4XQBZR6 | 2.281.253 PUT | 22.812.525 PUT | US$ 11,4063 | US$ 114,0626 |
| CloudFront: requisições HTTPS | US$ 0,01 por 10.000 | `AmazonCloudFront` `usagetype=US-Requests-Tier2-HTTPS` SKU NPFD6SEH9MXS8M4J | 11.406.263 requisições (5 por pagamento) | 114.062.625 requisições (5 por pagamento) | US$ 11,4063 | US$ 114,0626 |
| CloudFront: saída para a internet (EUA) | US$ 0,085 por GB (primeiros 10 TB) | `AmazonCloudFront` `usagetype=US-DataTransfer-Out-Bytes` SKU GV2WFGX37Q9PDSHF | 124,64 GB | 1.246 GB | US$ 10,5943 | US$ 105,9428 |
| DynamoDB: armazenamento (12º mês, 12 meses acumulados; 4 tabelas + índices `by_merchant`) | US$ 0,25 por GB-mês (faixa paga) | `AmazonDynamoDB` `usagetype=TimedStorage-ByteHrs` `regionCode=us-east-1` SKU F3E2EDSYC6ZNW7XP | 39,77 GB | 397,75 GB | US$ 9,9437 | US$ 99,4370 |
| DynamoDB: escritas do Checkout (pagamento ou estorno + razão, cada um com índice = 4 WRU) | US$ 0,625 por milhão de WRU | `AmazonDynamoDB` `usagetype=WriteRequestUnits` `regionCode=us-east-1` SKU FGXVD96DKJMUASY3 | 9.179.760 WRU | 91.797.601 WRU | US$ 5,7374 | US$ 57,3735 |
| API Gateway HTTP API: requisições | US$ 1,00 por milhão (primeiros 300 M) | `AmazonApiGateway` `usagetype=USE1-ApiGatewayHttpRequest` SKU FC2TWT2UEPTBKVBX | 2.294.940 requisições | 22.949.400 requisições | US$ 2,2949 | US$ 22,9494 |
| EventBridge: 1 evento por pagamento ou estorno | US$ 1,00 por milhão | `AWSEvents` `usagetype=USE1-Event-64K-Chunks` `operation=PutEvents` SKU ZA92ERYNKX457AJD | 2.294.940 eventos | 22.949.400 eventos | US$ 2,2949 | US$ 22,9494 |
| S3 recibos: leitura pelo link (PREMISSA: 1 por pagamento) | US$ 0,004 por 10.000 GET | `AmazonS3` `usagetype=Requests-Tier2` `regionCode=us-east-1` SKU ZWQ6Q48CRJXX4FXE | 2.281.253 GET | 22.812.525 GET | US$ 0,9125 | US$ 9,1250 |
| Payouts pela API: 1 chamada por lojista (API Gateway + Lambda 0,436 s + 4 WRU + 1 RRU + logs) | US$ 1,00/M req; US$ 0,0000133334/GB-s; US$ 0,20/M; US$ 0,625/M WRU; US$ 0,125/M RRU; US$ 0,50/GB | SKUs FC2TWT2UEPTBKVBX, 72SBSFWPMDTH8S3J, K7BX6567RJ67A2KE, FGXVD96DKJMUASY3, 4W4ZMC46EHE8XTTZ, GHRXAWYBWDN7X39F, 6K9ADYQAHV5KX9KZ | 146.608 payouts | 1.466.085 payouts | US$ 0,8490 | US$ 8,4900 |
| S3 recibos: armazenamento (12 meses acumulados) | US$ 0,023 por GB-mês | `AmazonS3` `usagetype=TimedStorage-ByteHrs` `regionCode=us-east-1` SKU WP9ANXZGBYYSGJEA | 31,66 GB | 316,65 GB | US$ 0,7283 | US$ 7,2829 |
| Logs da `novapay-api`: entrada | US$ 0,50 por GB | `AmazonCloudWatch` `usagetype=USE1-VendedLog-Bytes` SKU GHRXAWYBWDN7X39F | 1,37 GB | 13,68 GB | US$ 0,6839 | US$ 6,8395 |
| Logs da `novapay-api`: guarda (sem retenção, 12 meses, tamanho cru = teto) | US$ 0,03 por GB-mês | `AmazonCloudWatch` `usagetype=USE1-TimedStorage-ByteHrs` SKU 6K9ADYQAHV5KX9KZ | 16,41 GB | 164,15 GB | US$ 0,4924 | US$ 4,9244 |
| Lambda `novapay-api`: chamadas | US$ 0,20 por milhão | `AWSLambda` `usagetype=Request-ARM` `regionCode=us-east-1` SKU K7BX6567RJ67A2KE | 2.294.940 chamadas | 22.949.400 chamadas | US$ 0,4590 | US$ 4,5899 |
| EC2 `novapay-payouts-legacy` t4g.small (Linux, on-demand) | US$ 0,0168 por hora | `AmazonEC2` `usagetype=BoxUsage:t4g.small` `regionCode=us-east-1` `operatingSystem=Linux` `tenancy=Shared` SKU 9GWX7R3VJUG9P8Y8 | 30,67 h | 195,43 h | US$ 0,5153 | US$ 3,2832 |
| Orçamento US$ 50 com ações (fixo) | US$ 0,10 por orçamento-dia (faixa paga) | `AWSBudgets` `usagetype=ActionEnabledBudgetsUsage` SKU H8ZKA3NDUDG5HWHM | 1 x 30,42 dias | 1 x 30,42 dias | US$ 3,0417 | US$ 3,0417 |
| CloudFront Functions (`novapay-rewrite`) | US$ 0,10 por milhão (faixa paga) | `AmazonCloudFront` `usagetype=Executions-CloudFrontFunctions` SKU QAZUUEJG8GARJCET | 3.041.670 execuções | 30.416.700 execuções | US$ 0,3042 | US$ 3,0417 |
| Saída dos recibos para a internet (S3 direto) | US$ 0,09 por GB (primeiros 10 TB) | `AWSDataTransfer` `usagetype=DataTransfer-Out-Bytes` `fromRegionCode=us-east-1` SKU HQEH3ZWJVT46JHRG | 2,64 GB | 26,39 GB | US$ 0,2375 | US$ 2,3749 |
| IPv4 público do servidor | US$ 0,005 por hora | `AmazonVPC` `usagetype=USE1-PublicIPv4:InUseAddress` SKU 4GQUNXTFWVSGPUZK | 30,67 h | 195,43 h | US$ 0,1534 | US$ 0,9771 |
| Alarmes CloudWatch (fixo: 8) | US$ 0,10 por alarme-mês | `AmazonCloudWatch` `usagetype=CW:AlarmMonitorUsage` `regionCode=us-east-1` SKU EVETVUGEN3MUTMXM | 8 alarmes | 8 alarmes | US$ 0,8000 | US$ 0,8000 |
| EBS gp3 8 GiB (o mês inteiro) | US$ 0,08 por GB-mês | `AmazonEC2` `usagetype=EBS:VolumeUsage.gp3` `regionCode=us-east-1` SKU JG3KUJMBRGHV3N8G | 8 GB-mês | 8 GB-mês | US$ 0,6400 | US$ 0,6400 |
| Secrets Manager `novapay-agent-key` (fixo) | US$ 0,40 por segredo-mês + US$ 0,05 por 10.000 chamadas | `AWSSecretsManager` `usagetype=USE1-AWSSecretsManager-Secrets` SKU BJ3PQ9BYGU6P632F; `USE1-AWSSecretsManagerAPIRequest` SKU 4MDZ5VNEJPMUTG9B | 1 segredo + 14 chamadas | 1 segredo + 14 chamadas | US$ 0,4001 | US$ 0,4001 |
| Lambda `novapay-status` + API do CloudWatch (fixo) | GB-s e chamadas como acima; CloudWatch US$ 0,01 por 1.000 | SKUs 72SBSFWPMDTH8S3J, K7BX6567RJ67A2KE; `AmazonCloudWatch` `usagetype=CW:Requests` SKU UTXVGKBT732UDP5N | 8.760 chamadas; 4.806 GB-s; 26.280 chamadas CloudWatch | 8.760 chamadas; 4.806 GB-s; 26.280 chamadas CloudWatch | US$ 0,3286 | US$ 0,3286 |
| Saída de dados do servidor (PREMISSA: 2 KB por payout + 221 KB/dia de base) | US$ 0,09 por GB | `AWSDataTransfer` `usagetype=DataTransfer-Out-Bytes` `fromRegionCode=us-east-1` SKU HQEH3ZWJVT46JHRG | 0,2793 GB (teto) | 2,74 GB (teto) | US$ 0,0251 | US$ 0,2463 |
| Métricas do servidor: disco + fim de rodada (NOVA, para o idle-stop esperar a rodada) | US$ 0,30 por métrica-mês (proporcional por hora); US$ 0,01 por 1.000 chamadas | `AmazonCloudWatch` `usagetype=CW:MetricMonitorUsage` SKU KG586CTNGQ4VRZKZ; `CW:Requests` SKU UTXVGKBT732UDP5N | 0,1250 métrica-mês; 398,46 PutMetricData | 0,3750 métrica-mês; 2.376 PutMetricData | US$ 0,0415 | US$ 0,1363 |
| S3: LIST no cofre de backups + leitura da política dos recibos (fixo) | US$ 0,005 por 1.000 LIST; US$ 0,004 por 10.000 | SKUs E9YHNFENF4XQBZR6, ZWQ6Q48CRJXX4FXE | 8.760 LIST + 8.760 outras | 8.760 LIST + 8.760 outras | US$ 0,0473 | US$ 0,0473 |
| Robô de tráfego: agendador + 72 chamadas/dia à Lambda (fixo) | US$ 1,00 por milhão + Lambda como acima | `AWSEvents` `usagetype=USE1-ScheduledInvocation` SKU UYXR5PNB8BYSVPGV (faixa paga); SKUs Lambda acima | 2.190 execuções | 2.190 execuções | US$ 0,0266 | US$ 0,0266 |
| Relógio da página de status (fixo) | US$ 1,00 por milhão (faixa paga) | `AWSEvents` `usagetype=USE1-ScheduledInvocation` SKU UYXR5PNB8BYSVPGV | 8.760 execuções | 8.760 execuções | US$ 0,0088 | US$ 0,0088 |
| CloudFront: envio para a origem | US$ 0,02 por GB | `AmazonCloudFront` `usagetype=US-DataTransfer-Out-OBytes` SKU AGSZEF5XC2MG4FUH | 0,0180 GB | 0,1800 GB | US$ 0,0004 | US$ 0,0036 |
| Logs do status e da plataforma (fixo) | US$ 0,50 por GB entrada; US$ 0,03 por GB-mês | SKUs GHRXAWYBWDN7X39F, 6K9ADYQAHV5KX9KZ | 0,0045 GB entrada + 0,0007 GB guardados | 0,0045 GB entrada + 0,0007 GB guardados | US$ 0,0023 | US$ 0,0023 |
| Lambda `novapay-platform` (fixo) | como acima | SKUs 72SBSFWPMDTH8S3J, K7BX6567RJ67A2KE | 9,83 GB-s + 5 chamadas | 9,83 GB-s + 5 chamadas | US$ 0,0001 | US$ 0,0001 |
| Despertador 17:55 (Scheduler) | US$ 1,00 por milhão (faixa paga) | `AWSEvents` `usagetype=USE1-ScheduledInvocation` SKU UYXR5PNB8BYSVPGV | 30,42 execuções | 30,42 execuções | US$ 0,0000 | US$ 0,0000 |
| **Total** | | | | | **US$ 89,46** | **US$ 844,23** |

**Nota, fora do total: o bug dos 2 crons.** Hoje dois crons chamam `POST /api/payouts/run` e cada chamada cria um payout (`ARCHITECTURE.md:64-71`). Se a (a) mantiver os 2 crons, a linha "Payouts pela API" aparece duas vezes: **+US$ 0,85 por mês em 1× e +US$ 8,49 em 10×** de AWS. O custo de verdade do bug é o dinheiro pago em dobro (~US$ 2,0M por noite em 1× e ~US$ 20M em 10× se valer para todos, `options/a/diagram.py:109-110`), não a fatura da AWS.

**Nota:** em 10× a rodada leva ~6 h (18:00 até ~00:00 CT) e passa do limite das 22:00 CT (`10x-spec.md:50-51`). Um servidor maior não encurta a rodada: ela espera a rede, não a CPU (`options/a/diagram.py:11-13`). O preço acima é o de uma opção que **não cumpre** o prazo.

## Opção (b) Payouts serverless

Ordenada da mais cara para a mais barata em 10×. Linhas marcadas "(fixo)" não mudam com o tráfego.

| Peça | Preço unitário | Fonte (Price List) | Quantidade 1× | Quantidade 10× | US$/mês 1× | US$/mês 10× |
|---|---|---|---|---|---|---|
| Lambda `novapay-api` (arm64, 256 MB): computação | US$ 0,0000133334 por GB-s (faixa 1) | `AWSLambda` `usagetype=Lambda-GB-Second-ARM` `regionCode=us-east-1` SKU 72SBSFWPMDTH8S3J | 2.294.940 chamadas x 3,279 s x 0,25 GB = 1.881.277 GB-s | 22.949.400 chamadas x 3,279 s x 0,25 GB = 18.812.771 GB-s | US$ 25,0838 | US$ 250,8382 |
| S3 recibos: gravação (PUT) | US$ 0,005 por 1.000 | `AmazonS3` `usagetype=Requests-Tier1` `regionCode=us-east-1` SKU E9YHNFENF4XQBZR6 | 2.281.253 PUT | 22.812.525 PUT | US$ 11,4063 | US$ 114,0626 |
| CloudFront: requisições HTTPS | US$ 0,01 por 10.000 | `AmazonCloudFront` `usagetype=US-Requests-Tier2-HTTPS` SKU NPFD6SEH9MXS8M4J | 11.406.263 requisições (5 por pagamento) | 114.062.625 requisições (5 por pagamento) | US$ 11,4063 | US$ 114,0626 |
| CloudFront: saída para a internet (EUA) | US$ 0,085 por GB (primeiros 10 TB) | `AmazonCloudFront` `usagetype=US-DataTransfer-Out-Bytes` SKU GV2WFGX37Q9PDSHF | 124,64 GB | 1.246 GB | US$ 10,5943 | US$ 105,9428 |
| DynamoDB: armazenamento (12º mês, 12 meses acumulados; 4 tabelas + índices `by_merchant`) | US$ 0,25 por GB-mês (faixa paga) | `AmazonDynamoDB` `usagetype=TimedStorage-ByteHrs` `regionCode=us-east-1` SKU F3E2EDSYC6ZNW7XP | 39,77 GB | 397,75 GB | US$ 9,9437 | US$ 99,4370 |
| DynamoDB: escritas do Checkout (pagamento ou estorno + razão, cada um com índice = 4 WRU) | US$ 0,625 por milhão de WRU | `AmazonDynamoDB` `usagetype=WriteRequestUnits` `regionCode=us-east-1` SKU FGXVD96DKJMUASY3 | 9.179.760 WRU | 91.797.601 WRU | US$ 5,7374 | US$ 57,3735 |
| API Gateway HTTP API: requisições | US$ 1,00 por milhão (primeiros 300 M) | `AmazonApiGateway` `usagetype=USE1-ApiGatewayHttpRequest` SKU FC2TWT2UEPTBKVBX | 2.294.940 requisições | 22.949.400 requisições | US$ 2,2949 | US$ 22,9494 |
| EventBridge: 1 evento por pagamento ou estorno | US$ 1,00 por milhão | `AWSEvents` `usagetype=USE1-Event-64K-Chunks` `operation=PutEvents` SKU ZA92ERYNKX457AJD | 2.294.940 eventos | 22.949.400 eventos | US$ 2,2949 | US$ 22,9494 |
| S3 recibos: leitura pelo link (PREMISSA: 1 por pagamento) | US$ 0,004 por 10.000 GET | `AmazonS3` `usagetype=Requests-Tier2` `regionCode=us-east-1` SKU ZWQ6Q48CRJXX4FXE | 2.281.253 GET | 22.812.525 GET | US$ 0,9125 | US$ 9,1250 |
| S3 recibos: armazenamento (12 meses acumulados) | US$ 0,023 por GB-mês | `AmazonS3` `usagetype=TimedStorage-ByteHrs` `regionCode=us-east-1` SKU WP9ANXZGBYYSGJEA | 31,66 GB | 316,65 GB | US$ 0,7283 | US$ 7,2829 |
| Logs da `novapay-api`: entrada | US$ 0,50 por GB | `AmazonCloudWatch` `usagetype=USE1-VendedLog-Bytes` SKU GHRXAWYBWDN7X39F | 1,37 GB | 13,68 GB | US$ 0,6839 | US$ 6,8395 |
| Logs da `novapay-api`: guarda (sem retenção, 12 meses, tamanho cru = teto) | US$ 0,03 por GB-mês | `AmazonCloudWatch` `usagetype=USE1-TimedStorage-ByteHrs` SKU 6K9ADYQAHV5KX9KZ | 16,41 GB | 164,15 GB | US$ 0,4924 | US$ 4,9244 |
| Lambda `novapay-api`: chamadas | US$ 0,20 por milhão | `AWSLambda` `usagetype=Request-ARM` `regionCode=us-east-1` SKU K7BX6567RJ67A2KE | 2.294.940 chamadas | 22.949.400 chamadas | US$ 0,4590 | US$ 4,5899 |
| Lambda `novapay-payouts` (arm64, 512 MB): computação (0,436 s por payout = teto) | US$ 0,0000133334 por GB-s | `AWSLambda` `usagetype=Lambda-GB-Second-ARM` `regionCode=us-east-1` SKU 72SBSFWPMDTH8S3J | 31.961 GB-s | 319.607 GB-s | US$ 0,4261 | US$ 4,2614 |
| DynamoDB dos payouts: payout + razão com índice (4 WRU) + 1 RRU de consulta por lojista | US$ 0,625/M WRU; US$ 0,125/M RRU | `AmazonDynamoDB` `usagetype=WriteRequestUnits` SKU FGXVD96DKJMUASY3; `ReadRequestUnits` SKU 4W4ZMC46EHE8XTTZ | 586.434 WRU + 146.608 RRU | 5.864.340 WRU + 1.466.085 RRU | US$ 0,3848 | US$ 3,8485 |
| Orçamento US$ 50 com ações (fixo) | US$ 0,10 por orçamento-dia (faixa paga) | `AWSBudgets` `usagetype=ActionEnabledBudgetsUsage` SKU H8ZKA3NDUDG5HWHM | 1 x 30,42 dias | 1 x 30,42 dias | US$ 3,0417 | US$ 3,0417 |
| CloudFront Functions (`novapay-rewrite`) | US$ 0,10 por milhão (faixa paga) | `AmazonCloudFront` `usagetype=Executions-CloudFrontFunctions` SKU QAZUUEJG8GARJCET | 3.041.670 execuções | 30.416.700 execuções | US$ 0,3042 | US$ 3,0417 |
| Saída dos recibos para a internet (S3 direto) | US$ 0,09 por GB (primeiros 10 TB) | `AWSDataTransfer` `usagetype=DataTransfer-Out-Bytes` `fromRegionCode=us-east-1` SKU HQEH3ZWJVT46JHRG | 2,64 GB | 26,39 GB | US$ 0,2375 | US$ 2,3749 |
| Alarmes CloudWatch (fixo: 8) | US$ 0,10 por alarme-mês | `AmazonCloudWatch` `usagetype=CW:AlarmMonitorUsage` `regionCode=us-east-1` SKU EVETVUGEN3MUTMXM | 8 alarmes | 8 alarmes | US$ 0,8000 | US$ 0,8000 |
| Logs da `novapay-payouts` (640 B por payout, teto; entrada + 12 meses guardados) | US$ 0,50 por GB; US$ 0,03 por GB-mês | SKUs GHRXAWYBWDN7X39F, 6K9ADYQAHV5KX9KZ | 0,0874 GB + 1,05 GB guardados | 0,8739 GB + 10,49 GB guardados | US$ 0,0752 | US$ 0,7515 |
| Secrets Manager `novapay-agent-key` (fixo) | US$ 0,40 por segredo-mês + US$ 0,05 por 10.000 chamadas | `AWSSecretsManager` `usagetype=USE1-AWSSecretsManager-Secrets` SKU BJ3PQ9BYGU6P632F; `USE1-AWSSecretsManagerAPIRequest` SKU 4MDZ5VNEJPMUTG9B | 1 segredo + 14 chamadas | 1 segredo + 14 chamadas | US$ 0,4001 | US$ 0,4001 |
| Lambda `novapay-status` + API do CloudWatch (fixo) | GB-s e chamadas como acima; CloudWatch US$ 0,01 por 1.000 | SKUs 72SBSFWPMDTH8S3J, K7BX6567RJ67A2KE; `AmazonCloudWatch` `usagetype=CW:Requests` SKU UTXVGKBT732UDP5N | 8.760 chamadas; 4.806 GB-s; 26.280 chamadas CloudWatch | 8.760 chamadas; 4.806 GB-s; 26.280 chamadas CloudWatch | US$ 0,3286 | US$ 0,3286 |
| S3: LIST no cofre de backups + leitura da política dos recibos (fixo) | US$ 0,005 por 1.000 LIST; US$ 0,004 por 10.000 | SKUs E9YHNFENF4XQBZR6, ZWQ6Q48CRJXX4FXE | 8.760 LIST + 8.760 outras | 8.760 LIST + 8.760 outras | US$ 0,0473 | US$ 0,0473 |
| Robô de tráfego: agendador + 72 chamadas/dia à Lambda (fixo) | US$ 1,00 por milhão + Lambda como acima | `AWSEvents` `usagetype=USE1-ScheduledInvocation` SKU UYXR5PNB8BYSVPGV (faixa paga); SKUs Lambda acima | 2.190 execuções | 2.190 execuções | US$ 0,0266 | US$ 0,0266 |
| Relógio da página de status (fixo) | US$ 1,00 por milhão (faixa paga) | `AWSEvents` `usagetype=USE1-ScheduledInvocation` SKU UYXR5PNB8BYSVPGV | 8.760 execuções | 8.760 execuções | US$ 0,0088 | US$ 0,0088 |
| CloudFront: envio para a origem | US$ 0,02 por GB | `AmazonCloudFront` `usagetype=US-DataTransfer-Out-OBytes` SKU AGSZEF5XC2MG4FUH | 0,0180 GB | 0,1800 GB | US$ 0,0004 | US$ 0,0036 |
| Logs do status e da plataforma (fixo) | US$ 0,50 por GB entrada; US$ 0,03 por GB-mês | SKUs GHRXAWYBWDN7X39F, 6K9ADYQAHV5KX9KZ | 0,0045 GB entrada + 0,0007 GB guardados | 0,0045 GB entrada + 0,0007 GB guardados | US$ 0,0023 | US$ 0,0023 |
| Lambda `novapay-payouts`: chamadas (lotes de 1.000 + 1 divisora) | US$ 0,20 por milhão | `AWSLambda` `usagetype=Request-ARM` SKU K7BX6567RJ67A2KE | 6 por noite = 182,50 | 50 por noite = 1.521 | US$ 0,0000 | US$ 0,0003 |
| Lambda `novapay-platform` (fixo) | como acima | SKUs 72SBSFWPMDTH8S3J, K7BX6567RJ67A2KE | 9,83 GB-s + 5 chamadas | 9,83 GB-s + 5 chamadas | US$ 0,0001 | US$ 0,0001 |
| Relógio dos payouts 18:00 CT (Scheduler) | US$ 1,00 por milhão (faixa paga) | `AWSEvents` `usagetype=USE1-ScheduledInvocation` SKU UYXR5PNB8BYSVPGV | 30,42 execuções | 30,42 execuções | US$ 0,0000 | US$ 0,0000 |
| Fila de erros (DLQ, SQS padrão): vazia numa noite normal | US$ 0,40 por milhão | `AWSQueueService` `usagetype=Requests-RBP` `regionCode=us-east-1` SKU 8RN6B8U4MERHRXP3 | 0 mensagens | 0 mensagens | US$ 0,0000 | US$ 0,0000 |
| **Total** | | | | | **US$ 88,12** | **US$ 839,31** |

## Opção (c) (b) + Checkout em us-west-2

Ordenada da mais cara para a mais barata em 10×. Linhas marcadas "(fixo)" não mudam com o tráfego.

| Peça | Preço unitário | Fonte (Price List) | Quantidade 1× | Quantidade 10× | US$/mês 1× | US$/mês 10× |
|---|---|---|---|---|---|---|
| Lambda `novapay-api` (arm64, 256 MB): computação | US$ 0,0000133334 por GB-s (faixa 1) | `AWSLambda` `usagetype=Lambda-GB-Second-ARM` `regionCode=us-east-1` SKU 72SBSFWPMDTH8S3J | 2.294.940 chamadas x 3,279 s x 0,25 GB = 1.881.277 GB-s | 22.949.400 chamadas x 3,279 s x 0,25 GB = 18.812.771 GB-s | US$ 25,0838 | US$ 250,8382 |
| S3 recibos: gravação (PUT) | US$ 0,005 por 1.000 | `AmazonS3` `usagetype=Requests-Tier1` `regionCode=us-east-1` SKU E9YHNFENF4XQBZR6 | 2.281.253 PUT | 22.812.525 PUT | US$ 11,4063 | US$ 114,0626 |
| CloudFront: requisições HTTPS | US$ 0,01 por 10.000 | `AmazonCloudFront` `usagetype=US-Requests-Tier2-HTTPS` SKU NPFD6SEH9MXS8M4J | 11.406.263 requisições (5 por pagamento) | 114.062.625 requisições (5 por pagamento) | US$ 11,4063 | US$ 114,0626 |
| CloudFront: saída para a internet (EUA) | US$ 0,085 por GB (primeiros 10 TB) | `AmazonCloudFront` `usagetype=US-DataTransfer-Out-Bytes` SKU GV2WFGX37Q9PDSHF | 124,64 GB | 1.246 GB | US$ 10,5943 | US$ 105,9428 |
| DynamoDB: armazenamento (12º mês, 12 meses acumulados; 4 tabelas + índices `by_merchant`) | US$ 0,25 por GB-mês (faixa paga) | `AmazonDynamoDB` `usagetype=TimedStorage-ByteHrs` `regionCode=us-east-1` SKU F3E2EDSYC6ZNW7XP | 39,77 GB | 397,75 GB | US$ 9,9437 | US$ 99,4370 |
| SÓ NO PAPEL · DynamoDB us-west-2: réplica de `novapay-payments` (12 meses, tabela + índice) | US$ 0,25 por GB-mês (faixa paga) | `AmazonDynamoDB` `usagetype=USW2-TimedStorage-ByteHrs` `regionCode=us-west-2` SKU UNCJFSHZ2ZQGDPJV | 25,85 GB | 258,52 GB | US$ 6,4630 | US$ 64,6298 |
| DynamoDB: escritas do Checkout (pagamento ou estorno + razão, cada um com índice = 4 WRU) | US$ 0,625 por milhão de WRU | `AmazonDynamoDB` `usagetype=WriteRequestUnits` `regionCode=us-east-1` SKU FGXVD96DKJMUASY3 | 9.179.760 WRU | 91.797.601 WRU | US$ 5,7374 | US$ 57,3735 |
| API Gateway HTTP API: requisições | US$ 1,00 por milhão (primeiros 300 M) | `AmazonApiGateway` `usagetype=USE1-ApiGatewayHttpRequest` SKU FC2TWT2UEPTBKVBX | 2.294.940 requisições | 22.949.400 requisições | US$ 2,2949 | US$ 22,9494 |
| EventBridge: 1 evento por pagamento ou estorno | US$ 1,00 por milhão | `AWSEvents` `usagetype=USE1-Event-64K-Chunks` `operation=PutEvents` SKU ZA92ERYNKX457AJD | 2.294.940 eventos | 22.949.400 eventos | US$ 2,2949 | US$ 22,9494 |
| SÓ NO PAPEL · DynamoDB us-west-2: escrita replicada (1 rWRU por pagamento) | US$ 0,625 por milhão de rWRU | `AmazonDynamoDB` `usagetype=USW2-ReplWriteRequestUnits` `regionCode=us-west-2` SKU 3VHHM5XHVVVUCGAJ | 2.281.253 rWRU | 22.812.525 rWRU | US$ 1,4258 | US$ 14,2578 |
| SÓ NO PAPEL · DynamoDB us-west-2: índice `by_merchant` da réplica (1 WRU por pagamento) | US$ 0,625 por milhão de WRU | `AmazonDynamoDB` `usagetype=USW2-WriteRequestUnits` `regionCode=us-west-2` SKU 4G4G98VBTENWGY5R | 2.281.253 WRU | 22.812.525 WRU | US$ 1,4258 | US$ 14,2578 |
| S3 recibos: leitura pelo link (PREMISSA: 1 por pagamento) | US$ 0,004 por 10.000 GET | `AmazonS3` `usagetype=Requests-Tier2` `regionCode=us-east-1` SKU ZWQ6Q48CRJXX4FXE | 2.281.253 GET | 22.812.525 GET | US$ 0,9125 | US$ 9,1250 |
| S3 recibos: armazenamento (12 meses acumulados) | US$ 0,023 por GB-mês | `AmazonS3` `usagetype=TimedStorage-ByteHrs` `regionCode=us-east-1` SKU WP9ANXZGBYYSGJEA | 31,66 GB | 316,65 GB | US$ 0,7283 | US$ 7,2829 |
| Logs da `novapay-api`: entrada | US$ 0,50 por GB | `AmazonCloudWatch` `usagetype=USE1-VendedLog-Bytes` SKU GHRXAWYBWDN7X39F | 1,37 GB | 13,68 GB | US$ 0,6839 | US$ 6,8395 |
| Logs da `novapay-api`: guarda (sem retenção, 12 meses, tamanho cru = teto) | US$ 0,03 por GB-mês | `AmazonCloudWatch` `usagetype=USE1-TimedStorage-ByteHrs` SKU 6K9ADYQAHV5KX9KZ | 16,41 GB | 164,15 GB | US$ 0,4924 | US$ 4,9244 |
| Lambda `novapay-api`: chamadas | US$ 0,20 por milhão | `AWSLambda` `usagetype=Request-ARM` `regionCode=us-east-1` SKU K7BX6567RJ67A2KE | 2.294.940 chamadas | 22.949.400 chamadas | US$ 0,4590 | US$ 4,5899 |
| Lambda `novapay-payouts` (arm64, 512 MB): computação (0,436 s por payout = teto) | US$ 0,0000133334 por GB-s | `AWSLambda` `usagetype=Lambda-GB-Second-ARM` `regionCode=us-east-1` SKU 72SBSFWPMDTH8S3J | 31.961 GB-s | 319.607 GB-s | US$ 0,4261 | US$ 4,2614 |
| DynamoDB dos payouts: payout + razão com índice (4 WRU) + 1 RRU de consulta por lojista | US$ 0,625/M WRU; US$ 0,125/M RRU | `AmazonDynamoDB` `usagetype=WriteRequestUnits` SKU FGXVD96DKJMUASY3; `ReadRequestUnits` SKU 4W4ZMC46EHE8XTTZ | 586.434 WRU + 146.608 RRU | 5.864.340 WRU + 1.466.085 RRU | US$ 0,3848 | US$ 3,8485 |
| Orçamento US$ 50 com ações (fixo) | US$ 0,10 por orçamento-dia (faixa paga) | `AWSBudgets` `usagetype=ActionEnabledBudgetsUsage` SKU H8ZKA3NDUDG5HWHM | 1 x 30,42 dias | 1 x 30,42 dias | US$ 3,0417 | US$ 3,0417 |
| CloudFront Functions (`novapay-rewrite`) | US$ 0,10 por milhão (faixa paga) | `AmazonCloudFront` `usagetype=Executions-CloudFrontFunctions` SKU QAZUUEJG8GARJCET | 3.041.670 execuções | 30.416.700 execuções | US$ 0,3042 | US$ 3,0417 |
| Saída dos recibos para a internet (S3 direto) | US$ 0,09 por GB (primeiros 10 TB) | `AWSDataTransfer` `usagetype=DataTransfer-Out-Bytes` `fromRegionCode=us-east-1` SKU HQEH3ZWJVT46JHRG | 2,64 GB | 26,39 GB | US$ 0,2375 | US$ 2,3749 |
| Tráfego do health check na API de us-east-1 (API Gateway + Lambda 2 ms + logs) | US$ 1,00/M req; US$ 0,0000133334/GB-s; US$ 0,20/M; US$ 0,50/GB | SKUs FC2TWT2UEPTBKVBX, 72SBSFWPMDTH8S3J, K7BX6567RJ67A2KE, GHRXAWYBWDN7X39F | 1.401.602 checagens | 1.401.602 checagens | US$ 2,1090 | US$ 2,1090 |
| Route 53: health check HTTPS da API de us-east-1 (failover do POST) | US$ 0,50 + US$ 1,00 (opção HTTPS) por mês | `AmazonRoute53` `usagetype=Health-Check-AWS` SKU URRRFRNVRT3XZBG6 (faixa paga); `Health-Check-Option-AWS` SKU T9BUZ8SXFA6XMDPT | 1 health check + 1 opção | 1 health check + 1 opção | US$ 1,5000 | US$ 1,5000 |
| Alarmes CloudWatch (fixo: 8) | US$ 0,10 por alarme-mês | `AmazonCloudWatch` `usagetype=CW:AlarmMonitorUsage` `regionCode=us-east-1` SKU EVETVUGEN3MUTMXM | 8 alarmes | 8 alarmes | US$ 0,8000 | US$ 0,8000 |
| Logs da `novapay-payouts` (640 B por payout, teto; entrada + 12 meses guardados) | US$ 0,50 por GB; US$ 0,03 por GB-mês | SKUs GHRXAWYBWDN7X39F, 6K9ADYQAHV5KX9KZ | 0,0874 GB + 1,05 GB guardados | 0,8739 GB + 10,49 GB guardados | US$ 0,0752 | US$ 0,7515 |
| Route 53: zona hospedada (registros de failover da API) | US$ 0,50 por zona-mês | `AmazonRoute53` `usagetype=HostedZone` SKU KVPGEJE88UW8S779 | 1 zona | 1 zona | US$ 0,5000 | US$ 0,5000 |
| Secrets Manager `novapay-agent-key` (fixo) | US$ 0,40 por segredo-mês + US$ 0,05 por 10.000 chamadas | `AWSSecretsManager` `usagetype=USE1-AWSSecretsManager-Secrets` SKU BJ3PQ9BYGU6P632F; `USE1-AWSSecretsManagerAPIRequest` SKU 4MDZ5VNEJPMUTG9B | 1 segredo + 14 chamadas | 1 segredo + 14 chamadas | US$ 0,4001 | US$ 0,4001 |
| Lambda `novapay-status` + API do CloudWatch (fixo) | GB-s e chamadas como acima; CloudWatch US$ 0,01 por 1.000 | SKUs 72SBSFWPMDTH8S3J, K7BX6567RJ67A2KE; `AmazonCloudWatch` `usagetype=CW:Requests` SKU UTXVGKBT732UDP5N | 8.760 chamadas; 4.806 GB-s; 26.280 chamadas CloudWatch | 8.760 chamadas; 4.806 GB-s; 26.280 chamadas CloudWatch | US$ 0,3286 | US$ 0,3286 |
| Transferência us-east-1 -> us-west-2 (replicação) | US$ 0,02 por GB | `AWSDataTransfer` `usagetype=USE1-USW2-AWS-Out-Bytes` SKU XGXYRYWGNXSSEUVT | 0,8647 GB | 8,65 GB | US$ 0,0173 | US$ 0,1729 |
| S3: LIST no cofre de backups + leitura da política dos recibos (fixo) | US$ 0,005 por 1.000 LIST; US$ 0,004 por 10.000 | SKUs E9YHNFENF4XQBZR6, ZWQ6Q48CRJXX4FXE | 8.760 LIST + 8.760 outras | 8.760 LIST + 8.760 outras | US$ 0,0473 | US$ 0,0473 |
| Robô de tráfego: agendador + 72 chamadas/dia à Lambda (fixo) | US$ 1,00 por milhão + Lambda como acima | `AWSEvents` `usagetype=USE1-ScheduledInvocation` SKU UYXR5PNB8BYSVPGV (faixa paga); SKUs Lambda acima | 2.190 execuções | 2.190 execuções | US$ 0,0266 | US$ 0,0266 |
| Relógio da página de status (fixo) | US$ 1,00 por milhão (faixa paga) | `AWSEvents` `usagetype=USE1-ScheduledInvocation` SKU UYXR5PNB8BYSVPGV | 8.760 execuções | 8.760 execuções | US$ 0,0088 | US$ 0,0088 |
| CloudFront: envio para a origem | US$ 0,02 por GB | `AmazonCloudFront` `usagetype=US-DataTransfer-Out-OBytes` SKU AGSZEF5XC2MG4FUH | 0,0180 GB | 0,1800 GB | US$ 0,0004 | US$ 0,0036 |
| Logs do status e da plataforma (fixo) | US$ 0,50 por GB entrada; US$ 0,03 por GB-mês | SKUs GHRXAWYBWDN7X39F, 6K9ADYQAHV5KX9KZ | 0,0045 GB entrada + 0,0007 GB guardados | 0,0045 GB entrada + 0,0007 GB guardados | US$ 0,0023 | US$ 0,0023 |
| Lambda `novapay-payouts`: chamadas (lotes de 1.000 + 1 divisora) | US$ 0,20 por milhão | `AWSLambda` `usagetype=Request-ARM` SKU K7BX6567RJ67A2KE | 6 por noite = 182,50 | 50 por noite = 1.521 | US$ 0,0000 | US$ 0,0003 |
| Lambda `novapay-platform` (fixo) | como acima | SKUs 72SBSFWPMDTH8S3J, K7BX6567RJ67A2KE | 9,83 GB-s + 5 chamadas | 9,83 GB-s + 5 chamadas | US$ 0,0001 | US$ 0,0001 |
| Relógio dos payouts 18:00 CT (Scheduler) | US$ 1,00 por milhão (faixa paga) | `AWSEvents` `usagetype=USE1-ScheduledInvocation` SKU UYXR5PNB8BYSVPGV | 30,42 execuções | 30,42 execuções | US$ 0,0000 | US$ 0,0000 |
| Fila de erros (DLQ, SQS padrão): vazia numa noite normal | US$ 0,40 por milhão | `AWSQueueService` `usagetype=Requests-RBP` `regionCode=us-east-1` SKU 8RN6B8U4MERHRXP3 | 0 mensagens | 0 mensagens | US$ 0,0000 | US$ 0,0000 |
| us-east-1: escrita de `novapay-payments` vira rWRU (no lugar de WRU, mesmo preço) | US$ 0,625 por milhão de rWRU | `AmazonDynamoDB` `usagetype=ReplWriteRequestUnits` `regionCode=us-east-1` SKU 3XWM5KJM296GT93W | 2.281.253 rWRU no lugar de WRU: diferença | 22.812.525 rWRU no lugar de WRU: diferença | US$ 0,0000 | US$ 0,0000 |
| Route 53: consultas DNS (registro alias) | US$ 0 (alias) | `AmazonRoute53` `usagetype=Intra-AWS-DNS-Queries` SKU SJ2RJA9FC4AMHVM9 | alias | alias | US$ 0,0000 | US$ 0,0000 |
| SÓ NO PAPEL · API Gateway us-west-2 (parada) | US$ 1,00 por milhão | `AmazonApiGateway` `usagetype=USW2-ApiGatewayHttpRequest` SKU 3SQQ3927Z9JFR3Z7 | 0 requisições num dia normal | 0 requisições num dia normal | US$ 0,0000 | US$ 0,0000 |
| SÓ NO PAPEL · Lambda `novapay-checkout` us-west-2 (parada) | US$ 0,0000133334 por GB-s; US$ 0,20 por milhão | `AWSLambda` `usagetype=USW2-Lambda-GB-Second-ARM` SKU T3BEHFG5V4TZDT76; `USW2-Request-ARM` SKU 6SKZPR8753NAAQ4W | 0 chamadas num dia normal | 0 chamadas num dia normal | US$ 0,0000 | US$ 0,0000 |
| **Total** | | | | | **US$ 101,56** | **US$ 936,74** |

**Nota, fora do total: um dia de failover.** Se us-east-1 cair um dia inteiro em 10×, us-west-2 atende ~750.000 pagamentos: ~US$ 10,04 de API Gateway, Lambda e escritas (tabela + índice) lá, e quase o mesmo valor **deixa** de ser gasto em us-east-1. O total do mês quase não muda.

**Nota, fora do total: cópia inicial da réplica.** Criar a réplica copia a tabela inteira uma vez (escritas replicadas + transferência). É um custo de uma vez, não por mês, e não está na tabela.

## Opção (d) (c) + NovaPay inteira em us-west-2

Pedido da Dana em 2026-12-16 (`options/d/diagram.py:10-12`): a (c), mais a NovaPay inteira em us-west-2, com os
payouts. Parte das mesmas linhas da (c); as linhas da réplica só de `novapay-payments` e a Lambda `novapay-checkout`
dão lugar às linhas abaixo, para as 4 tabelas e os recibos. Ordenada da mais cara para a mais barata em 10×.

**Premissas próprias da (d)** (OK de 2026-12-16; a confirmar com a Dana e a Mei Chen):
- **Ativo-passivo:** us-east-1 roda tudo num dia normal. As Lambdas e a API de us-west-2 ficam paradas (US$ 0), e o
  relógio de payouts de lá fica DESLIGADO até o failover (`options/d/diagram.py:17-18`).
- **Tabelas globais:** cada item gravado nas 4 tabelas (pagamento ou estorno + razão; payout + razão) vira 1 rWRU em
  us-west-2, mais 1 WRU do índice `by_merchant` da réplica. Bytes por item: `describe-table` de 2026-12-16 (como na (c)).
- **Recibos:** a replicação do S3 grava 1 PUT por recibo em us-west-2 e guarda 12 meses lá; a cópia passa pela
  transferência entre regiões.
- **Região:** us-west-2, a mesma da (c) (`options/c/diagram.py:14`). SÓ NO PAPEL (`POLICY.md` seção 1).

| Peça | Preço unitário | Fonte (Price List) | Quantidade 1× | Quantidade 10× | US$/mês 1× | US$/mês 10× |
|---|---|---|---|---|---|---|
| Lambda `novapay-api` (arm64, 256 MB): computação | US$ 0,0000133334 por GB-s (faixa 1) | `AWSLambda` `usagetype=Lambda-GB-Second-ARM` `regionCode=us-east-1` SKU 72SBSFWPMDTH8S3J | 2.294.940 chamadas x 3,279 s x 0,25 GB = 1.881.277 GB-s | 22.949.400 chamadas x 3,279 s x 0,25 GB = 18.812.771 GB-s | US$ 25,0838 | US$ 250,8382 |
| S3 recibos: gravação (PUT) | US$ 0,005 por 1.000 | `AmazonS3` `usagetype=Requests-Tier1` `regionCode=us-east-1` SKU E9YHNFENF4XQBZR6 | 2.281.253 PUT | 22.812.525 PUT | US$ 11,4063 | US$ 114,0626 |
| CloudFront: requisições HTTPS | US$ 0,01 por 10.000 | `AmazonCloudFront` `usagetype=US-Requests-Tier2-HTTPS` SKU NPFD6SEH9MXS8M4J | 11.406.263 requisições (5 por pagamento) | 114.062.625 requisições (5 por pagamento) | US$ 11,4063 | US$ 114,0626 |
| SÓ NO PAPEL · S3 us-west-2: cópia dos recibos (replicação = 1 PUT por recibo) | US$ 0,005 por 1.000 | `AmazonS3` `usagetype=USW2-Requests-Tier1` `regionCode=us-west-2` SKU D4PMUVH6F64HK2D6 | 2.281.253 PUT | 22.812.525 PUT | US$ 11,4063 | US$ 114,0626 |
| CloudFront: saída para a internet (EUA) | US$ 0,085 por GB (primeiros 10 TB) | `AmazonCloudFront` `usagetype=US-DataTransfer-Out-Bytes` SKU GV2WFGX37Q9PDSHF | 124,64 GB | 1.246 GB | US$ 10,5943 | US$ 105,9428 |
| DynamoDB: armazenamento (12º mês, 12 meses acumulados; 4 tabelas + índices `by_merchant`) | US$ 0,25 por GB-mês (faixa paga) | `AmazonDynamoDB` `usagetype=TimedStorage-ByteHrs` `regionCode=us-east-1` SKU F3E2EDSYC6ZNW7XP | 39,77 GB | 397,75 GB | US$ 9,9437 | US$ 99,4370 |
| SÓ NO PAPEL · DynamoDB us-west-2: réplica das 4 tabelas (12 meses, tabelas + índices) | US$ 0,25 por GB-mês (faixa paga) | `AmazonDynamoDB` `usagetype=USW2-TimedStorage-ByteHrs` `regionCode=us-west-2` SKU UNCJFSHZ2ZQGDPJV | 39,77 GB | 397,75 GB | US$ 9,9437 | US$ 99,4370 |
| DynamoDB: escritas do Checkout (pagamento ou estorno + razão, cada um com índice = 4 WRU) | US$ 0,625 por milhão de WRU | `AmazonDynamoDB` `usagetype=WriteRequestUnits` `regionCode=us-east-1` SKU FGXVD96DKJMUASY3 | 9.179.760 WRU | 91.797.601 WRU | US$ 5,7374 | US$ 57,3735 |
| SÓ NO PAPEL · DynamoDB us-west-2: escrita replicada (1 rWRU por item das 4 tabelas) | US$ 0,625 por milhão de rWRU | `AmazonDynamoDB` `usagetype=USW2-ReplWriteRequestUnits` `regionCode=us-west-2` SKU 3VHHM5XHVVVUCGAJ | 4.883.097 rWRU | 48.830.970 rWRU | US$ 3,0519 | US$ 30,5194 |
| SÓ NO PAPEL · DynamoDB us-west-2: índices `by_merchant` das réplicas (1 WRU por item) | US$ 0,625 por milhão de WRU | `AmazonDynamoDB` `usagetype=USW2-WriteRequestUnits` `regionCode=us-west-2` SKU 4G4G98VBTENWGY5R | 4.883.097 WRU | 48.830.970 WRU | US$ 3,0519 | US$ 30,5194 |
| API Gateway HTTP API: requisições | US$ 1,00 por milhão (primeiros 300 M) | `AmazonApiGateway` `usagetype=USE1-ApiGatewayHttpRequest` SKU FC2TWT2UEPTBKVBX | 2.294.940 requisições | 22.949.400 requisições | US$ 2,2949 | US$ 22,9494 |
| EventBridge: 1 evento por pagamento ou estorno | US$ 1,00 por milhão | `AWSEvents` `usagetype=USE1-Event-64K-Chunks` `operation=PutEvents` SKU ZA92ERYNKX457AJD | 2.294.940 eventos | 22.949.400 eventos | US$ 2,2949 | US$ 22,9494 |
| S3 recibos: leitura pelo link (PREMISSA: 1 por pagamento) | US$ 0,004 por 10.000 GET | `AmazonS3` `usagetype=Requests-Tier2` `regionCode=us-east-1` SKU ZWQ6Q48CRJXX4FXE | 2.281.253 GET | 22.812.525 GET | US$ 0,9125 | US$ 9,1250 |
| S3 recibos: armazenamento (12 meses acumulados) | US$ 0,023 por GB-mês | `AmazonS3` `usagetype=TimedStorage-ByteHrs` `regionCode=us-east-1` SKU WP9ANXZGBYYSGJEA | 31,66 GB | 316,65 GB | US$ 0,7283 | US$ 7,2829 |
| SÓ NO PAPEL · S3 us-west-2: guarda dos recibos (12 meses acumulados) | US$ 0,023 por GB-mês (primeiros 50 TB) | `AmazonS3` `usagetype=USW2-TimedStorage-ByteHrs` `regionCode=us-west-2` SKU Z3FQZG73HYSPVABR | 31,66 GB | 316,65 GB | US$ 0,7283 | US$ 7,2829 |
| Logs da `novapay-api`: entrada | US$ 0,50 por GB | `AmazonCloudWatch` `usagetype=USE1-VendedLog-Bytes` SKU GHRXAWYBWDN7X39F | 1,37 GB | 13,68 GB | US$ 0,6839 | US$ 6,8395 |
| Logs da `novapay-api`: guarda (sem retenção, 12 meses, tamanho cru = teto) | US$ 0,03 por GB-mês | `AmazonCloudWatch` `usagetype=USE1-TimedStorage-ByteHrs` SKU 6K9ADYQAHV5KX9KZ | 16,41 GB | 164,15 GB | US$ 0,4924 | US$ 4,9244 |
| Lambda `novapay-api`: chamadas | US$ 0,20 por milhão | `AWSLambda` `usagetype=Request-ARM` `regionCode=us-east-1` SKU K7BX6567RJ67A2KE | 2.294.940 chamadas | 22.949.400 chamadas | US$ 0,4590 | US$ 4,5899 |
| Lambda `novapay-payouts` (arm64, 512 MB): computação (0,436 s por payout = teto) | US$ 0,0000133334 por GB-s | `AWSLambda` `usagetype=Lambda-GB-Second-ARM` `regionCode=us-east-1` SKU 72SBSFWPMDTH8S3J | 31.961 GB-s | 319.607 GB-s | US$ 0,4261 | US$ 4,2614 |
| DynamoDB dos payouts: payout + razão com índice (4 WRU) + 1 RRU de consulta por lojista | US$ 0,625/M WRU; US$ 0,125/M RRU | `AmazonDynamoDB` `usagetype=WriteRequestUnits` SKU FGXVD96DKJMUASY3; `ReadRequestUnits` SKU 4W4ZMC46EHE8XTTZ | 586.434 WRU + 146.608 RRU | 5.864.340 WRU + 1.466.085 RRU | US$ 0,3848 | US$ 3,8485 |
| Orçamento US$ 50 com ações (fixo) | US$ 0,10 por orçamento-dia (faixa paga) | `AWSBudgets` `usagetype=ActionEnabledBudgetsUsage` SKU H8ZKA3NDUDG5HWHM | 1 x 30,42 dias | 1 x 30,42 dias | US$ 3,0417 | US$ 3,0417 |
| CloudFront Functions (`novapay-rewrite`) | US$ 0,10 por milhão (faixa paga) | `AmazonCloudFront` `usagetype=Executions-CloudFrontFunctions` SKU QAZUUEJG8GARJCET | 3.041.670 execuções | 30.416.700 execuções | US$ 0,3042 | US$ 3,0417 |
| Saída dos recibos para a internet (S3 direto) | US$ 0,09 por GB (primeiros 10 TB) | `AWSDataTransfer` `usagetype=DataTransfer-Out-Bytes` `fromRegionCode=us-east-1` SKU HQEH3ZWJVT46JHRG | 2,64 GB | 26,39 GB | US$ 0,2375 | US$ 2,3749 |
| Tráfego do health check na API de us-east-1 (API Gateway + Lambda 2 ms + logs) | US$ 1,00/M req; US$ 0,0000133334/GB-s; US$ 0,20/M; US$ 0,50/GB | SKUs FC2TWT2UEPTBKVBX, 72SBSFWPMDTH8S3J, K7BX6567RJ67A2KE, GHRXAWYBWDN7X39F | 1.401.602 checagens | 1.401.602 checagens | US$ 2,1090 | US$ 2,1090 |
| Route 53: health check HTTPS da API de us-east-1 (failover do POST) | US$ 0,50 + US$ 1,00 (opção HTTPS) por mês | `AmazonRoute53` `usagetype=Health-Check-AWS` SKU URRRFRNVRT3XZBG6 (faixa paga); `Health-Check-Option-AWS` SKU T9BUZ8SXFA6XMDPT | 1 health check + 1 opção | 1 health check + 1 opção | US$ 1,5000 | US$ 1,5000 |
| Alarmes CloudWatch (fixo: 8) | US$ 0,10 por alarme-mês | `AmazonCloudWatch` `usagetype=CW:AlarmMonitorUsage` `regionCode=us-east-1` SKU EVETVUGEN3MUTMXM | 8 alarmes | 8 alarmes | US$ 0,8000 | US$ 0,8000 |
| Transferência us-east-1 -> us-west-2 (tabelas globais + recibos) | US$ 0,02 por GB | `AWSDataTransfer` `usagetype=USE1-USW2-AWS-Out-Bytes` SKU XGXYRYWGNXSSEUVT | 3,84 GB | 38,41 GB | US$ 0,0768 | US$ 0,7682 |
| Logs da `novapay-payouts` (640 B por payout, teto; entrada + 12 meses guardados) | US$ 0,50 por GB; US$ 0,03 por GB-mês | SKUs GHRXAWYBWDN7X39F, 6K9ADYQAHV5KX9KZ | 0,0874 GB + 1,05 GB guardados | 0,8739 GB + 10,49 GB guardados | US$ 0,0752 | US$ 0,7515 |
| Route 53: zona hospedada (registros de failover da API) | US$ 0,50 por zona-mês | `AmazonRoute53` `usagetype=HostedZone` SKU KVPGEJE88UW8S779 | 1 zona | 1 zona | US$ 0,5000 | US$ 0,5000 |
| Secrets Manager `novapay-agent-key` (fixo) | US$ 0,40 por segredo-mês + US$ 0,05 por 10.000 chamadas | `AWSSecretsManager` `usagetype=USE1-AWSSecretsManager-Secrets` SKU BJ3PQ9BYGU6P632F; `USE1-AWSSecretsManagerAPIRequest` SKU 4MDZ5VNEJPMUTG9B | 1 segredo + 14 chamadas | 1 segredo + 14 chamadas | US$ 0,4001 | US$ 0,4001 |
| Lambda `novapay-status` + API do CloudWatch (fixo) | GB-s e chamadas como acima; CloudWatch US$ 0,01 por 1.000 | SKUs 72SBSFWPMDTH8S3J, K7BX6567RJ67A2KE; `AmazonCloudWatch` `usagetype=CW:Requests` SKU UTXVGKBT732UDP5N | 8.760 chamadas; 4.806 GB-s; 26.280 chamadas CloudWatch | 8.760 chamadas; 4.806 GB-s; 26.280 chamadas CloudWatch | US$ 0,3286 | US$ 0,3286 |
| S3: LIST no cofre de backups + leitura da política dos recibos (fixo) | US$ 0,005 por 1.000 LIST; US$ 0,004 por 10.000 | SKUs E9YHNFENF4XQBZR6, ZWQ6Q48CRJXX4FXE | 8.760 LIST + 8.760 outras | 8.760 LIST + 8.760 outras | US$ 0,0473 | US$ 0,0473 |
| Robô de tráfego: agendador + 72 chamadas/dia à Lambda (fixo) | US$ 1,00 por milhão + Lambda como acima | `AWSEvents` `usagetype=USE1-ScheduledInvocation` SKU UYXR5PNB8BYSVPGV (faixa paga); SKUs Lambda acima | 2.190 execuções | 2.190 execuções | US$ 0,0266 | US$ 0,0266 |
| Relógio da página de status (fixo) | US$ 1,00 por milhão (faixa paga) | `AWSEvents` `usagetype=USE1-ScheduledInvocation` SKU UYXR5PNB8BYSVPGV | 8.760 execuções | 8.760 execuções | US$ 0,0088 | US$ 0,0088 |
| CloudFront: envio para a origem | US$ 0,02 por GB | `AmazonCloudFront` `usagetype=US-DataTransfer-Out-OBytes` SKU AGSZEF5XC2MG4FUH | 0,0180 GB | 0,1800 GB | US$ 0,0004 | US$ 0,0036 |
| Logs do status e da plataforma (fixo) | US$ 0,50 por GB entrada; US$ 0,03 por GB-mês | SKUs GHRXAWYBWDN7X39F, 6K9ADYQAHV5KX9KZ | 0,0045 GB entrada + 0,0007 GB guardados | 0,0045 GB entrada + 0,0007 GB guardados | US$ 0,0023 | US$ 0,0023 |
| Lambda `novapay-payouts`: chamadas (lotes de 1.000 + 1 divisora) | US$ 0,20 por milhão | `AWSLambda` `usagetype=Request-ARM` SKU K7BX6567RJ67A2KE | 6 por noite = 182,50 | 50 por noite = 1.521 | US$ 0,0000 | US$ 0,0003 |
| Lambda `novapay-platform` (fixo) | como acima | SKUs 72SBSFWPMDTH8S3J, K7BX6567RJ67A2KE | 9,83 GB-s + 5 chamadas | 9,83 GB-s + 5 chamadas | US$ 0,0001 | US$ 0,0001 |
| Relógio dos payouts 18:00 CT (Scheduler) | US$ 1,00 por milhão (faixa paga) | `AWSEvents` `usagetype=USE1-ScheduledInvocation` SKU UYXR5PNB8BYSVPGV | 30,42 execuções | 30,42 execuções | US$ 0,0000 | US$ 0,0000 |
| Fila de erros (DLQ, SQS padrão): vazia numa noite normal | US$ 0,40 por milhão | `AWSQueueService` `usagetype=Requests-RBP` `regionCode=us-east-1` SKU 8RN6B8U4MERHRXP3 | 0 mensagens | 0 mensagens | US$ 0,0000 | US$ 0,0000 |
| Route 53: consultas DNS (registro alias) | US$ 0 (alias) | `AmazonRoute53` `usagetype=Intra-AWS-DNS-Queries` SKU SJ2RJA9FC4AMHVM9 | alias | alias | US$ 0,0000 | US$ 0,0000 |
| SÓ NO PAPEL · API Gateway us-west-2 (parada) | US$ 1,00 por milhão | `AmazonApiGateway` `usagetype=USW2-ApiGatewayHttpRequest` SKU 3SQQ3927Z9JFR3Z7 | 0 requisições num dia normal | 0 requisições num dia normal | US$ 0,0000 | US$ 0,0000 |
| us-east-1: escritas das 4 tabelas viram rWRU (no lugar de WRU, mesmo preço) | US$ 0,625 por milhão de rWRU | `AmazonDynamoDB` `usagetype=ReplWriteRequestUnits` `regionCode=us-east-1` SKU 3XWM5KJM296GT93W | 4.883.097 rWRU no lugar de WRU: diferença | 48.830.970 rWRU no lugar de WRU: diferença | US$ 0,0000 | US$ 0,0000 |
| SÓ NO PAPEL · Lambdas `novapay-api` e `novapay-payouts` us-west-2 (paradas) | US$ 0,0000133334 por GB-s; US$ 0,20 por milhão | `AWSLambda` `usagetype=USW2-Lambda-GB-Second-ARM` SKU T3BEHFG5V4TZDT76; `USW2-Request-ARM` SKU 6SKZPR8753NAAQ4W | 0 chamadas num dia normal | 0 chamadas num dia normal | US$ 0,0000 | US$ 0,0000 |
| SÓ NO PAPEL · Relógio dos payouts us-west-2 (DESLIGADO até o failover) | US$ 1,00 por milhão (faixa paga) | `AWSEvents` `usagetype=USW2-ScheduledInvocation` SKU QNGCFAB5SW8AUQEB | 0 execuções (desligado) | 0 execuções (desligado) | US$ 0,0000 | US$ 0,0000 |
| **Total** | | | | | **US$ 120,49** | **US$ 1.126,01** |

**Nota, fora do total: um dia de failover.** Como na (c), o que us-west-2 gasta num dia de failover deixa de ser
gasto em us-east-1. O total do mês quase não muda.

**Nota, fora do total: cópia inicial.** Ligar as tabelas globais e a replicação do S3 copia o que já existe uma vez
(escritas replicadas, PUTs e transferência). É um custo de uma vez, não por mês.

## Correções em relação ao rascunho de `options/_common.py` e dos `diagram.py`

Os rascunhos de preço desenhados nos PNGs **não foram mudados** e ficam diferentes desta tabela:
1. Boot contado 2× (`options/a/diagram.py:125`): aqui, 5 + rodada + 20,5 min.
2. Rodada em 10× = 360 min (`10x-brief.md:18`), não 35 × 10 = 350 (`options/a/diagram.py:124`).
3. Alarme idle-stop: entra a métrica de fim de rodada na (a).
4. Payouts pela API na (a) usam 0,436 s por chamada, não 3,279 s (`options/a/diagram.py:130`). O comentário de "cold start" (`_common.py:232`) não se confirma na medição.
5. (a) com 1 payout por lojista; o 2× vai na nota fora do total.
6. Base do Financeiro mantida, marcada "a confirmar com a Dana".
7. Armazenamento: 12º mês com 12 meses acumulados, não só um mês de dados novos (`_common.py:263-264`, `options/c/diagram.py:120`).
8. Leitura do payout: 1 RRU por lojista (Query), não 0,5 RRU por pagamento (`options/a/diagram.py:131`, `options/b/diagram.py:116`).
9. (c): a escrita de `novapay-payments` em us-east-1 passa a rWRU (mesmo preço) e o índice da réplica cobra WRU em us-west-2.
10. (c): entram o Route 53 e o tráfego do health check, para o failover do POST funcionar.
11. **Achado novo:** as 4 tabelas têm o índice `by_merchant` (ALL), que dobra escritas e armazenamento. O rascunho não contava o índice.
12. Também entram peças que o rascunho não tinha: guarda dos logs (sem retenção), leitura e saída dos recibos, CloudFront Functions e envio à origem.
