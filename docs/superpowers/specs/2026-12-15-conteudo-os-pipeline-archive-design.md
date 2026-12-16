# Design: estado ativo e arquivamento no conteudo_os

## Intenção

Fazer `research/topics/conteudo_os.html` representar o pipe editorial ativo, e não candidatos rejeitados que ainda aparecem como `blocked` ou `duplicate`. Quando o autor pedir para arquivar/limpar o pipe, arquivar os topics e drafts que ainda não chegaram a `approved` ou `published`, preservando o histórico.

## Abordagens

1. **Só esconder no painel:** filtrar rejeições na renderização, sem alterar seu estado. Rejeitada porque deixa o estado subjacente sujo e pode reaparecer em outras consultas.
2. **Arquivar o estado e regenerar o painel (escolhida):** marcar topics não aprovados/publicados como `archived`, mover drafts correspondentes para `content/arquived/` e regenerar o painel. Preserva os arquivos YAML históricos por leva e os sinais de pesquisa.

## Regras

- A limpeza ocorre apenas quando o autor pedir explicitamente para arquivar/limpar; não acontece automaticamente ao pesquisar ou gerar o painel.
- Preservar topics `approved` e `published`; arquivar os demais, inclusive `candidate`, `ready_for_research`, `researched`, `drafted`, `blocked` e `duplicate`.
- Preservar os YAMLs históricos por leva, atualizando o status do topic para `archived`; não apagar evidências nem signals.
- Mover literalmente para `content/arquived/` os drafts associados a topics arquivados, sem sobrescrever arquivos de destino.
- O painel atual lista apenas topics ativos até `drafted` e signals descobertos sem topic. Não lista topics `blocked`, `duplicate`, `archived`, `approved` ou `published`.
- Regerar `conteudo_os.html` depois de persistir estados/arquivos. Não alterar nem aprovar topics automaticamente.

## Fora de escopo

- Arquivar signals, briefs isolados, posts `approved` ou `published`.
- Alterar os gates de novidade/diversidade ou tornar toda revisita inelegível.
- Adicionar watcher contínuo; a atualização ocorre após as operações do pipe e a limpeza explícita.

## Critérios de aceite

- O painel deixa de renderizar topics rejeitados/duplicados e só mostra estados ativos até `drafted`.
- Topics aprovados/publicados permanecem intactos durante a limpeza.
- Topics pendentes são preservados no histórico com status `archived`; drafts correspondentes são movidos para `content/arquived/`.
- Signals existentes continuam preservados e signals sem topic continuam visíveis para clusterização.
- Testes cobrem filtragem do painel, preservação dos estados terminais e arquivamento idempotente sem sobrescritas.
