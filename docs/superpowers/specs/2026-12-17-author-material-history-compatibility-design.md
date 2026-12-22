# Desenho: compatibilidade histórica do fluxo autoral

## Intenção

Garantir que um topic criado por `author_topic.py` seja avaliado contra o histórico editorial completo e, quando elegível, continue reconhecível nas etapas locais seguintes: painel, QA/aprovação, validação de agenda, movimentação para `content/published/` e registro do topic. Preservar integralmente o texto autoral já aprovado, sem afrouxar gates nem publicar automaticamente.

## Abordagens consideradas

1. **Correção localizada:** fazer `author_topic.py` buscar arquivos arquivados e adaptar seus dados localmente. Menos código, mas mantém implementações divergentes e deixa risco de divergência entre novidade, diversidade e outros consumidores do histórico.
2. **Índice canônico de histórico (escolhida):** centralizar a leitura, deduplicação e precedência dos registros atuais e arquivados; usar a mesma visão para novidade e diversidade; completar metadados históricos verificáveis; e provar o percurso autoral com teste de integração. Custa mais, mas evita passar um topic por um conjunto de comparação diferente daquele exigido pelo contrato editorial.

## Requisitos e decisões

- Arquivos atuais em `research/topics/` prevalecem sobre cópias históricas com o mesmo ID; IDs duplicados sem precedência determinística bloqueiam e explicam o conflito.
- O histórico canônico inclui topics publicados e arquivados, além dos estados ativos relevantes para diversidade. Registros históricos sem dimensões não são ignorados silenciosamente.
- Completar dimensões somente quando context, mechanism, actor e change type forem sustentados pelo próprio registro. Quando não forem verificáveis, preservar `unknown` e falhar fechado para candidatos cuja distância dependa deles.
- `author_topic.py` usa a visão canônica para novidade e diversidade, registra os tópicos próximos, sobreposições e justificativa, e mantém os limiares configurados.
- O vínculo explícito `draft_file` continua sendo a chave de resolução autoral. A aprovação segue humana; a publicação/agendamento segue exclusivamente a skill do Bloco 3.
- A conversão autoral continua fora do backlog e não cria scores nem signals artificiais.
- Adicionar teste de integração local que cubra conversão elegível → painel/linkagem → resolução para QA e aprovação → validação de slot → mudança do arquivo e do `draft_file` para `published`. Não interagir com o LinkedIn no teste.

## Migração e preservação

- Auditar IDs repetidos e dimensões ausentes no histórico antes de alterar YAMLs.
- Fazer backfill conservador e revisável dos metadados históricos; não inferir dimensões sem base textual.
- Manter os YAMLs e seus dados existentes; não substituir snapshots nem reescrever o draft.
- O draft de `signal_20261203_007` permanece provisoriamente fora do pipe em `/private/var/folders/46/x5gc7qq13mg3kz94d78j5j7c0000gn/T/opencode/signal_20261203_007-draft-provisional.md`. Após a compatibilidade, retomar a conversão do topic e reaplicar os gates antes de QA.

## Fora de escopo

- Afrouxar ou contornar novelty/diversity.
- Aprovar, agendar ou publicar automaticamente.
- Inserir o topic autoral no backlog ou gerar novamente o texto.
- Alterar a cadeia de segurança ou a rota do navegador.

## Critério de conclusão

Os testes cobrem comparação com o histórico canônico, deduplicação e fail-closed para conflitos/metadados insuficientes; o fluxo de integração demonstra que um topic autoral elegível mantém vínculo correto até a etapa imediatamente anterior à interação real com o LinkedIn. A publicação real continua dependendo de QA humano, slot confirmado e invocação explícita do Bloco 3.
