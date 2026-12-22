# Modo autoral de reação a um signal

## Intenção

Permitir que o autor transforme, por decisão explícita, a reação a um único signal em um post, sem exigir que esse signal seja combinado com outros ou passe pela fila de clusterização do Bloco 1. Isso atende reações autorais a notícias mantendo separadas evidência externa e opinião do autor.

## Abordagens consideradas

1. **Adicionar Modo C a `develop-author-material` (recomendado):** reutiliza os gates e a saída conversacional da entrada autoral existente, com regras específicas para signal e reação.
2. Criar uma skill independente: separaria melhor os nomes, mas duplicaria contratos de pesquisa, revisão e redação.

## Proposta

- O Modo C só começa com invocação explícita que identifique o signal e peça uma reação. Conversar sobre o signal, por si só, não autoriza escrever, salvar ou converter.
- Ler o signal e seu `discussion`; comentários do autor são perspectiva/tese autoral, nunca evidência. Se o autor trouxer comentários novos, tratá-los como material autoral e preservar o sentido.
- Aprofundar o caso com pesquisa favorável e desconfirmadora, priorizar fontes independentes e registrar claims, fontes, limites e lacunas. Não exigir uma segunda fonte quando ela não existir; deixar a limitação visível.
- Por padrão, entregar análise e draft na conversa, sem arquivos persistentes.
- Salvar brief e draft e criar topic somente após pedido explícito de conversão/salvamento. O topic continua `origin: author_material`, registra o `source_signal_id` real e referencia esse signal, sem inventar outros signals ou scores. Passa os gates existentes de novidade e diversidade, inicia em `drafted`, fica fora do backlog e segue para QA humano.
- Usar os gates editoriais já definidos para material autoral, incluindo revisão factual/editorial, uma aplicação de `li-human-pt`, teto de publicação e aprovação humana. Nunca aprovar, publicar ou agendar automaticamente.

## Fora de escopo

- Não altera a seleção/checkpoints de `run-editorial-batch`.
- Não clusteriza nem pontua o signal, não cria oportunidade no backlog e não altera automaticamente o status do signal.
- Não trata comentário do autor, comentário de rede social ou repetição da mesma apuração como corroboração independente.

## Mudanças previstas

- Atualizar `.agents/skills/develop-author-material/SKILL.md`, `AGENTS.md` e `mapa.md`.
- Estender `author_topic.py` para aceitar e validar o vínculo opcional com um signal existente, preservando compatibilidade com topics autorais atuais.
- Adicionar testes para vínculo válido/inválido, gates existentes e ausência de autorização explícita.

## Verificação

- Testes unitários de `author_topic.py` e contratos editoriais.
- Validar que o topic autoral vinculado aparece conectado ao signal no painel, sem entrar no backlog.
- Rodar `python scripts/generate_conteudo_os.py` quando os artefatos persistentes forem alterados.
