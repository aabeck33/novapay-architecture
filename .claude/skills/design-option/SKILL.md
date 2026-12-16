---
name: design-option
description: Desenha e põe preço numa opção de arquitetura nova da NovaPay, a partir do brief e da spec, em 1x e em 10x, com riscos e uma linha "proposed" no registro de decisão. Use numa opção de desenho nova, em perguntas como "como ficaria X e quanto custaria?", ou quando alguém digitar /design-option.
---

# Uma opção de desenho nova

**Regras:**
- **Na AWS, só leitura:** describe, get, list e lookup, mais `pricing`. Nada é criado nem mudado, e a decisão é de quem pediu o brief.
- **Status:** o status de uma decisão é sempre `proposed`. Nunca escreva "accepted", nem em rascunho.
- **Dinheiro:** em centavos inteiros, e todo valor em dólar com a fonte (arquivo e linha, ou SKU da Price List).
- **Segredos:** nunca mostre nenhum.

## 1. Ler o brief e a spec
- Leia `architecture/specs/` inteira: o brief, a spec e as respostas já dadas, que ficam na seção "Contexto" da spec.
- Leia também o que já existe:
  - `architecture/ARCHITECTURE.md` e `architecture/PRICES.md`;
  - as opções em `architecture/options/`, o `PRICES-1x-10x.md` e o `decisions/README.md`.
- Anote os números do brief com `arquivo:linha`: lojistas, pagamentos por dia, prazo dos payouts e orçamento.

## 2. Perguntar o que falta
- Ache o que a opção nova precisa e o brief deixa em aberto. Por exemplo: a região, o prazo, a base de volume, o teto de custo e o que vai junto para outra região.
- Se a spec já responde, diga isso em uma linha e siga.
- Se não responde, faça no máximo 3 perguntas, cada uma em uma frase, e espere a resposta. Depois anote as respostas na seção "Contexto" da spec, com a data.

## 3. Desenhar com a skill draw-and-price
- Siga a skill `draw-and-price`, seção 2.
- Crie `architecture/options/<letra>/diagram.py`, partindo de `options/_common.py`, com os mesmos ícones e o mesmo estilo.
- **Use a opção (a) como molde:**
  - `"pin_to": "architecture/options/a/layout.json"`;
  - um `"place"` para cada peça nova: `("at", <peça da (a)>)` ou `("below", <peça da (a)>)`.

  Assim as partes iguais ficam no mesmo lugar das outras opções.
- Gere o PNG e o `.drawio`. Depois refaça `architecture/options/side_by_side.py`, incluindo a opção nova.
- Abra o PNG e confira duas coisas: o texto cabe nos quadros, e o que saiu do desenho não aparece no código (confira com `grep`).

## 4. Premissas, depois esperar o OK
Antes de qualquer preço, liste as premissas de 1x e de 10x, cada uma com a fonte:
- lojistas e pagamentos por dia;
- horas por mês de cada máquina;
- a região;
- o custo por unidade medido na amostra (ms e bytes por chamada);
- o que é premissa do time e ainda precisa do OK de alguém.

Termine com a linha abaixo e espere a resposta:

OK pra precificar?

## 5. Colocar preço em 1x e 10x
- Consulte a Price List na região da NovaPay (`aws pricing get-products`), a preço cheio, sem free tier. Use mês = 730 h.
- As contas são em `Decimal`, com o total em centavos.
- Acrescente uma tabela da opção ao `architecture/options/PRICES-1x-10x.md`, com uma linha por peça e estas colunas:
  - preço unitário;
  - fonte (serviço, filtro e SKU);
  - quantidade em 1x e em 10x;
  - US$ por mês em 1x e em 10x.
- Atualize o resumo: se a opção fica dentro do teto e qual peça mais pesa.

## 6. Riscos
- Para cada risco, escreva em palavras simples o que pode dar errado e quanto custaria para a NovaPay, com a fonte.
- Marque os riscos em vermelho no diagrama, com rótulo curto e código (R1, N1…).
- Diga também do que a opção abre mão em relação às outras.

## 7. Uma linha no registro de decisão, status proposed
- Em `architecture/decisions/README.md`, acrescente uma linha com o próximo número livre:
  `| [ADR-<nnn>](ADR-<nnn>-<nome>.md) | <título> | proposed | (em aberto) |`
- Se for escrito um ADR, a seção `## Status` diz só `proposed`.
- Não faça commit sem pedido.

## A resposta
Responda exatamente com estas 6 linhas, e nada antes ou depois delas:

Opção: <a opção>
Desenho: <o arquivo PNG>
Preço em 1x: $<por mês>
Preço em 10x: $<por mês>
Maior risco: <em poucas palavras>
Linha do ADR: ADR-<nnn> proposed
