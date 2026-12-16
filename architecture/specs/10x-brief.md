# Brief · Desenhar a NovaPay para 10×

**De:** Dana Brooks, CTO · **Para:** o time de Architecture & Leadership da NovaPay
A NovaPay é uma empresa fictícia criada para o AI Agents Bootcamp da The Cloud Bootcamp.
Salvo no repo como `architecture/specs/10x-brief.md`.

> "A gente espera dez vezes mais lojistas. Me dá opções, com preço, e me diz o que acontece com aquele servidor
> antigo."

## Onde a gente está e pra onde vai
| | Hoje (Q3) | Em 10× |
|---|---|---|
| Lojistas ativos | 4.820 | 48.200 |
| Pagamentos por dia | uns 75.000 | uns 750.000 |
| Dinheiro pago pela NovaPay por dia | uns $2,0M | uns $20M |
| Payouts toda noite às 18:00, horário Central | um por lojista: 4.820 | 48.200 |
| Reembolsos por dia | uns 450 | uns 4.500 |
| A rodada de pagamentos no servidor antigo | uns 35 minutos | umas 6 horas, se nada mudar |

Os números de hoje vêm das métricas do Q3 do Financeiro (6,90M de pagamentos e $186,4M no trimestre). A sua NovaPay
roda um lojista só, a Bean & Bloom Coffee, como amostra do mesmo desenho.

## O que a gente tem
O checkout, a API, as tabelas e as páginas são serverless e crescem sozinhos. Os payouts não: toda noite eles rodam
num servidor antigo e pequeno, o `novapay-payouts-legacy`, acordado às 17:55 e disparado pelo job das 18:00. Dez
vezes mais lojistas é dez vezes mais payouts passando por essa única máquina. Se ela morrer, ninguém recebe.

## Os limites
1. **O dinheiro está sempre certo.** Todo valor em centavos inteiros, todo payout exatamente uma vez.
2. **Payouts toda noite.** Todo lojista recebe toda noite, em 10× também.
3. **O orçamento.** A Rachel vai perguntar quanto cada opção custa por mês. A opção mais barata ganha, a não ser que
   você mostre o que o dinheiro a mais compra.

## O que eu preciso ver
Três opções, cada uma desenhada e com preço em 1× e em 10× na região da sua NovaPay, tirado da lista de preços da
AWS:
- **(a) Manter o servidor antigo, só que maior.**
- **(b) Aposentar o servidor.** Os payouts vão pro lado serverless: um scheduler acorda uma função de payouts toda
  noite.
- **(c) A opção (b) mais uma segunda região para o Checkout**, pra que os lojistas continuem recebendo pagamentos se
  uma região tiver um dia ruim.

Pra cada uma: o diagrama, o preço por mês em 1× e em 10× com as premissas, os riscos (o que pode dar errado e quanto
custaria pra gente), e do que a gente abre mão. Depois, a sua recomendação.

## Feito quando
- [ ] Você me perguntou o que está faltando neste brief antes de desenhar.
- [ ] Três diagramas, lado a lado; na (b) e na (c) o servidor antigo sumiu.
- [ ] Uma tabela de preços: cada opção em 1× e em 10×, cada número com a fonte dele.
- [ ] Os riscos de cada opção, em palavras simples.
- [ ] Um registro de decisão de uma página, com a sua recomendação e status "proposed".
- [ ] Uma página pra mim que eu consiga ler em dois minutos.
- [ ] Nada mudou na conta da AWS. A decisão continua sendo minha.
