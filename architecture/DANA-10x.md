# NovaPay em 10×: três opções

![As três opções lado a lado](options/side-by-side.png)

| Opção | 1× por mês | 10× por mês | Dentro de US$ 3.000? | Maior risco, em palavras simples |
|---|---|---|---|---|
| (a) Servidor antigo maior | US$ 89,46 | US$ 844,23 | Sim | Uma máquina só; com 10× a rodada passa das 22:00 e termina perto de meia-noite: ~16.067 lojistas e ~US$ 6,7M atrasados por noite (`options/a/diagram.py:105-106`, `:140-141`). |
| (b) Payouts serverless, sem o servidor | US$ 88,12 | US$ 839,31 | Sim | O código novo de payout precisa pagar uma vez só; um erro paga em dobro, até ~US$ 20M numa noite em 10× (`options/b/diagram.py:92`). Os payouts terminam ~19:13 CT (`:128`). |
| (c) A (b) + Checkout numa segunda região | US$ 101,56 | US$ 936,74 | Sim | A mesma da (b), mais a segunda região, que só existe no papel e conflita com a spec (`options/c/diagram.py:11`, `:20-26`). Horário igual ao da (b). |

Fonte dos preços: `options/PRICES-1x-10x.md`, linha 38 (a), 39 (b) e 40 (c); AWS Price List, us-east-1, preço cheio.

## Recomendação

O [ADR-001](decisions/ADR-001-retire-payouts-server.md) recomenda a **(b)**: aposentar o servidor antigo. Ela fecha
os riscos dele (portas abertas, token fixo, pagamento em dobro, máquina única), termina os payouts por volta de
19:13 CT em 10× e é a mais barata em 10×. Status: proposed.

## Do que a gente abre mão

- **Checkout protegido se us-east-1 cair:** um dia parado são ~US$ 20M em vendas em 10×. É o que a (c) compraria,
  por US$ 97,43 a mais por mês (`PRICES-1x-10x.md:42`).
- **Código novo mexendo com dinheiro:** precisa pagar uma vez só e passar pela revisão da Mei Chen.
- **Mudar a stack `novapay`:** quem tira o servidor são os donos, Priya Raman e Luis Ortega.
- **O preço não decide:** (a) e (b) diferem US$ 4,92 por mês em 10×. A escolha é pelo prazo das 22:00 e pelo risco.

Em qualquer opção, antes do 10×: pedir à AWS mais Lambdas simultâneas (hoje 10; é grátis).

A decisão é sua, Dana.
