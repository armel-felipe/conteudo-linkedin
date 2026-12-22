# Design: recuperação auditável de run editorial bloqueado

## Intenção

Permitir retomar um topic quando um review classificou como `hard_failure` um
problema corrigível, sem reabrir ou editar o run terminal. Neste caso, o draft
publicável tinha 3.063 caracteres, mas a decisão de revisão deveria ter sido
um `required_fix` de tamanho, sem `hard_failure`.

## Objetivos

- Preservar integralmente o run bloqueado e sua trilha de auditoria.
- Reutilizar checkpoints aprovados e iniciar uma nova execução no stage que
  falhou, após autorização humana explícita.
- Manter os gates fail-closed: erro real, evidência incompleta ou divergência
  continua bloqueando; `hard_failure` não vira retry automático.
- Permitir retries normais quando o review registrar um defeito corrigível
  apenas como `required_fix`.

## Fora de escopo

- Editar `state.yaml`, journals, eventos ou reviews manualmente.
- Desbloquear automaticamente topics ou relaxar gates.
- Repetir pesquisa já aprovada ou avançar automaticamente para QA/publicação.

## Abordagens consideradas

1. **Manter o run bloqueado.** Preserva a política atual e não cria risco de
   integridade, mas impede corrigir o erro de classificação neste topic.
2. **Alterar os journals ou iniciar um run comum.** Não recomendado: editar
   estado viola a interface canônica; um run comum não aceita este topic como
   `ready_for_research` e não preserva os checkpoints anteriores.
3. **Criar recuperação explícita em novo run (recomendado).** O comando do
   runner valida a origem, conserva o run bloqueado e cria novo run vinculado
   por `recovered_from`. Importa, com fingerprints e referências verificáveis,
   apenas o prefixo canônico aprovado (`research-topic` e
   `brief_review_gauntlet`); inicia no stage bloqueado, com ciclo novo. Nenhum
   arquivo do run de origem é alterado.

## Proposta

Adicionar ao runner um caminho de recuperação deliberado, distinto de
`prepare` normal. Exigir `run_id` de origem, topic, novo `run_id`, motivo e
confirmação humana explícita. Antes de criar o novo run, validar:

- integridade do manifesto, eventos e checkpoints da origem;
- estado terminal `blocked` no stage indicado, sem intent pendente ou evidência
  divergente;
- todos os stages anteriores formam um prefixo canônico aprovado;
- o artefato e o estado editorial atual correspondem ao checkpoint aprovado;
- o stage de origem pode ser refeito sem contradizer o estado atual do topic.

O novo manifesto registra origem, stage de retomada e motivo. O estado
recuperado referencia checkpoints anteriores sem fingir que foram executados
novamente; a execução começa no stage bloqueado e percorre os gates normais.
Se alguma validação falhar, não criar o novo run. O run antigo permanece
imutável.

## Mudanças esperadas

- Runner: comando e contrato tipado de recuperação; registro de linhagem e
  validação de prefixo importado.
- Testes: recuperação válida; origem alterada/corrompida; stage sem aprovação;
  status editorial divergente; recuperação sem confirmação; idempotência; run
  original byte a byte inalterado.
- Documentação operacional: exceção estreita à regra de bloqueio, deixando
  explícito que somente a recuperação aprovada e auditável pode iniciar um
  novo run; nenhum topic é liberado manualmente.

## Não objetivos de qualidade

Não alterar a semântica geral de `hard_failures`: continuam terminais. Reviews
de problemas corrigíveis devem usar `required_fix` sem `hard_failure`; revisão
e validação determinísticas devem detectar limites verificáveis antes de
persistir, quando aplicável.

## Critério de sucesso

Para este caso, um novo run ligado a `run_20261218_001` pode iniciar somente
em `write-post`, mantendo o run antigo como bloqueado e auditável. O texto
corrigido deve ficar abaixo de 3.000 caracteres publicáveis, passar por review
editorial independente e seguir os stages canônicos até `drafted`; nenhuma
aprovação humana ou publicação é automática.

## Aprovação

Este documento é uma proposta de design, não autorização para implementar.
Após aprovação humana, elaborar o plano de implementação e só então alterar
runner, testes ou regras operacionais.
