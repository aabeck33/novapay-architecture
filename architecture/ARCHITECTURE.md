# How NovaPay works

Para: **Dana Brooks, CTO** · De: time de Arquitetura e Liderança · 2026-12-14

![NovaPay: como um pagamento anda pela AWS](novapay.png)

Versão editável: [novapay.drawio](novapay.drawio) (abre no draw.io). Desenho de 2026-12-14, conta `890364039232`,
região `us-east-1`. Fizemos tudo **só lendo a conta** (comandos describe/get/list). Cada caixa vem de um comando
que está anotado em `SOURCES` no arquivo [diagram.py](diagram.py). Texto vermelho no desenho = risco.

## Como um pagamento passa pelo sistema

Exemplo: um cliente compra um café na Bean & Bloom Coffee.

1. **O celular abre a página de pagamento.** O cliente abre `/pay`. Quem responde é a **CDN** (rede que entrega o
   site perto do cliente), o CloudFront `E2YB5ID3OIR5GS`. As páginas ficam no S3 `novapay-web-890364039232`
   (fonte: Output `BuyACoffee` da stack `novapay`; `cloudfront get-distribution-config`).
2. **O pedido entra pela porta da API.** Tudo que começa com `/api/` vai para o API Gateway `bz90swxuzg`, na rota
   `ANY /api/{proxy+}`. Essa porta **não pede login** (fonte: `apigatewayv2 get-routes`, AuthorizationType NONE).
3. **O "cérebro" faz a conta.** A porta chama a Lambda `novapay-api` (código que roda só quando é chamado). Ela
   cuida de pagamentos, estornos, repasses e da página de status (fonte: `lambda get-function-configuration`).
4. **O pagamento é gravado duas vezes.** Um registro vai para a tabela `novapay-payments` e outro para o
   livro-razão `novapay-ledger`, a lista de toda a movimentação de dinheiro. As duas são tabelas DynamoDB, um banco
   de dados da AWS (fonte: `dynamodb describe-table`). A API também avisa o barramento de eventos `novapay`, mas
   ninguém está escutando (fonte: `events list-rules`, 0 regras).
5. **O cliente recebe um recibo.** A API grava um recibo HTML no S3 `novapay-receipts-890364039232`. Qualquer
   pessoa que tenha o link consegue ler o recibo (fonte: `s3api get-bucket-policy-status`, IsPublic True).
6. **À noite, o servidor antigo paga o lojista.** Às 17:55, horário de Chicago, o agendador `novapay-wake-legacy`
   liga o servidor EC2 `i-05bff278c47705165` (fonte: `scheduler get-schedule`). Às 18:00, os crons do servidor (tarefas
   com hora marcada) chamam `POST /api/payouts/run` com uma senha fixa no cabeçalho `x-legacy-token`. A API grava o
   repasse em `novapay-payouts` (fonte: `dynamodb get-item`, run_by `legacy-cron`). Cerca de 25,5 minutos depois,
   um alarme desliga o servidor (fonte: CloudTrail, 1.528 s/dia, [PRICES.md](PRICES.md)).
   **Esse servidor é o único caminho do dinheiro até o lojista.** Ele foi feito à mão e está fora da stack.

Nota: quase todo o tráfego de hoje é de teste. O robô `novapay-traffic-robot` chama a Lambda direto a cada
20 minutos: são 72 das ~81 chamadas por dia (fonte: `scheduler get-schedule`; [PRICES.md](PRICES.md)).

## Quanto custa

**US$ 5,52 por mês (552 centavos)** a preço de tabela. É a soma das 26 peças pagas de [PRICES.md](PRICES.md).

As 3 peças mais caras:

| Peça | US$/mês | Fonte do preço |
|---|---|---|
| Orçamento de US$ 50 com 2 ações de bloqueio automático (`novapay-budget`) | 3,04 | SKU H8ZKA3NDUDG5HWHM |
| 8 alarmes CloudWatch `novapay-*` | 0,80 | SKU EVETVUGEN3MUTMXM |
| Disco de 8 GiB do servidor antigo (`vol-08bcfc332922a2cb9`), cobrado mesmo com o servidor desligado | 0,64 | SKU JG3KUJMBRGHV3N8G |

**Premissas:** preço cheio da tabela da AWS, sem nenhum desconto de free tier (a cota grátis da AWS), e uso medido em
poucos dias, porque a stack existe desde 2026-12-09 (fonte: [PRICES.md](PRICES.md)).
Com as cotas grátis, a fatura real deve ficar perto de **US$ 1,28 por mês + impostos**. De 1 a 14/12, a conta
custou US$ 0,22 (fonte: `ce get-cost-and-usage` e `novapay status`, em [PRICES.md](PRICES.md)). Com 10 vezes o
tráfego, o total iria para cerca de US$ 5,94 (fonte: [PRICES.md](PRICES.md)). **O dinheiro da AWS não é o
problema. O problema são os riscos abaixo.**

## Riscos

O Markdown do GitHub não tem cor. Por isso, cada risco aparece com 🔴 e o rótulo em negrito. No diagrama, os
mesmos riscos estão em vermelho. As premissas de custo estão no comentário acima de `RISK_COSTS` em
[diagram.py](diagram.py).

🔴 **R1 · Servidor antigo aberto para a internet.**
- **O que é:** por ~26 minutos por dia (1.528 s, CloudTrail), o servidor fica ligado e com as portas 22 (SSH, acesso
  remoto) e 8081 abertas para qualquer endereço (fonte: `ec2 describe-security-groups`, conferido hoje).
- **Quanto custaria:** quem invadir encontra o token do R2. E, se deixar a máquina ocupada, o desligamento
  automático não acontece: até US$ 9,78 por mês (730 h x (US$ 0,0084 + US$ 0,005), SKUs 6U8TKDT6A9WNJNP5 e
  4GQUNXTFWVSGPUZK).

🔴 **R2 · Uma senha fixa libera repasses sem limite.**
- **O que é:** o token fica em texto aberto no servidor (`/etc/novapay`, segundo `legacy/user-data.sh`). A rota não
  pede login (`apigatewayv2 get-routes`). E cada chamada cria um repasse novo, porque o repasse **não é
  idempotente**: chamar duas vezes paga duas vezes (código de `run_payout`, `lambda get-function`). Hoje, dois crons
  já pagam em dobro toda noite: US$ 2.230,71 (223.071 centavos) a mais de 07 a 13/12 (fonte: `GET /api/payouts`,
  igual ao `/api/status`).
- **Quanto custaria:** cada chamada a mais gera um repasse de US$ 151,19 a US$ 469,09. Hoje seria US$ 261,80, ou
  26.180 centavos (fonte: `GET /api/payouts`, `next_payout`).

🔴 **R3 · Quando algo dá errado, ninguém fica sabendo.**
- **O que é:** 7 dos 8 alarmes não avisam ninguém (`cloudwatch describe-alarms`), e a API não tem alarme
  (`/api/status`). A conta não tem CloudTrail, o registro de quem fez o quê (`cloudtrail describe-trails` = 0). A API
  não tem access log (`apigatewayv2 get-stages`). O disco não tem cópia (`ec2 describe-snapshots` = 0), e o último
  backup foi há 44 dias (heartbeat SSM).
- **Quanto custaria:** um erro como o repasse em dobro continua sem ninguém ver. Custa ~US$ 318,67 por dia
  (223.071 / 7 = 31.867 centavos) e ~US$ 9.692,88 por mês (x 30,4167 dias). O diagrama arredonda para ~US$ 9.693
  (fonte: `GET /api/payouts`).

🔴 **R4 · Se o servidor antigo cair, o lojista não recebe.**
- **O que é:** existe um servidor só, feito à mão, em uma única zona (us-east-1a). Não há auto scaling (grupo que
  substitui a máquina sozinho) nem cópia. Se ele não ligar às 17:55, ou se o disco encher (está 93% cheio), o
  repasse daquela noite não sai. Depois, nenhum código paga o dia perdido: `run_payout` só soma o dia de hoje, e o
  cron não roda o que perdeu (fonte: código de `run_payout`; `ec2 describe-instances`; heartbeat SSM).
- **Quanto custaria:** cada noite sem repasse deixa de US$ 151,19 a US$ 469,09 sem pagar ao lojista (média
  ~US$ 318,67), até alguém pagar à mão (fonte: `GET /api/payouts`).

🔴 **A1 · A API perde 1 centavo em alguns pagamentos.**
- **O que é:** a API converte o preço com `int(price * 100)` usando número decimal, o que a POLICY.md seção 4 proíbe.
  Por isso, 33 de 200 pagamentos ficam com 1 centavo a menos (fonte: `GET /api/payments`; código de `create_payment`).
- **Quanto custaria:** ~US$ 3,66 por mês a menos para os lojistas (73 pagamentos/dia x 30,4167 dias x 16,5% =
  ~366 centavos; fonte: [PRICES.md](PRICES.md) e `GET /api/payments`).

O diagrama mostra outros pontos em vermelho, sem código: recibos públicos, tabelas DynamoDB sem backup contínuo
(PITR) e parâmetros SSM sem dono.

## O que recomendamos olhar primeiro

A lista vai do maior impacto para o menor. **Não fizemos nenhuma mudança:** cada item precisa do OK do time dono
(POLICY.md seção 6).

1. **Trocar o token e fazer o repasse pagar uma vez só por dia, mesmo que seja chamado duas vezes**
   (idempotente). Isso fecha o R2 e o pagamento em dobro de hoje. Dona: **Mei Chen**, Payments.
2. **Fechar as portas 22 e 8081 para a internet** (R1). Dono: **Sam Okafor**, Security.
3. **Fazer os alarmes avisarem alguém.** Criar um alarme de "nenhum repasse até 18:15", tirar um snapshot (cópia)
   do disco e limpar o log de debug que enche o disco (R3, R4). Dona: **Priya Raman**, Infra & Operations.
4. **Ligar o CloudTrail e o access log da API**, para saber quem fez o quê (R3). Dono: **Luis Ortega**,
   Cloud & DevOps.
5. **Tirar os detalhes das falhas da página pública `/status`.** Hoje ela mostra a qualquer pessoa onde estão os
   pontos fracos. Dono: **Sam Okafor**, Security.

## O que ainda não sabemos

- **Se a página admin e o login de root estão ligados no servidor.** O heartbeat diz 0 para os dois, mas só dá para
  confirmar com a máquina ligada (R1 está marcado "a confirmar").
- **GuardDuty, Security Hub, Config, WAF e auto scaling:** a consulta deu acesso negado para o nosso usuário.
- **Quanto tempo leva para perceber uma falha e refazer o servidor.** Hoje é só estimativa: 1 a 4 h de trabalho,
  mais ~1 dia útil para alguém notar (comentário de `RISK_COSTS`). Nunca foi medido.
- **Quanto um incidente custa fora da AWS:** multa, perda de cliente e tempo da equipe. Os valores acima contam só o
  dinheiro pago a mais ou não pago.
- **Se a role (permissão) que roda em produção é igual à do template da stack.** Lemos o template, não a política
  em uso.
- **Para onde vai o backup.** O script `backup.sh` do servidor envia para `s3://novapay-backups-old`, um bucket que
  não existe (NoSuchBucket). O cofre `novapay-backups-890364039232` está vazio. Não sabemos o que deveria estar lá.
- **Se os recibos públicos são de propósito.** Qualquer pessoa com o link lê o recibo, e ninguém declarou se isso foi
  decidido (Sam Okafor).
- **Por que o barramento de eventos existe.** A API publica ~74 eventos por dia, mas não há nenhuma regra que os
  receba (`events list-rules`; [PRICES.md](PRICES.md)). Pode ser algo que ficou pela metade.
- **Quem é dono dos parâmetros SSM** `/novapay/legacy/heartbeat` e `/novapay/module`. Eles estão fora da stack e sem
  tag.
- **O que acontece se o despertador falhar.** O agendador tenta de novo por até 24 h, mas não tem fila de erros
  nem alerta (comentário de `RISK_COSTS`).
- **Se o tráfego real é parecido com o do robô de teste.** Os números de uso vêm de cerca de 5 dias, quase todos de
  tráfego de teste.
