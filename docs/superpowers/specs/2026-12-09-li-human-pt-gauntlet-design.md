# Design: Humanização com revisão crítica em Gauntlet

**Status:** especificação ajustada para revisão pelo autor; aguardando validação antes do plano de execução.

## Objetivo

Usar `li-human-pt` como única skill de humanização neste projeto e ajustar o fluxo canônico para uma aplicação seguida de revisão crítica iterativa, sem repetir passes de humanização. A revisão deve remover padrões reconhecíveis de escrita de LLM sem apagar criatividade, voz, contexto necessário ou escolhas expressivas do texto.

## Problema

O fluxo operacional atual executa dois passes de `li-human-pt`, cada qual com review separado. O Gauntlet editorial admite scores a partir de 9/10 e até cinco ciclos. Isso pode repetir trabalho e deixar ambíguo se o alvo da revisão é a remoção de marcas típicas de LLM ou uma reescrita estilística mais genérica.

Há referências operacionais e históricas à skill `escrita-humana`. A skill também está instalada em mais de uma localização global, algumas possivelmente por symlink. As referências históricas precisam continuar representando o fluxo que existia quando foram produzidas; a skill antiga, porém, deve deixar de estar instalada no projeto e nas localizações globais confirmadas.

## Decisões de design

### 1. Skill oficial única

`li-human-pt` substitui `escrita-humana` em todo o fluxo canônico e em toda documentação, configuração, script, teste ou contrato operacional vigente do projeto. Isso inclui o fluxo de batch e a entrada de material do autor. A substituição deve atualizar descrições de etapa, instruções de execução, métricas e verificações para que não reste referência operacional que invoque ou exija `escrita-humana`.

Specs, planos, logs, drafts, briefs, resultados de runs e outros registros históricos ficam intactos, exceto se algum deles for uma interface operacional vigente. Eles são evidência do processo anterior, não instruções atuais.

### 2. Uma humanização, seguida de revisão crítica iterativa

Depois das etapas de pesquisa, redação, crítica e correção que já antecedem a humanização:

1. Aplique `li-human-pt` uma única vez ao artefato do draft.
2. Inicie um Gauntlet específico de revisão crítica da humanização. Cada ciclo inclui inspeção crítica independente e, se houver feedback acionável, uma correção direcionada do artefato seguida de nova revisão.
3. O limite é de três ciclos totais de review, contando o primeiro review após a humanização inicial. Portanto, pode haver a humanização inicial e, no máximo, duas correções/revisões adicionais. Não há quarto ciclo.
4. Cada review deve declarar os 14 critérios editoriais canônicos. A aprovação exige `coverage >= 0.99`, exatamente `10/10` em cada critério, ausência de `hard_failures` e ausência de correções obrigatórias pendentes.
5. Falha estrutural, evidência inválida ou falta de feedback acionável para um retry bloqueia em modo fail-closed. Se os gates não passarem até o terceiro ciclo, o topic termina `blocked`; o lote pode prosseguir para o próximo topic segundo a política atual.

O limite de três ciclos e o gate 10/10 aplicam-se a este Gauntlet da humanização. Não alteram automaticamente os limites nem os critérios de `brief_review_gauntlet`, `critique-post` ou outros usos de `run_gauntlet`. A aprovação editorial continua separada da aprovação humana em `qa-draft`.

### 3. Contexto suficiente na criação e preservação na humanização

O processo de criação do texto deve partir da perspectiva de um leitor humano que não conhece previamente a pesquisa, o caso, o agente ou a terminologia. O texto e seus parágrafos devem trazer contexto suficiente para que o leitor entenda de onde vem uma informação, a que ela se refere e por que importa; não se pode presumir conhecimento que não foi apresentado.

Exemplos de contexto a explicitar quando disponível:

- Em vez de “uma pesquisa da Gartner”, identificar qual pesquisa, quando foi feita e o que ela pretendia avaliar. Se algum desses detalhes não puder ser encontrado, declarar a limitação em vez de inventá-lo.
- Em vez de “um agente”, dizer de que tipo de agente se trata e qual tarefa executa — por exemplo, agente de IA que responde tickets, revisa código ou realiza outra função específica.

O redator deve desenvolver a explicação necessária antes de qualquer condensação para o formato de publicação. Cada parágrafo deve ser compreensível em seu contexto local: não depender de conhecimento externo presumido nem de referente ambíguo. A autonomia não exige repetir mecanicamente todos os dados em todos os parágrafos; exige que a referência necessária para compreender a afirmação esteja clara onde ela é usada.

Na humanização, o texto de entrada é a fonte de contexto e evidências a preservar. `li-human-pt` e o revisor não podem remover, abreviar até ficar ambíguo ou generalizar detalhes que sustentam a compreensão humana, a atribuição, a evidência, a tese ou a narrativa. Remover uma repetição só é aceitável se o leitor continuar recebendo a mesma informação e clareza no parágrafo pertinente. Se o texto parecer longo por conter contexto necessário, não cortar esse contexto para atingir uma preferência de concisão; encaminhar a questão ao processo editorial para reorganizar ou condensar sem perda.

O propósito da humanização é identificar e corrigir indicadores recorrentes de escrita de LLM — por exemplo, fórmulas genéricas, transições previsíveis, simetria artificial, clichês, redundância e conclusões automáticas — não tornar o texto uniformemente polido nem mais curto por padrão.

O contrato do revisor deve:

- preservar proveniência e contexto concreto de pesquisas, fatos, atores, sistemas, agentes e tarefas, verificando que o leitor entende a afirmação sem conhecimento prévio presumido;
- detectar perda de contexto, referente ambíguo, parágrafo que deixa de se sustentar localmente, enfraquecimento de evidência ou quebra do fio narrativo como regressão grave, mesmo quando a edição remove um clichê de LLM;
- preservar tese, voz, ritmo, tensão, imagens, humor, irregularidades expressivas e estruturas não convencionais quando forem intencionais e funcionarem no contexto;
- exigir evidência textual específica para chamar uma escolha de padrão de LLM; preferência pessoal por outra frase não é defeito;
- tratar alternativas estilísticas como opcionais, sem correção automática;
- aceitar uma correção sem alteração quando o texto não tiver um problema demonstrável;
- rejeitar uma correção que remova contexto necessário, enfraqueça a narrativa, ou torne o texto mais genérico, monótono ou previsível;
- avaliar o score 10 como atendimento pleno ao critério sem sacrificar criatividade, intenção ou voz, não como conformidade a uma prosa uniforme.

O revisor deve apontar explicitamente qualquer risco de regressão contextual ou criativa nos feedbacks. Correções devem ser mínimas e localizadas, salvo quando evidência concreta justificar mudança maior. Nenhum score de humanização pode ser obtido apagando informação necessária para o leitor entender e avaliar a afirmação.

### 4. Desinstalação da skill antiga

Antes de remover arquivos, inventariar as localizações confirmadas da skill `escrita-humana`, inspecionar estaticamente seu conteúdo e determinar para cada entrada se é arquivo/cópia ou symlink, registrando o destino sem seguir links para apagar alvos por acidente.

O escopo solicitado compreende a cópia do projeto e as localizações globais de `.agents`, Hermes, OpenCode, Codex e Claude no computador. Remover apenas entradas/cópias confirmadas com o nome exato da skill; não usar remoção ampla, curingas ou `--all`. Em particular, remover uma entrada symlink não deve apagar seu alvo sem confirmação explícita do caminho canônico e validação de que esse alvo é exclusivamente a skill em questão. Ao final, verificar ausência em cada localização inventariada e informar destinos ausentes ou ambíguos sem removê-los.

## Fluxo canônico resultante

O trecho final do fluxo de topic batch passa a ser:

```text
research-topic
→ brief_review_gauntlet
→ write-post
→ critique-post
→ correction_gauntlet
→ li-human-pt (uma aplicação)
→ humanization_critical_gauntlet (até 3 reviews totais; gate 10/10)
→ drafted
```

Os nomes exatos dos stages persistidos devem preservar compatibilidade razoável com os checkpoints existentes ou incluir migração/retomada fail-closed, conforme definido no plano. Um topic só pode ser marcado `drafted` depois da aprovação do Gauntlet de humanização. A aprovação humana, publicação e agendamento permanecem fora do Bloco 2.

## Componentes a atualizar

- Contrato do fluxo e regras em `AGENTS.md`.
- Skills operacionais que descrevem o lote, escrita, crítica e material autoral, incluindo `run-editorial-batch`, `write-post`, `critique-post`, `develop-author-material` e `li-human-pt`.
- Código do runner e constantes/estados do fluxo editorial; interfaces de Gauntlet e métricas de run relacionadas às revisões de humanização.
- README, mapa de skills, documentação de operação, schemas e scripts de validação/teste vigentes.
- Testes unitários e de contrato para sequência, critérios 10/10, limite de três ciclos, preservação de contexto/narrativa/criatividade, bloqueio após esgotamento e ausência da skill antiga nas instruções operacionais.

Os artefatos já existentes em `runs/`, drafts, briefs, histórico de execução, specs e planos não serão reescritos para simular o novo fluxo. Scripts de geração de painéis só serão alterados se mantiverem instruções operacionais atuais afetadas pela mudança.

## Falhas e compatibilidade

- Resposta inválida, artefato ausente, erro de persistência ou review incompleto bloqueia sem avançar o topic.
- `hard_failures`, cobertura abaixo do mínimo, score diferente de 10 em qualquer critério ou `required_fix` pendente impede aprovação.
- Retry exige feedback acionável e vinculado ao problema. O executor não deve reescrever por sugestão opcional.
- Atingir três ciclos sem aprovação registra `blocked`, último artefato/review, feedback e critérios pendentes; não tenta uma quarta vez.
- Checkpoints legados de `humanize_pass_1/2` não serão interpretados como aprovação do novo gate. A retomada deve validar a sequência e os artefatos; se não puder fazê-lo com segurança, bloqueia e pede uma nova execução explícita, sem modificar runs históricos.
- Mantêm-se a fila congelada, o isolamento por topic, a política de falha isolada, o status terminal `drafted` e a fronteira de QA humano.

## Critérios de sucesso

- O fluxo operacional vigente cita apenas `li-human-pt` para humanização.
- Cada topic passa por exatamente uma aplicação inicial de `li-human-pt`, seguida por um máximo de três ciclos críticos.
- A aprovação do gate exige coverage de pelo menos 0.99, os 14 critérios em 10/10, nenhum hard failure e nenhuma correção obrigatória pendente.
- A criação fornece contexto explícito para fontes, pesquisas, atores, agentes e tarefas, sem presumir conhecimento prévio; os detalhes não encontrados são declarados como limitações.
- Um texto sem padrão problemático pode permanecer inalterado; alternativas estilísticas sem evidência não iniciam retry.
- Os contratos e testes verificam que a humanização preserva contexto, autonomia local de entendimento, evidência, narrativa, voz e criatividade, impedindo correções que tornem a prosa opaca, genérica ou monótona.
- Falha ou esgotamento bloqueia o topic, sem ultrapassar três ciclos e sem marcar `drafted`.
- As instalações da skill `escrita-humana` são removidas apenas dos destinos confirmados, preservando outros alvos ou skills.
- Artefatos históricos e alterações preexistentes do autor permanecem intactos.

## Fora de escopo

- Substituir `li-human-pt`, alterar sua avaliação diagnóstica interna ou prometer detecção infalível de texto gerado por LLM.
- Tornar 10/10 obrigatório para outros Gauntlets fora da revisão de humanização.
- Remover `critique-post` ou `correction_gauntlet`, mudar a redação inicial, aprovação humana, publicação ou agendamento.
- Reescrever documentação histórica, runs ou posts já produzidos para refletir retroativamente o novo fluxo.
- Remover qualquer outra skill, symlink ou conteúdo não confirmado como pertencente a `escrita-humana`.
