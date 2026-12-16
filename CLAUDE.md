# CLAUDE.md · Time de Arquitetura e Liderança da NovaPay

Memória deste repo para os agentes. Escrito para **Dana Brooks, CTO** (fonte: README.md). Palavras simples.

## O que é este repo
- É o espaço do time de **Arquitetura e Liderança** da NovaPay, uma fintech de pagamentos em Austin, Texas,
  para pequenos negócios como a Bean & Bloom Coffee (fonte: README.md).
- Os arquitetos anteriores saíram sem deixar nada escrito. Nossa missão: descobrir como a NovaPay funciona a partir
  da própria conta AWS, desenhar, pôr preço e explicar para a CTO (fonte: README.md).
- O time são **6 agentes** em `.claude/agents/` (fonte: pasta `.claude/agents/`):
  `cloud-architect` (descobre e desenha), `cost-analyst` (põe preço pelo AWS Price List),
  `security-architect`, `reliability-architect` e `ceo-challenger` (revisão, a partir do Módulo 4) e
  `governance-officer` (a partir do Módulo 6).
- `architecture/`: diagramas, tabela de preços, decisões e o `ARCHITECTURE.md` para a CTO (fonte: architecture/README.md).
- `aws-agents/`: agentes que vivem na AWS, a partir do Módulo 5: `architecture-watch` (cérebro = `cloud-architect.md`)
  e `governance` (cérebro = `governance-officer.md`) (fonte: aws-agents/README.md).

## Regras do time
1. **Somente leitura na AWS.** O guarda `.claude/hooks/guard.py` tem `READ_ONLY_AWS = True` e só deixa passar
   comandos `describe-`, `list-`, `get-`, `lookup-`, além de `sts` e `pricing` (fonte: guard.py,
   `READ_ONLY_PREFIXES` e `READ_ONLY_SERVICES`). Também bloqueia `novapay legacy|fire|module|deploy` (fonte: guard.py).
   Se algo precisa mudar, escrevemos uma recomendação para o time dono (fonte: architecture/README.md).
2. **Uma região só: `us-east-1`** (fonte: POLICY.md seção 1; comando `novapay status`, que mostrou "region us-east-1").
3. **Só coisas da NovaPay:** recurso com nome começando em `novapay-` ou com a tag `project=novapay`
   (fonte: POLICY.md seção 1; o helper `novapay.py` também cita "tagged project=novapay").
   Na dúvida, não é nosso: perguntar (fonte: POLICY.md seção 7).
4. **Nunca mostrar um segredo:** senha, chave, token ou valor de secret não vai para tela, arquivo, commit ou
   mensagem. Para checar que existe, mostrar só o **nome** (fonte: POLICY.md seção 2).
5. **Planejar primeiro e esperar o OK:** listar, explicar, propor, **esperar o OK** da pessoa responsável, fazer
   um passo por vez, provar, registrar. Ler é sempre permitido; mudar, nunca sem OK (fonte: POLICY.md seção 3).
6. **Mãos fora da plataforma:** a stack `novapay` e a Lambda `novapay-platform` só são lidas, nunca alteradas;
   nada de IAM, chaves de acesso, billing ou o orçamento de $50 (fonte: POLICY.md seção 1; README.md).
7. **Dinheiro em centavos inteiros**, nunca em número decimal (fonte: POLICY.md seção 4).
8. `novapay reset`, `destroy` e `handover` só o humano digita (fonte: POLICY.md seção 5; guard.py).

## Quem aprova o quê (fonte: POLICY.md seção 6)
| Tipo de mudança | Quem aprova |
|---|---|
| Servidor legado de payouts, alarmes, logs, plantão | Priya Raman, Head of Infra & Operations |
| Código de infraestrutura, pipelines | Luis Ortega, Cloud & DevOps Lead |
| Código da aplicação; tudo que mexe com dinheiro | Mei Chen, Engineering Manager, Payments |
| Exceções de segurança, acessos, algo público | Sam Okafor, Head of Security |
| Tudo que aumenta o custo mensal | Rachel Kim, CFO |
| Decisões de arquitetura e o que vai ao board | Dana Brooks, CTO |

No bootcamp, quem dá todo OK é o humano no teclado (fonte: POLICY.md seção 6).

## Specs primeiro
Sempre leia o brief e a spec em `architecture/specs/` antes de qualquer trabalho de desenho - porque o desenho precisa responder ao que foi pedido.
Sempre coloque preço em todo desenho, em 1x e em 10x, na região da nossa NovaPay, a partir da lista de preços da AWS - porque a decisão depende do custo.
Sempre marque cada checagem de Feito quando da spec antes de dizer que terminou - porque "pronto" precisa de prova.
