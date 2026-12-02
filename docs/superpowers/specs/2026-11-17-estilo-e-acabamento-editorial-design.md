# Design: checagem de estilo e acabamento editorial

## Objetivo

Reduzir a sensação de fórmula e melhorar o acabamento dos drafts sem uniformizar a voz do autor nem alterar a arquitetura factual do pipeline.

## Abordagem

Adicionar uma seção diagnóstica ao `docs/guia-escrita.md`, que continua sendo a fonte única das regras editoriais. As skills existentes já apontam para esse guia; não duplicar a regra nelas.

## Critérios de leitura

1. **Um fecho principal por texto:** identificar e evitar conclusões sucessivas que repetem a mesma tese. Preservar o fecho que melhor conclui o argumento.
2. **Contrastes com função:** manter contrastes que expressem uma diferença substantiva; revisar repetição de estruturas de oposição usadas apenas como ênfase ou ritmo.
3. **Transições menos explicativas:** revisar frases que anunciam ou resumem a passagem entre ideias sem acrescentar contexto, evidência ou progressão.
4. **Voz autoral preservada:** tratar os critérios como orientação de acabamento, sem apagar vocabulário, cadência, opinião ou estrutura deliberada do autor. Em material autoral, respeitar a preservação de tese e ordem já definida pelo fluxo.

## Comportamento e limites

- A checagem é diagnóstica: não cria gate, nota mínima, retry ou bloqueio automático.
- O revisor aponta trechos específicos e sugere cortes ou ajustes proporcionais; não reescreve automaticamente.
- Não altera fatos, tese, estrutura central, contexto ou evidências para obter concisão estética.
- Não revisar nem modificar retroativamente posts já publicados.
- Não altera stages, checkpoints, seleção de topics, tamanho, critérios factuais ou o fluxo de aprovação humana.

## Critério de sucesso

Um draft pode terminar com uma conclusão nítida, contrastes substantivos preservados, transições que fazem o argumento avançar e marcas de voz reconhecíveis. A ausência desses problemas pode ser registrada como “sem ajuste necessário”; não se exige mudança em todo texto.
