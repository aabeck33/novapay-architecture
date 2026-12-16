# Spec · NovaPay em 10×

Para: **Dana Brooks, CTO** · De: time de Arquitetura e Liderança · 2026-12-16 · Base: `architecture/specs/10x-brief.md`
e as respostas da Dana, 2026-12-16.

## Objetivo
Entregar três opções para a NovaPay em 10×: (a) servidor antigo maior, (b) payouts serverless sem o servidor e
(c) a (b) mais uma segunda região só para o Checkout. Cada uma desenhada e com preço por mês em 1× e em 10×,
com riscos e o que se perde, e uma recomendação para a Dana decidir.

## Contexto
**Números do brief** (métricas do Q3 do Financeiro, `10x-brief.md:20`):

| | Hoje | Em 10× | Fonte |
|---|---|---|---|
| Lojistas ativos | 4.820 | 48.200 | `10x-brief.md:13` |
| Pagamentos por dia | ~75.000 | ~750.000 | `10x-brief.md:14` |
| Dinheiro pago por dia | ~US$ 2,0M | ~US$ 20M | `10x-brief.md:15` |
| Payouts por noite (18:00 CT) | 4.820 | 48.200 | `10x-brief.md:16` |
| Reembolsos por dia | ~450 | ~4.500 | `10x-brief.md:17` |
| Rodada no servidor antigo | ~35 min | ~6 h, se nada mudar | `10x-brief.md:18` |

A nossa conta roda só a Bean & Bloom Coffee como amostra do mesmo desenho (`10x-brief.md:20-21`).

**Perguntas à Dana e respostas, 2026-12-16** (as respostas passam a fazer parte do brief):
1. *Os preços em 10× usam os números do Financeiro ou a amostra × 10?* O orçamento da plataforma em 10× é de até
   **US$ 3.000 por mês**.
2. *Até que horas todo lojista precisa ter recebido?* Todo lojista recebe o payout **até as 22:00, horário Central**,
   também em 10×.
3. *Na (c), a segunda região aceita e grava pagamentos sozinha?* A segunda região é **só para o Checkout**. Dados e
   payouts não vão para ela.

**Premissa de volume (não confirmada diretamente pela Dana):** o preço em 10× usa os volumes do Financeiro
(750.000 pagamentos e 48.200 payouts por dia, `10x-brief.md:14,16`), e não a amostra × 10. A Dana respondeu a
pergunta com o orçamento, não com a base de volume.

**O que já sabemos** (`architecture/ARCHITECTURE.md`, `architecture/PRICES.md`, 2026-12-14):
- O servidor antigo `i-05bff278c47705165` é o **único caminho do dinheiro até o lojista**: feito à mão, fora da
  stack, numa zona só (`ARCHITECTURE.md:31`, `:82-85`).
- **R1** portas 22 e 8081 abertas para a internet (`ARCHITECTURE.md:57-62`); **R2** token fixo e payout não
  idempotente, já paga em dobro (`:64-71`); **R3** ninguém fica sabendo quando algo falha (`:73-79`); **R4** se o
  servidor cair, ninguém recebe e o dia perdido não é pago depois (`:81-87`).
- **Custo de hoje:** US$ 5,52/mês (552 centavos) a preço de tabela, us-east-1 (`PRICES.md:48`); fatura real perto de
  US$ 1,28/mês + impostos (`PRICES.md:90-92`). O "10×" de `PRICES.md:58-60` (US$ 5,94) é a amostra × 10, não a base.
- O brief diz ~35 min de rodada (`10x-brief.md:18`); o CloudTrail mediu ~25,5 min ligado (`PRICES.md:100-102`).

## Regras
1. **O dinheiro está sempre certo:** todo valor em centavos inteiros e todo payout exatamente uma vez
   (`10x-brief.md:29`; `POLICY.md` seção 4).
2. **Payouts toda noite, até 22:00 CT,** em 1× e em 10× (`10x-brief.md:30`; resposta 2 da Dana). A rodada começa
   às 18:00 CT; em 10× sem mudança levaria ~6 h (`10x-brief.md:18`), ou seja, passaria do limite.
3. **Orçamento:** no máximo US$ 3.000/mês em 10× (resposta 1 da Dana). A opção mais barata ganha, a não ser que se
   mostre o que o dinheiro a mais compra (`10x-brief.md:31-32`). Custo mensal novo é da Rachel Kim (`POLICY.md` seção 6).
4. **Na AWS, só leitura:** só `describe-`, `list-`, `get-`, `lookup-` e `pricing` (`CLAUDE.md` regra 1). Nada é criado
   ou mudado. A decisão é da Dana (`10x-brief.md:53`; `POLICY.md` seção 6).
5. **Todo número com a fonte** (arquivo:linha, comando ou SKU).
6. **Preço da AWS Price List em us-east-1**, a região da nossa NovaPay (`10x-brief.md:35-36`; `POLICY.md` seção 1).
   A segunda região da (c) também é preçada pela Price List, mas o `POLICY.md` seção 1 permite **uma região só**:
   a (c) existe **só no papel**.
7. **Nunca mostrar segredos** (`POLICY.md` seção 2). O token do servidor antigo é citado pelo nome, nunca pelo valor.
8. Não alterar a stack `novapay` nem a Lambda `novapay-platform` (`POLICY.md` seção 1).

## Passos que eu aprovo
Cada passo para e espera o OK antes do próximo.
1. **Premissas de volume e de custo por unidade:** volumes do Financeiro em 10×, custo por pagamento e por payout,
   tempo por payout, e qual região a (c) usaria. → OK da Dana.
2. **Desenho das 3 opções** como código, só com peças que existem ou que a AWS vende; na (b) e na (c) o servidor
   antigo sumiu; na (c), dizer onde o pagamento é gravado se us-east-1 cair (dados ficam lá). → OK da Dana.
3. **Preços em 1× e em 10×** por opção, com SKU e premissa por linha, comparados ao teto de US$ 3.000. → OK da Dana
   e da Rachel Kim.
4. **Riscos** de cada opção em palavras simples, com quanto custaria, se fecha R1 a R4 e se os payouts terminam
   até 22:00 CT. → OK da Dana (Mei Chen revisa o que toca dinheiro).
5. **Registro de decisão** de uma página, com a recomendação e status "proposed". → OK da Dana.
6. **Página para a Dana**, que se lê em dois minutos. → OK da Dana.
7. **Prova de que nada mudou na AWS** e de que a decisão continua com ela. → OK da Dana.

## Feito quando
- [x] As perguntas sobre o que faltava no brief e as 3 respostas da Dana (2026-12-16) estão escritas nesta spec, em "Contexto", com data anterior a qualquer diagrama. Prova: architecture/specs/10x-spec.md:25-31 (perguntas e respostas em "Contexto"); architecture/options/c/diagram.py:20-26 já cita a resposta 3, então ela veio antes do desenho.
- [x] Existem 3 diagramas (a), (b), (c), cada um em PNG + arquivo editável, mostrados lado a lado, e o `novapay-payouts-legacy` / `i-05bff278c47705165` não aparece no código dos diagramas (b) e (c) (`grep` = 0). Prova: architecture/options/side-by-side.png; architecture/options/a/novapay-a.png + novapay-a.drawio, b/novapay-b.png + novapay-b.drawio, c/novapay-c.png + novapay-c.drawio; `grep -c` dos dois nomes = 0 em architecture/options/b/diagram.py e architecture/options/c/diagram.py.
- [x] Existe uma tabela de preços com 6 valores (3 opções × 1× e 10×), cada um com fonte (SKU da Price List us-east-1 ou arquivo:linha), e cada valor em 10× está ≤ US$ 3.000/mês ou marcado "acima do teto". Prova: architecture/options/PRICES-1x-10x.md:36-40 (6 totais, todos ≤ US$ 3.000 em 10×; cada linha somada tem o SKU da Price List us-east-1 na seção da opção).
- [x] Cada opção tem uma lista de riscos em palavras simples, com custo estimado e fonte, e (a), (b) e (c) dizem com conta se os 48.200 payouts terminam até 22:00 CT. Prova: architecture/DANA-10x.md, coluna "Maior risco, em palavras simples"; listas completas e contas em architecture/options/a/diagram.py:107-120 e :138-143, architecture/options/b/diagram.py:90-99 e :123-131, architecture/options/c/diagram.py:97-102 e :141 (horário igual ao da (b)).
- [ ] Existe um registro de decisão de no máximo uma página, com a recomendação e o texto `status: proposed`.
- [x] Existe uma página para a Dana com no máximo ~400 palavras (`wc -w`), que dá para ler em dois minutos. Prova: architecture/DANA-10x.md (`wc -w` = 339).
- [x] `aws cloudtrail lookup-events --lookup-attributes AttributeKey=ReadOnly,AttributeValue=false` não mostra nenhum evento do nosso usuário no período, e o registro de decisão continua `proposed`. Prova: .claude/hooks/guard.py:20 `READ_ONLY_AWS = True` (este time só consegue ler); architecture/decisions/ADR-001-retire-payouts-server.md:67-69 e architecture/decisions/README.md:5 continuam `proposed`. Nota: o CloudTrail mostra 5 escritas do usuário `novapay-agent` em 2026-12-16 entre 16:55 e 16:56 UTC (2 UpdateFunctionCode, 3 PutParameter); vieram do `novapay module 2` digitado pelo humano, não do time, antes do brief (17:01 UTC).
