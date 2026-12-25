# Design: Meta de 90 para a nota do li-human-pt

**Status:** aprovado pelo autor em 2026-12-22.

## Intenção

Refazer, durante o QA solicitado pelo autor, o draft `topic_20261221_01` com meta diagnóstica explícita de total igual ou superior a 90. Em seguida, ajustar o limiar independente de aprovação da skill `li-human-pt` para 90.

## Abordagem aprovada

Aplicar a ordem pedida: revisar primeiro o draft existente e só depois alterar o limiar da skill. A revisão deve remover apenas padrões demonstráveis de escrita de LLM, preservando fatos, contexto, voz, tese, narrativa, fontes e hashtags. Não inventar dados, acrescentar conteúdo apenas para elevar uma nota, cortar contexto nem manipular o diagnóstico. Se a avaliação honesta não atingir 90, relatar a nota real e não declarar que a meta passou.

## Escopo e limites

- Draft: `content/drafts/topic_20261221_01.md`.
- Skill: `.agents/skills/li-human-pt/SKILL.md`.
- Regressão: `tests/test_editorial_quality_contract.py`.
- Regenerar `research/topics/conteudo_os.html` após persistir a edição, conforme o contrato operacional, preservando alterações preexistentes e conferindo o diff antes/depois.
- Manter `APROVADO` condicionado a total >=90 e nenhuma checagem abaixo de 55; reclassificar `REVISAR` para 50–89.
- Não alterar o texto, os critérios ou a estimativa somente para cruzar o limiar; classificar pelo total não arredondado: `REVISAR` para 50 <= total < 90 e `MARCADO` abaixo de 50.
- A nova nota continua sendo uma estimativa. No pipeline, as notas da skill não substituem o Gauntlet de humanização (14 critérios em 10/10) nem a decisão humana de QA.
- Manter o topic em `drafted`; não aprovar, agendar ou publicar.
- Não alterar outros arquivos já modificados ou não rastreados no workspace.

## Critérios de sucesso

1. O draft é revisado com o objetivo de atingir total >=90, sem regressão factual/editorial ou otimização artificial da nota.
2. A skill define o limiar de aprovação em 90, mantém o piso de 55, classifica os demais totais sem lacunas ou contradições e continua distinguindo o diagnóstico do gate do pipeline.
3. O teste de contrato falha antes da atualização da skill e passa depois.
4. O draft preserva o limite de 3.000 caracteres públicos, 3–5 hashtags, as fontes internas e o estado `drafted`.
