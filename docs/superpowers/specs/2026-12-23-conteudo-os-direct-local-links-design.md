# Design: links locais diretos no conteudo_os

**Data:** 2026-12-23
**Status:** superseded em 2026-12-24 por `docs/superpowers/specs/2026-12-24-conteudo-os-local-orca-service-design.md`.

## Intenção

Eliminar a surpresa da mensagem que pede para iniciar um auxiliar local. Clicar em um artefato deve abrir o arquivo localmente sem exigir um processo no Terminal, mantendo o painel disponível.

## Abordagens consideradas

1. **Link local direto na mesma aba:** não exige auxiliar, mas substitui o painel pelo arquivo; é preciso voltar para continuar.
2. **Link local direto em nova aba — escolhida pelo autor:** não exige auxiliar e mantém o painel aberto. YAML e Markdown são apresentados como conteúdo local no browser do Orca, não como arquivo nativo do editor.
3. **Abertura nativa pelo auxiliar:** mantém a experiência de aba de arquivo do Orca, mas requer o processo local rodando; o autor preferiu a simplicidade do link direto.

## Comportamento proposto

- Os links para YAMLs e Markdown tornam-se links HTML comuns, abertos em nova aba com `target="_blank"` e `rel="noopener"`.
- O clique não chama `fetch` para `127.0.0.1:8766` e não mostra mais a instrução para iniciar o auxiliar.
- Só continuam clicáveis os artefatos atuais, dentro das famílias de caminhos suportadas pelo painel. Artefatos ausentes ou com symlink inseguro continuam indisponíveis; links externos de fonte permanecem inalterados.
- O botão de copiar ID e sua confirmação permanecem.
- Remover o helper de abertura e suas instruções/tests de operação do painel, pois deixam de ter um consumidor na interface.

## Fora de escopo

- Abrir Markdown/YAML em editor nativo ou usar `orca file open`.
- Alterar conteúdo, status, backlog ou links externos.
- Abrir caminhos arbitrários ou permitir symlinks para fora do repositório.
