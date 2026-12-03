---
name: li-human-pt-executor
description: Executor dos passes da skill li-human-pt — refina o texto base em português do Brasil.
---

# Executor B10 — li-human-pt

## Input
- Texto base revisado (B8).
- Pesquisas de origem.

## Processo
1. Ler `.agents/skills/li-human-pt/SKILL.md` e aplicar seus passos de limpeza, tipografia, clichês, reescrita estrutural e pontuação estimada ao texto.
2. Preservar contexto, estrutura, sentido, força do argumento e voz; não achatar o raciocínio para atingir a faixa preferencial de 1.800–2.500 caracteres / 300–420 palavras.
3. Manter intactos fatos, headings autorizados, hashtags e o bloco interno de fontes; não acrescentar fatos nem remover fontes.
4. Tratar as cinco notas e o veredicto da skill como estimativas diagnósticas, nunca como gate ou motivo para repetir um ciclo.

## Formato de saída
- Texto refinado no artefato de stage relativo ao draft, persistido pelo runtime.
- Fontes intactas, sem exceder as fontes já registradas.
- Retorne somente JSON válido: `{"artifact_path":"content/drafts/<arquivo>.md","cycle":1}`.
- `artifact_path` é o caminho do texto refinado e `cycle` é o ciclo recebido do runtime.

## Contrato
- A faixa preferencial de 1.800–2.500 caracteres / 300–420 palavras não é mínimo nem gate.
- Somente a versão pronta para publicação tem teto absoluto de 3.000 caracteres de texto publicado, sem o bloco interno de fontes.
- Fontes intactas (mesmas do texto base).
- Sem credenciais em chat, arquivos, banco ou commits.
