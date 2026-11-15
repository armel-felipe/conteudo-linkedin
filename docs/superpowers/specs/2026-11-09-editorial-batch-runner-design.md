# Runner executável do Bloco 2 — Design

## Objetivo

Tornar o Bloco 2 retomável e verificável em execução real, sem transferir ao agente a responsabilidade de montar manualmente manifestos, estados ou checkpoints. Preservar o contrato editorial existente: fila congelada, nove etapas em ordem, executores e revisores isolados, gates fail-closed e término em `drafted`, sem aprovação ou publicação automáticas.

## Diagnóstico

`editorial_batch.py` implementa funções de seleção, persistência, validação e retomada, e os testes cobrem essas funções individualmente. Porém, não existe um runner de produção que conecte as etapas nem um teste de integração que execute o ciclo completo. A skill descreve o procedimento, mas a execução desta rodada montou o manifesto manualmente; o validador canônico rejeitou a retomada e não havia evento, resultado ou review para `research-topic`.

## Arquitetura escolhida

Implementar uma máquina de estados executável e testável, mantendo a separação de responsabilidades:

- **Runner Python:** resolve e congela a fila via APIs existentes; expõe o estágio esperado; valida pré-condições; aceita resultados estruturados de callbacks; chama a persistência canônica; atualiza a execução somente após checkpoint válido; recupera estados consistentes e bloqueia divergências sem sobrescrever dados.
- **Skill `run-editorial-batch`:** atua como adaptador de runtime do OpenCode. Despacha cada executor e revisor em tarefas novas e isoladas, aplica os contratos das skills, entrega os resultados estruturados ao runner e segue a fila congelada sequencialmente.
- **Persistência existente:** `editorial_batch.py` continua sendo a autoridade para seleção, fingerprint, validação, idempotência, eventos, checkpoints e métricas; evitar uma segunda implementação desses invariantes.

O runner não tentará chamar ferramentas do OpenCode a partir de Python. A fronteira entre runtime e máquina de estados será explícita, estruturada e testável com callbacks simulados.

## Fluxo e retomada

1. Iniciar por seleção explícita e validar status `ready_for_research` e os gates de novidade/diversidade.
2. Congelar uma fila canônica e criar estados por topic; nunca alterar fila, ids ou scores depois do freeze.
3. Para cada topic, despachar somente `current_stage`, na sequência canônica:
   `research-topic` → `brief_review_gauntlet` → `write-post` → `critique-post` → `correction_gauntlet` → `humanize_pass_1` → `humanize_review_1` → `humanize_pass_2` → `humanize_review_2`.
4. Para cada resultado, exigir caminho e contrato corretos, executar validações determinísticas e persistir artefato, resultado, estado, evento e manifesto na ordem já definida pelo módulo de persistência.
5. Retomar apenas de checkpoints válidos. Se houver manifesto, intent, review, fingerprint ou arquivo divergente, falhar fechado; preservar os arquivos e não chamar executor para etapas posteriores.
6. Ao fim, registrar `completed` e status `drafted` somente após `humanize_review_2` aprovado. Aprovação humana e Bloco 3 permanecem fora do runner.

Falha de uma etapa torna somente aquele topic `blocked`, com feedback e ciclo persistidos. A fila pode continuar para os demais topics, conforme o contrato existente. Um estado terminal inconsistente não pode ser reclassificado nem reparado por sobrescrita automática.

## Recuperação da rodada atual

Preservar `runs/run_20261109_001/` integralmente como evidência do estado inválido; não editar seu manifesto congelado nem fabricar retroativamente eventos. Abrir um novo run canônico e vinculado ao anterior, selecionando explicitamente `topic_20261109_01`. Reutilizar `research/briefs/topic_20261109_01.md` sem repetir a pesquisa, mas executar uma nova revisão factual isolada e persistir o checkpoint de `brief_review_gauntlet` segundo o contrato. A recuperação só avança se seleção, topic, brief, revisão e checkpoint passarem as validações determinísticas. Se o brief não passar, corrigir apenas o brief e repetir a revisão dentro do limite de ciclos; nunca reiniciar a pesquisa implicitamente.

## Testes e critérios de aceite

- Teste de regressão reproduz que uma execução iniciada pela interface canônica não deixa manifesto manualmente incompatível e que retomada aceita somente checkpoints íntegros.
- Testes de integração percorrem a máquina de estados com callbacks isolados simulados, cobrindo ordem, avanço após aprovação, retry com feedback, falha isolada por topic, retomada idempotente e rejeição fail-closed de corrupção/divergência.
- Testes garantem que o run congela a fila e que não há transição automática para `approved` ou publicação.
- Recuperação da execução real confirma novo run, vínculo ao run antigo, reutilização do mesmo brief e ausência de nova chamada de pesquisa.
- Rodar os testes focados e a suíte completa antes de declarar o fluxo pronto.

## Fora de escopo

- Alterar gates editoriais ou reduzir os requisitos de evidência.
- Automatizar aprovação humana, agendamento ou publicação.
- Refazer descoberta, clusterização ou pesquisa do topic atual.
- Apagar ou reescrever qualquer conteúdo ou estado preexistente da rodada defeituosa.

## Revisão de escopo

O runner é uma máquina de estados independente do despacho de modelos; a skill integra esse runner às tarefas isoladas do OpenCode. A recuperação é um caso de uso inicial do mesmo mecanismo, não uma exceção que contorna os gates. A persistência existente permanece a fonte de verdade para checkpoints e eventos.
