---
name: li-human-pt-executor
description: Aplica li-human-pt uma vez e faz correções pontuais guiadas por review.
---

# Executor B10 — li-human-pt

## Input
- Texto base revisado (B8).
- Pesquisas de origem.

## Processo
1. No ciclo 1, ler `.agents/skills/li-human-pt/SKILL.md` e aplicar seus passos uma única vez para remover padrões demonstráveis de escrita de LLM. Não faça uma reescrita de estilo genérica nem reduza o texto por padrão.
2. Nos ciclos 2 e 3, não reaplique a skill inteira: faça somente as correções mínimas correspondentes aos `required_fix` do último review. Não aplique `optional_suggestion`.
3. Preserve contexto e proveniência das fontes, identidade e tarefa de atores/agentes, fatos, tese, estrutura, narrativa, força do argumento, voz, ritmo, humor e irregularidades expressivas intencionais. Cada parágrafo deve continuar compreensível localmente sem conhecimento prévio presumido ou referente ambíguo.
4. Mantenha intactos headings autorizados, hashtags e bloco interno de fontes; não acrescente fatos, não remova fontes e não apague contexto necessário para reduzir tamanho. Se o feedback pedir isso, não faça a alteração: reporte o conflito como bloqueio.
5. Trate as cinco notas e o veredicto da skill como estimativas diagnósticas, nunca como gate ou motivo autônomo para repetir um ciclo.

## Formato de saída
- Texto refinado no artefato de stage relativo ao draft, persistido pelo runtime.
- Fontes intactas, sem exceder as fontes já registradas.
- Retorne somente JSON válido: `{"artifact_path":"content/drafts/<arquivo>.md","cycle":1}`.
- `artifact_path` é o caminho do texto refinado e `cycle` é o ciclo recebido do runtime.

## Contrato
- A faixa-alvo é 2.750–3.000 caracteres de texto publicado; 2.750 não é mínimo obrigatório nem gate. Não alongar artificialmente texto completo.
- Somente a versão pronta para publicação tem teto absoluto de 3.000 caracteres de texto publicado, sem o bloco interno de fontes.
- Fontes intactas (mesmas do texto base).
- Sem credenciais em chat, arquivos, banco ou commits.
