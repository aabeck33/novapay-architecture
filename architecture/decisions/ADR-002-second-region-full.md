# ADR-002: A NovaPay inteira também em us-west-2, com os payouts (opção d)

Data: 2026-12-16 · Para: Dana Brooks, CTO · De: time de Architecture & Leadership · Base: `architecture/specs/10x-spec.md`, ADR-001

## Contexto

A Dana pediu uma opção (d): a (c) mais a NovaPay inteira numa segunda região, com os payouts, para que um dia ruim em us-east-1 não pare nem o Checkout nem os payouts (`options/d/diagram.py:1-12`). A resposta 3 dela (só o Checkout) vale para a (c), não para a (d).
Valem as outras respostas: teto de US$ 3.000/mês em 10× e todo lojista recebe até 22:00 CT (`10x-spec.md:26-29`); 48.200 lojistas e ~US$ 20M pagos por dia em 10× (`10x-brief.md:13`, `:15`).

## Opções

- **(b) Payouts serverless, uma região (ADR-001):** US$ 88,12/mês em 1× e US$ 839,31/mês em 10× (`PRICES-1x-10x.md:39`).
- **(c) A (b) + Checkout em us-west-2:** US$ 101,56/mês em 1× e US$ 936,74/mês em 10× (`PRICES-1x-10x.md:40`).
- **(d) A (c) + a NovaPay inteira em us-west-2, ativo-passivo:** US$ 120,49/mês em 1× e US$ 1.126,01/mês em 10×
  (`PRICES-1x-10x.md:41`).

## Recomendação

Recomendamos **não começar pela (d)**: primeiro a (b) do ADR-001; a (d) fica como o passo seguinte, se a Dana quiser que
os payouts sobrevivam a um dia sem us-east-1.

- **O que a (d) compra.** Se us-east-1 cair, a NovaPay inteira continua em us-west-2, inclusive os payouts
  (`options/d/diagram.py:121`). Na (c), os payouts param até us-east-1 voltar (N6, `options/c/diagram.py:100`), e um dia
  sem us-east-1 deixa ~US$ 20M de vendas em 10× paradas na (b) (`options/c/diagram.py:105`; `10x-brief.md:15`).
- **Cabe no orçamento.** US$ 1.126,01/mês em 10×, dentro do teto de US$ 3.000 (`PRICES-1x-10x.md:41`; `10x-spec.md:26-27`).
- **Mas não pode existir hoje.** A segunda região fica **só no papel**: o `POLICY.md` seção 1 permite uma região só
  (`options/d/diagram.py:15`). Para sair do papel, precisa de uma exceção à política.
- **E traz um risco novo de dinheiro (N7)** que a (b) não tem: payouts em duas regiões exigem uma trava que valha entre
  as regiões, código novo que ainda não existe (ver Riscos).
- **Não refaz nada.** A (d) é a (b) mais camadas: dá para fazer a (b) agora e chegar na (d) depois.

## Do que a gente abre mão

- **Dinheiro.** US$ 286,70/mês a mais que a (b) e US$ 189,27 a mais que a (c) em 10×; a maior peça própria é a cópia dos
  recibos em us-west-2, US$ 114,06 (`PRICES-1x-10x.md:43`).
- **Simplicidade.** São duas cópias da NovaPay para manter iguais: cada mudança de código e de configuração vai para as
  duas regiões (`options/d/diagram.py:136`).
- **Cópia inicial.** Ligar as tabelas globais e a replicação do S3 copia o que já existe uma vez; é um custo de uma vez,
  fora do total por mês (`PRICES-1x-10x.md:251`).
- **A regra de uma região.** A (d) depende de uma exceção ao `POLICY.md` seção 1 (Sam Okafor e Dana Brooks)
  (`options/d/diagram.py:138`).

## Riscos

- **N7 · Payout rodando nas 2 regiões na mesma noite.** A condição "lojista + data" só é checada dentro da região onde
  a escrita acontece; com os dois relógios ligados, o lojista recebe em dobro: ~US$ 2,0M (1×) / ~US$ 20M (10×) por
  noite no pior caso (`options/d/diagram.py:115-116`; `10x-brief.md:15`). Mitigação: ativo-passivo, com o relógio de
  us-west-2 DESLIGADO até alguém declarar us-east-1 fora (`options/d/diagram.py:19-20`), e uma trava entre regiões
  revisada pela Mei Chen.
- **N8 · Réplica atrasada quando us-east-1 cai.** As tabelas globais copiam em segundos, sem garantia: os últimos
  pagamentos podem não ter chegado a us-west-2, e o payout da noite sai menor ou se repete depois
  (`options/d/diagram.py:117-118`). Mitigação: conferir o razão das duas regiões antes de rodar o payout no failover.
- **N1 · Cota de Lambdas simultâneas nas duas regiões.** A cota é por região: us-west-2 também começa em 10 e precisa
  subir antes do failover (`options/_common.py:169`; `PRICES-1x-10x.md:32`). Pedir aumento é grátis.
- **N3, N4, R3 e A1 continuam** como na (b): payout novo precisa ser idempotente, lote que falha sem alarme, alarmes que
  não avisam ninguém e o centavo perdido na API (ADR-001, seção Riscos).
- **Recibos públicos também em us-west-2,** se o bucket for copiado igual (`options/d/diagram.py`, caixa "Recibos
  (us-west-2)").

## Status

proposed
