# Design: handoff fluido para material autoral enriquecido

## Intenção

Reaproveitar o percurso da reação ao `signal_20261203_007` para que dados pesquisados e comentários do autor cheguem ao draft com contexto e rastreabilidade, sem refazer perguntas nem relaxar os gates.

## Abordagens

- **Ajustar apenas o Modo C:** menor alteração, mas deixa o Modo A sem um contrato comum para receber e enriquecer material do autor.
- **Handoff comum para Modos A e C (proposta):** compartilhar a organização de contexto, perspectiva autoral, evidências, draft e decisão de persistência; manter no Modo C as regras específicas de signal e os gates de conversão. Melhor reutilização, com alteração documental moderada.

## Decisões de design

- Capturar uma vez o material de entrada, comentários/perspectiva do autor, contexto desejado e intenção de saída (resposta, draft conversacional ou conversão explicitamente solicitada).
- Manter um pacote de trabalho conciso: contexto/questão, perspectiva autoral separada de fatos, claim ledger com evidências favoráveis e desconfirmadoras, limites e lacunas, implicação editorial e draft.
- Reutilizar o pacote em Modo A e Modo C; este último continua vinculado a um único signal real e não exige cluster.
- Apresentar um único checkpoint de conversão com metadados e limitações antes de persistir brief, draft e topic. Conversa ou aprovação de texto não concede aprovação editorial nem autorização para publicar/agendar.
- Se a conversão bloquear exclusivamente por histórico de diversidade incompleto, identificar os IDs/dimensões ausentes, preencher apenas dimensões sustentadas pelos artefatos-fonte e usar a revalidação explícita e limitada já existente. Não reabrir rejeições reais de novidade ou distância, nem reduzir gates.
- Preservar gates de pesquisa, novidade, diversidade, Gauntlet, QA e fronteiras dos blocos.

## Fora de escopo

- Não automatizar persistência, aprovação, agendamento ou publicação.
- Não alterar o contrato de seleção/checkpoints de `run-editorial-batch`, a clusterização nem o backlog.
- Não incluir no push arquivos locais ou commits pendentes que não façam parte do escopo aprovado.

## Verificação prevista

Atualizar os contratos operacionais e testes documentais pertinentes; validar o percurso sem persistência, a conversão explícita e a recuperação limitada de histórico incompleto. Para atualizar o GitHub, revisar separadamente a lista exata de commits/arquivos, pois `main` já está seis commits à frente de `origin/main` e há alterações locais pendentes.
