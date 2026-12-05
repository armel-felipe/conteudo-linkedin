# Design: painel operacional conteudo_os

**Data:** 2026-12-03
**Status:** aprovado pelo autor para especificação; aguarda revisão do documento.

## Objetivo

Substituir a finalidade operacional do HTML por leva por um painel estático único, sempre regenerado a partir dos artefatos atuais do pipeline. O painel se chama `conteudo_os` e fica em `research/topics/conteudo_os.html`. Ele mantém a linguagem visual e os cards do HTML existente, mas apresenta o fluxo desde a descoberta de sinais até `drafted`.

O painel não substitui nem consolida os arquivos YAML por leva. Eles continuam sendo o registro persistente e histórico de cada etapa. Os HTMLs datados já existentes também são preservados; o pipeline deixa de gerar novos HTMLs por leva.

## Escopo e estados

O painel é uma visão operacional do trabalho até `drafted`:

- Topics em `candidate`, `ready_for_research`, `researched` e `drafted` aparecem agrupados por estado.
- Topics `blocked` ou `duplicate` continuam visíveis junto dos candidatos, com seu status e explicação dos gates, para manter a trilha de decisão da pesquisa.
- Signals ativos que ainda não estejam ligados a um topic são listados como trabalho descoberto/por agrupar. Signals ligados a um topic aparecem na origem do respectivo card, como no layout atual.
- `approved`, `published` e `archived` ficam fora das listas operacionais. Quando um topic passa para esses estados, a página é regenerada para removê-lo.
- Topics `origin: author_material` são incluídos quando estiverem em `drafted`; eles não precisam de signals para aparecer.

O status registrado no YAML do topic é a fonte de verdade para a etapa. A presença dos arquivos de brief e draft é conferida separadamente e exibida como link ou inconsistência, sem alterar o estado do topic nem criar artefatos ausentes.

## Experiência da página

Manter tema escuro, identidade visual, cards, barras de score, tese, pergunta central, gates de novidade/diversidade, conexão com o autor, sinais de origem e links do HTML atual. Adaptar o cabeçalho da leva para uma visão geral com totais por estado, data da geração e links para backlog e artefatos.

Adicionar busca textual e filtros por status/pilar. Os controles atuam nos cards e nos signals sem topic já presentes no HTML; não dependem de servidor ou rede. Links locais devem ser relativos ao arquivo `research/topics/conteudo_os.html` e funcionar ao abrir a página com `file://`.

## Geração e atualização

Criar `scripts/generate_conteudo_os.py`, sem argumento obrigatório, que lê os YAMLs ativos em `research/topics/` e `research/signals/`, além dos briefs em `research/briefs/` e drafts em `content/drafts/`. O carregamento exclui subdiretórios de arquivo. A saída é sempre `research/topics/conteudo_os.html`.

Invocar o gerador ao final das skills que criam ou alteram dados exibidos: `discover-signals`, `cluster-signals`, `score-opportunities`, `research-topic`, `write-post`/`run-editorial-batch`, `develop-author-material` quando a conversão autoral for explicitamente salva, `qa-draft` e `publicar-linkedin`. A chamada deve ocorrer depois que o respectivo artefato e estado tiverem sido persistidos, sem acionar o próximo bloco do pipeline. No lote editorial, a atualização final deve ocorrer mesmo quando um topic falhar, refletindo os checkpoints e estados que foram efetivamente salvos.

A escrita do HTML deve ser atômica: só substituir a versão anterior após todos os inputs necessários serem lidos e validados. Erros de YAML ou IDs de topic duplicados interrompem a geração com mensagem explícita; arquivos faltantes relacionados a um topic não bloqueiam todo o painel, mas aparecem como inconsistências visíveis. A saída não reescreve YAML, backlog, briefs ou drafts.

## Relação com o HTML atual e contratos

`generate_topics_html.py` e sua função de renderização por leva deixam de ser o caminho operacional obrigatório do Bloco 1. O script pode continuar disponível para reproduzir/inspecionar páginas históricas, sem ser chamado pela skill de pontuação. A documentação do contrato deve apontar `research/topics/conteudo_os.html` como visualização obrigatória e atualizada do pipeline, sem exigir um arquivo HTML por leva.

O painel é uma saída derivada, reconstruível dos artefatos. Os YAMLs, briefs e drafts permanecem a fonte de verdade. Nenhuma etapa de geração de topics, pesquisa, QA ou publicação muda de fronteira por causa do painel.

## Critérios de aceite

1. Um comando único regenera sempre o mesmo caminho `research/topics/conteudo_os.html` a partir de múltiplas levas ativas.
2. O painel mostra cards de topics agrupados por status até `drafted`, com seus signals, dados de score/gates e links corretos para os artefatos existentes.
3. Signals ativos ainda sem topic aparecem como itens de descoberta/agrupamento.
4. Topics aprovados, publicados ou arquivados não aparecem nas seções operacionais após a regeneração.
5. Busca textual e filtros por status/pilar funcionam sem conexão de rede nem servidor local.
6. Links para YAML, signals, briefs, drafts e backlog abrem os arquivos corretos a partir da página local.
7. Um YAML inválido ou ID duplicado interrompe geração sem truncar/substituir o painel já existente; ausência de brief/draft esperado é indicada na página.
8. As skills que alteram os dados visíveis regeneram o painel depois da persistência, inclusive nas transições que removem topics do escopo e ao final de lotes com falhas isoladas.
9. As levas YAML continuam versionadas como antes; nenhum arquivo histórico é movido ou apagado.

## Verificação prevista

Na implementação, usar fixtures temporárias cobrindo várias levas, todos os estados de topic relevantes, signals ligados e não ligados, topic autoral, brief/draft ausentes e caminhos com espaços. Verificar o HTML gerado e testar os controles de busca/filtro e navegação local. Também verificar que erros de input preservam a página gerada anteriormente e que a documentação e skills não mantêm uma obrigação conflitante de HTML por leva.

## Fora de escopo

- Alterar, remover ou renomear YAMLs de levas, briefs, drafts ou HTMLs históricos.
- Mover conteúdo entre `drafts/`, `published/` e `arquived/`.
- Mudar a seleção de topics, gates, scoring, redação, QA ou publicação.
- Fornecer edição de status dentro do HTML ou persistência de alterações feitas na página.
- Criar servidor, banco de dados, serviço em background ou atualização automática enquanto o arquivo está aberto.
