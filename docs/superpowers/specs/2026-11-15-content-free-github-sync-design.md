# Sincronização do projeto sem conteúdo de `/content`

## Objetivo

Publicar no GitHub o estado atual do projeto, sem sincronizar os arquivos de
`/content`, preservando-os no checkout local e mantendo a estrutura das pastas
no repositório.

## Abordagem

- Preservar uma referência local ao `main` e aos 29 commits ainda não enviados.
- Preparar o estado sincronizado com base no `origin/main`, consolidando as
  alterações locais publicáveis em um commit fast-forward, sem force-push.
- Incluir as alterações e arquivos pendentes fora de `/content`.
- Remover do snapshot sincronizado os arquivos rastreados dentro de `/content`;
  atualizar `.gitignore` para ignorar conteúdo futuro.
- Manter as pastas necessárias com arquivos `.gitkeep`.
- Preservar fisicamente os arquivos atuais de `/content` no checkout local.
- Não reescrever o histórico já publicado no GitHub; conteúdo previamente
  enviado continuará acessível nele.

## Segurança e verificação

- Não incluir credenciais nem arquivos ignorados pelo Git.
- Antes do push, verificar a lista de arquivos do commit e confirmar que nenhum
  arquivo de conteúdo (exceto `.gitkeep`) está incluído.
- Confirmar que a branch de envio é fast-forward em relação a `origin/main`.
- Após o push, verificar a referência remota e o estado local.

## Fora de escopo

- Remover conteúdo dos commits já publicados no GitHub.
- Apagar ou mover arquivos locais em `/content`.
- Alterar artefatos de pesquisa fora de `/content` além de incluir os arquivos
  pendentes que já fazem parte do checkout atual.
