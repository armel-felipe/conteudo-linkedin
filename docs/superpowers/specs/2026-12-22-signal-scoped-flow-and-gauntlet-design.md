# Design: fluxo editorial restrito ao pedido atual

## Intenção

Evitar que a existência de um lote/checkpoint antigo seja confundida com
autorização para retomá-lo quando o pedido atual é sobre um signal, e impedir
que uma review factual incompleta consuma um ciclo e bloqueie um topic.

## Abordagem escolhida

Clarificar a precedência do pedido humano mais recente nos contratos operacionais
e na documentação de entrada. Um checkpoint identifica estado; sozinho, não
autoriza execução. Pedidos de aprofundamento de signal permanecem no escopo de
signal; lote só inicia ou retoma mediante pedido explícito de lote.

Na validação factual, rejeitar antes do journal qualquer review que não associe
um `required_fix` a cada critério factual abaixo de 9/10 ou que não associe um
`required_fix` a um gap declarado quando a coverage for inferior a 0.99. Assim,
o ciclo permanece disponível para uma review corrigida sem relaxar o gate.

O reporte de estado usará a fonte correta para cada afirmação: manifesto para
estado persistido, `next` para próxima ação, execução externa para trabalho em
curso e caminho temporário para artefato ainda não canônico. Não será criado um
novo estado persistente nem alterado o schema do runner.

## Alternativas consideradas

- **Adicionar roteamento automático e novos estados ao runner:** rejeitada;
  o runner não conhece a intenção do pedido atual e isso ampliaria o contrato
  de persistência sem resolver a precedência conversacional.
- **Pedir confirmação para todo pedido sobre signal:** rejeitada; o contrato já
  permite avançar dentro do escopo autorizado. A distinção útil é entre
  aprofundamento de signal, reação/post e lote.
- **Bloquear somente no classificador de ciclo:** rejeitada; valida tarde,
  depois de gravar a review, e pode tornar terminal um erro de formato reparável.

## Restrições

- Não processar a leva inteira para um pedido limitado a um signal.
- Não chamar `run-editorial-batch next` apenas porque existe checkpoint.
- Não relaxar gates de novidade, diversidade ou Gauntlet.
- Não atravessar fronteiras de bloco, aprovar ou publicar automaticamente.
- Não editar journals, estados ou manifestos manualmente.
- Manter `coverage >= 0.99` e os quatro critérios factuais em pelo menos 9/10.

## Critério de sucesso

Um pedido atual sobre um signal não avança lote antigo nem cria topic/draft sem
pedido. Uma review factual abaixo do gate, mas incompleta, é recusada antes de
mutação do checkpoint, permitindo reapresentação no mesmo ciclo. A documentação
explica como distinguir próximo passo, execução ativa, artefato temporário e
checkpoint persistido.
