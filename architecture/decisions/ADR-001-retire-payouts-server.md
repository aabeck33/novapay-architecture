# ADR-001: Aposentar o servidor antigo de payouts

Data: 2026-12-16 · Para: Dana Brooks, CTO · De: time de Architecture & Leadership · Base: `architecture/specs/10x-spec.md`

## Contexto

A NovaPay espera 10× mais lojistas, de 4.820 para 48.200 (`10x-brief.md:7`, `:13`), e todo lojista precisa receber o payout toda noite, da rodada das 18:00 CT até as 22:00 CT (`10x-brief.md:16`, `:30`; resposta 2 da Dana, 2026-12-16, `10x-spec.md:28-29`).
Hoje esses payouts passam por um único servidor antigo, o `novapay-payouts-legacy`: se ele morrer, ninguém recebe (`10x-brief.md:24-26`), e em 10× a rodada levaria ~6 h (`10x-brief.md:18`), com teto de US$ 3.000/mês (resposta 1 da Dana, `10x-spec.md:26-27`).

## Opções

- **(a) Servidor antigo maior (t4g.small):** US$ 89,46/mês em 1× e US$ 844,23/mês em 10× (`PRICES-1x-10x.md:38`).
- **(b) Payouts serverless (Scheduler + Lambda `novapay-payouts`, sem servidor):** US$ 88,12/mês em 1× e US$ 839,31/mês em 10× (`PRICES-1x-10x.md:39`).
- **(c) A (b) + Checkout em us-west-2:** US$ 101,56/mês em 1× e US$ 936,74/mês em 10× (`PRICES-1x-10x.md:40`).

## Recomendação

Recomendamos a **opção (b)**: aposentar o servidor e levar os payouts para o lado serverless.

- **Fecha os riscos do servidor.** Sem máquina, some o ponto único numa zona só (R4, `ARCHITECTURE.md:81-87`), somem as
  portas 22 e 8081 abertas para a internet (R1, `ARCHITECTURE.md:57-62`) e somem o token fixo, a rota sem login e os
  2 crons que já pagam em dobro (R2, `ARCHITECTURE.md:64-71`; `options/b/diagram.py:101-106`). Só o R2 custa hoje
  ~US$ 318,67 por dia na amostra (`ARCHITECTURE.md:78-79`).
- **Cumpre o horário.** Em 10×, 49 lotes de até 1.000 lojistas, 5 ao mesmo tempo, terminam por volta de **19:13 CT**
  (`options/b/diagram.py:128`), com ~2 h 47 min de folga para refazer lotes (`options/b/diagram.py:129`). Na (a), a
  rodada termina por volta de **00:00 CT**, 2 h depois das 22:00, e servidor maior não acelera porque a CPU máxima é
  1,95% (`options/a/diagram.py:140-143`).
- **É a mais barata em 10×:** US$ 839,31 contra US$ 844,23 da (a) e US$ 936,74 da (c) (`PRICES-1x-10x.md:38-40`), e fica
  dentro do teto de US$ 3.000 (`PRICES-1x-10x.md:39`; `10x-spec.md:26-27`).

**Por que não a (c) agora.** Custa US$ 97,43 a mais por mês que a (b) em 10× (`PRICES-1x-10x.md:42`), quase tudo para a
réplica em us-west-2 (US$ 64,63, `PRICES-1x-10x.md:40`). A segunda região fica **só no papel**, porque o `POLICY.md`
seção 1 permite uma região só (`PRICES-1x-10x.md:29`). E há um conflito aberto: a réplica de `novapay-payments` contra a
frase da spec "Dados e payouts não vão para ela" (`10x-spec.md:30-31`; `options/c/diagram.py:21-26`). A (c) é a (b) mais
uma camada, então pode vir depois, num ADR próprio, sem refazer nada.

## Do que a gente abre mão

- **Proteção do Checkout num dia ruim de us-east-1.** A (b) continua numa região só; um dia sem us-east-1 deixa
  ~US$ 2,0M (1×) / ~US$ 20M (10×) de vendas paradas (`options/c/diagram.py:105`). Isso é o que a (c) compraria.
- **Código novo que mexe com dinheiro.** A Lambda `novapay-payouts` precisa gravar com condição (lojista + data) para ser
  idempotente, e tudo passa pela revisão da Mei Chen (`options/b/diagram.py:47`, `:49`; `10x-spec.md:71-72`).
- **Mudar a stack `novapay`, que tem dono.** O servidor e o despertador nascem da stack; quem tira são Priya Raman
  (servidor) e Luis Ortega (stack), não agentes (`options/b/diagram.py:18-19`; `10x-spec.md:61`).
- **O preço não decide.** A diferença para a (a) é só US$ 4,92 por mês em 10× (`PRICES-1x-10x.md:42`): a escolha é
  por prazo (22:00 CT) e por risco, não por economia.

## Riscos

- **N3 · Payout novo sem idempotência.** Se a condição lojista + data falhar, cada retry paga de novo: ~US$ 2,0M (1×) /
  ~US$ 20M (10×) por noite no pior caso (`options/b/diagram.py:91-92`; `10x-brief.md:15`). Mitigação: escrita
  condicional e revisão da Mei Chen antes de ligar.
- **N4 · Lote que falha sem ninguém ver.** A Lambda para em 15 min, por isso a rodada vai em lotes; um lote perdido deixa
  até 1.000 lojistas sem payout naquela noite (`options/b/diagram.py:93-94`). Em 10×, ~US$ 20M / 48.200 lojistas dá
  ~US$ 415 por lojista, ou ~US$ 415 mil atrasados por lote (conta sobre `10x-brief.md:15-16`). Mitigação: DLQ e o
  alarme "nenhum payout até 19:30" (`options/b/diagram.py:58-59`).
- **N1 · Cota de Lambdas simultâneas.** A conta permite **10** hoje (`options/_common.py:169`, `lambda
  get-account-settings`). Em 10× a API precisa de ~28,5 em média, mais 5 lotes de payout (`PRICES-1x-10x.md:32`). Sem
  cota maior, pagamento recusado vira venda perdida (`options/b/diagram.py:96-97`). Pedir aumento é grátis
  (`PRICES-1x-10x.md:32`) e precisa vir antes do 10×.
- **R3 · Ninguém é avisado.** Os alarmes ainda não avisam ninguém e a conta não tem CloudTrail (`options/b/diagram.py:95`;
  `ARCHITECTURE.md:73-79`): um erro como o pagamento em dobro durou dias e custa ~US$ 318,67 por dia e ~US$ 9.692,88
  por mês na amostra (`ARCHITECTURE.md:78-79`). Os 4 alarmes novos da função são PREMISSA (`options/b/diagram.py:58-59`).
- **A1 · A API perde 1 centavo.** `int(price*100)` errou 33 de 200 pagamentos da amostra; em 10×, ~1 centavo em 16,5%
  deles (`options/b/diagram.py:98`; `options/a/diagram.py:119`). A (b) não mexe no código da API, então o risco fica.

## Status

proposed
