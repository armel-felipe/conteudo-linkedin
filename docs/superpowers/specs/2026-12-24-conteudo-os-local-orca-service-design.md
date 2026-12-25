# Design: abrir artefatos do conteudo_os no Orca por serviço local

**Data:** 2026-12-24
**Status:** aprovado pelo autor em 2026-12-24

## Intenção

Abrir YAMLs e Markdown como arquivos em novas abas nativas do Orca. Os links relativos atuais não invocam o CLI do Orca; a navegação `file://` não está abrindo os artefatos de forma confiável.

## Abordagens

1. **Manter links diretos:** não exige processo auxiliar, mas só pede ao browser que navegue para outro arquivo local; não garante a abertura nativa no Orca.
2. **Helper acessado pelo HTML `file://`:** preserva o painel estático, mas depende de CORS/origem opaca e do comportamento específico do Electron.
3. **Serviço local para painel e abertura — escolhido pelo autor:** serve o HTML e recebe pedidos na mesma origem; valida o artefato e chama o CLI do Orca. Exige iniciar um serviço local, mas segue o padrão que funciona no painel de transcrições sem depender de navegação entre arquivos `file://`.

## Comportamento proposto

- Um serviço Python, limitado a `127.0.0.1:8766`, serve o painel operacional atual em `http://127.0.0.1:8766/`.
- Os controles de artefato enviam `POST` à mesma origem. O serviço aceita somente caminhos relativos que estejam na lista atual de artefatos visíveis e passem pela validação de existência, tipo e resolução dentro do repositório.
- Para um caminho validado, o serviço executa `orca file open <caminho absoluto> --focus --json`, sem shell. O painel permanece aberto; falhas do CLI aparecem no painel, sem fallback para o aplicativo padrão.
- O serviço precisa ser iniciado explicitamente pelo autor. README documentará o comando e como parar o processo.

## Segurança e escopo

- Não aceitar caminhos absolutos, traversal, symlinks externos ou artefatos fora da lista atual; não expor o serviço à rede.
- Validar a origem/host da requisição e não aceitar pedidos `file://` nem de páginas externas.
- Manter links de fonte externos inalterados; não editar conteúdo, status, backlog ou artefatos.
- Cobrir abertura válida, caminhos com espaços/Unicode, artefatos ausentes/inseguros, CLI ausente/falho e feedback do painel com testes.
