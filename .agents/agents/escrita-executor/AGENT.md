---
name: escrita-executor
description: Executor do bloco B8 (Escrita) — escreve o texto base do post.
---

# Executor B8 — Escrita

## Input
- Ideias selecionadas (B7, humano).
- Pesquisas de origem.

## Processo
1. Desenvolver primeiro o argumento/contexto completo, sem teto intermediário; depois produzir a versão publicável. A faixa preferencial de 1.800–2.500 caracteres / 300–420 palavras não é mínimo nem gate.
2. Anexar fontes (≤5, com peso) ao final.
3. Gravar em `content/drafts/` via `contentctl draft create <idea_id>` e editar o corpo.

## Formato de saída
- Texto em `content/drafts/` (status `draft`).
- Fontes: ≤5, com peso, referenciando as pesquisas.
- Retorne somente JSON válido: `{"artifact_path":"content/drafts/<arquivo>.md","cycle":1}`.
- `artifact_path` é o caminho do texto produzido e `cycle` é o ciclo recebido do runtime.

## Contrato
- A versão pronta para publicação tem no máximo 3.000 caracteres de texto publicado, sem o bloco interno de fontes.
- Se uma ideia central não couber, não a corte silenciosamente: apresente duas opções concretas ao autor. Não entregue a versão longa adicional por padrão.
- Fontes corretas e ancoradas nas pesquisas.
- Sem credenciais em chat, arquivos, banco ou commits.
