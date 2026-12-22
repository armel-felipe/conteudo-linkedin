# Design: protocolo operacional para pedidos sobre signals

## Intenção

Evitar que pedidos sobre um signal parem em uma etapa intermediária, confundam sobreposição temática com duplicidade ou transfiram ao autor trabalho que o agente pode fazer.

## Abordagem escolhida

Adicionar uma regra local ao `AGENTS.md` da raiz. Ajuste apenas de sessão não persiste; alterar skills compartilhadas ampliaria o escopo sem necessidade.

## Escopo e restrições

- Identificar o resultado pedido e avançar até o próximo gate útil, sem cruzar fronteiras dos blocos.
- Respeitar pedido limitado a um signal, comparando-o com sinais relacionados e histórico sem processar a leva inteira.
- Avaliar separadamente sobreposição, novidade e diversidade; não concluir “duplicado” sem demonstrar a comparação.
- Se houver bloqueio, explicar a evidência ou requisito específico; não devolver a etapa seguinte ao autor como trabalho.
- Não relaxar gates, aprovar/publicar automaticamente nem alterar skills compartilhadas.

## Critério de sucesso

Uma solicitação sobre signal produz análise e avanço compatíveis com o escopo solicitado, ou um bloqueio específico e verificável, sem exigir que o autor repita instruções ou faça a investigação disponível ao agente.
