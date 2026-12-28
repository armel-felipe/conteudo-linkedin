# Fluxo de operação do pipeline editorial

Este diagrama representa o estado atual do projeto. A distinção principal é:

- **Manual:** uma pessoa invoca a etapa, toma a decisão ou autoriza a mutação.
- **Automatizado:** scripts e skills executam a sequência, validações e persistência
  depois da invocação manual.
- **Gate humano:** o sistema para e depende de decisão explícita da pessoa.
- **Não ativo:** automação recorrente ainda não está habilitada.

Rotas de browser do Bloco 3, em ordem: `orca_browser → browser_native → agent_desktop → playwright_mcp → stop`. Registrar o motivo de cada fallback e a evidência da rota efetiva; mutação ambígua exige fail-closed.

```mermaid
flowchart TD
    START([Invocação humana explícita])

    subgraph B1[Bloco 1 — Pesquisar e escolher]
        D[discover-signals<br/>coleta de sinais]
        A[analyze-discussions<br/>opcional]
        C[cluster-signals<br/>agrupar sinais]
        S[score-opportunities<br/>pontuar oportunidades]
        Q1[(Backlog<br/>ready_for_research)]
        D --> A --> C --> S --> Q1
    end

    subgraph B2[Bloco 2 — Gerar o post]
        BATCH[run-editorial-batch<br/>fila congelada + checkpoints]
        R[research-topic<br/>gera brief]
        BG[brief_review_gauntlet]
        W[write-post]
        CG[critique + correction_gauntlet]
        H[li-human-pt uma vez<br/>humanize_gauntlet]
        Q2[(Draft<br/>content/drafts/)]
        BATCH --> R --> BG --> W --> CG --> H --> Q2
    end

    AUTHOR[develop-author-material<br/>Modo A / Modo B / Modo C]
    CONVERT{Modo A: converter e salvar;<br/>Modo C: pedido explícito<br/>para transformar a reação em post e salvar?}
    TEMP[Resposta conversacional<br/>sem topic/post persistido]
    AUTHOR --> CONVERT
    CONVERT -->|não / Modo B| TEMP
    AG[Novelty + diversity<br/>fail-closed; sem keyword discovery]
    AT[Topic origin author_material<br/>drafted + draft_file; sem backlog]
    BLOCKED[Topic bloqueado<br/>QA/agendamento não elegíveis]
    CONVERT -->|sim, após Modo A ou C| AG
    AG -->|passa| AT
    AG -->|falha| BLOCKED

    SIGNAL_DISCUSSION[Pedido explícito para<br/>analisar o debate de um signal]
    DISCUSS[analyze-discussions<br/>um signal + histórico pertinente]
    DISCUSSION[(discussion anexada<br/>ao signal)]
    SIGNAL_REACTION[Pedido explícito para<br/>reagir ao signal]
    SIGNAL_DISCUSSION --> DISCUSS --> DISCUSSION
    SIGNAL_REACTION --> AUTHOR

    subgraph B25[Bloco 2.5 — QA]
        QA{Decisão humana sobre o draft}
        EDIT[Solicitar modificação<br/>ou editar diretamente]
        APPROVE[Aprovar e autorizar agendamento/publicação]
        DISCARD[Descartar]
        QA -->|modificar| EDIT --> Q2
        QA -->|aprovar| APPROVE
        QA -->|descartar| DISCARD
    end

    subgraph B3[Bloco 3 — Publicar/agendar]
        ORCA[orca_browser<br/>aba Orca do worktree]
        OPEN[browser_native<br/>navegador embutido do agente]
        AGENT[agent_desktop<br/>Chrome aberto + conta confirmada]
        SHOT[Screenshot quando disponível]
        NATIVE[Visão nativa ou árvore de acessibilidade]
        IA{Visão nativa disponível?}
        ANALYZER[image-analyzer<br/>modo de visão, se necessário]
        MCP[playwright_mcp<br/>perfil próprio; auth_required se sem login]
        PW[Playwright read-only<br/>diagnóstico]
        MUT[Mutação autorizada<br/>publicar/agendar/reagendar]
        VERIFY[Confirmar toast + lista de<br/>Publicações agendadas]
        MOVE[(Mover arquivo para<br/>content/published/)]
        ORCA --> SHOT --> NATIVE --> IA
        OPEN --> SHOT
        IA -->|sim| MUT
        IA -->|não ou falhou| ANALYZER
        ANALYZER -->|concluiu| MUT
        ORCA -->|indisponível antes do envio| OPEN
        OPEN -->|indisponível antes do envio| AGENT
        ANALYZER -->|não concluiu| AGENT
        AGENT -->|não concluiu| MCP
        MCP -->|não concluiu| PW
        AGENT --> MUT
        MCP --> MUT
        MUT --> VERIFY --> MOVE
    end

    REG[Atualizar marker +<br/>scheduling-registry.yaml]
    STOP([stop / fail-closed])
    AUTO[Automação recorrente<br/>não ativa no estado atual]

    START -->|pedido de descoberta/por leva| D
    START -->|pedido explícito para analisar o debate| SIGNAL_DISCUSSION
    START -->|pedido explícito para reagir ao signal| SIGNAL_REACTION
    Q1 -->|pedido explícito atual de lote| BATCH
    Q2 --> QA
    AT --> Q2
    APPROVE --> OPEN
    MOVE --> REG
    VERIFY -.falha ou estado ambíguo.-> STOP
    MUT -.mutação ambígua.-> STOP
    AUTO -.adiada.-> STOP

    classDef manual fill:#fff7ed,stroke:#f97316,color:#7c2d12,stroke-width:2px
    classDef automated fill:#ecfdf5,stroke:#10b981,color:#064e3b,stroke-width:2px
    classDef gate fill:#fef2f2,stroke:#ef4444,color:#7f1d1d,stroke-width:2px
    classDef artifact fill:#eff6ff,stroke:#3b82f6,color:#1e3a8a,stroke-width:2px
    classDef deferred fill:#f1f5f9,stroke:#64748b,color:#334155,stroke-width:2px,stroke-dasharray:5 5

    class START,QA,EDIT,APPROVE,DISCARD manual
    class D,A,C,S,BATCH,R,BG,W,CG,H,OPEN,SHOT,ANALYZER,PW,MUT,VERIFY,REG automated
    class IA,STOP gate
    class Q1,Q2,MOVE artifact
    class AUTO deferred
```

## Resumo do estado atual

| Área | Manual | Automatizado | Estado |
|---|---|---|---|
| Pesquisa e escolha | Invocar o bloco e decidir quando aprofundar | Coleta, clusterização, scoring e persistência | Ativo |
| Geração do post | Invocar o lote | Fila congelada, checkpoints, gauntlets e falha isolada | Ativo |
| QA | Ler, aprovar, pedir alteração ou descartar | Validações de contrato e persistência | Gate humano obrigatório |
| Publicação/agendamento | Autorizar a mutação e o horário | Navegação assistida, screenshots, validação e registro | Ativo, com sessão logada |
| Automação recorrente | Definir/autorizar quando retomada | Execução hospedada independente | Não ativa; adiada |

## Regra de fronteira

Nenhum bloco chama automaticamente o bloco seguinte. A pessoa invoca cada rodada,
e o sistema só avança depois dos gates definidos para aquela fronteira.

## Requests sobre signals, retry e recuperação

Um pedido limitado a um signal usa a rota específica do signal; não é autorização
para chamar `run-editorial-batch next` nem para processar topics não relacionados.
Retomar um lote exige pedido atual e explícito para executar/continuar aquele lote.

Quando `attempt` retorna `review_retry`, o runner já validou estado, ação, ciclo,
artefato/caminho, journal e evidência órfã sem gravar estado. Preserve o payload e
o artefato, confirme com `next` a mesma ação e peça uma única review nova. Uma
segunda review inválida ou a indisponibilidade do revisor leva a `block`.
`review_block` carrega hard failures explícitas e não aceita aprovação substituta.
Erro operacional ou divergência de journal/intent exige parar para inspeção.

Recuperação não reabre o run bloqueado. Com autorização explícita, `recover`
cria outro run ligado à origem; a origem permanece inalterada, todos os gates
normais continuam valendo e qualquer divergência ou symlink nos caminhos de
evidência falha fechado. Uma recuperação inicial só retoma com estado vazio
verificado ou um único intent completo do primeiro stage.

## Histórico canônico dos gates autorais

Na conversão autoral, novidade compara com topics publicados; diversidade considera
publicados, arquivados e os estados ativos relevantes. A leitura é recursiva em
`research/topics/`: um registro atual na raiz prevalece sobre snapshots arquivados
com o mesmo ID, cópias arquivadas idênticas contam uma vez e cópias arquivadas
divergentes exigem seleção revisada em
`research/topics/archive/topic-history-canonical.yaml`. Conflitos, arquivos inválidos
ou dimensões históricas necessárias ainda desconhecidas bloqueiam a conversão; não
são motivo para ignorar registros, reduzir o limiar ou promover o topic. O bloqueio
preserva draft e brief, e o topic autoral continua fora do backlog.

## Escopos de revisão Gauntlet

Reviews antigas sem `review_scope` usam `strict`: coverage >=0.99, os 14 critérios >=9/10, hard failures e feedback vazios. `brief_review_gauntlet` usa `factual`: coverage, hard failures e credibilidade, uso de evidências, risco de alucinação e rastreabilidade são gates; estilo é diagnóstico. Crítica usa `editorial`: `required_fix`, coverage e hard failures bloqueiam; `optional_suggestion` não provoca retry. O `humanize_gauntlet` usa `humanization`: uma única aplicação prévia de `li-human-pt`, até três reviews totais e os 14 scores exatamente em 10/10; exige coverage >=0.99, ausência de hard failures e nenhum required fix pendente. O revisor só marca um required fix diante de padrão de LLM identificável, nunca por mera preferência estilística. Deve preservar contexto da fonte, identidade/tarefa dos agentes, clareza local dos parágrafos, evidência, narrativa, criatividade e voz. O QA humano continua obrigatório.

## Contexto necessário na criação do texto

O redator não presume que o leitor conhece a fonte ou o caso. Quando disponíveis, nomeia a pesquisa, quando foi feita e o que pretendia avaliar; identifica que tipo de agente/ator está envolvido e qual tarefa executa. Cada parágrafo precisa ser compreensível em seu contexto local. Detalhes não localizados são declarados como lacunas, não inventados. A humanização não corta nem generaliza esse contexto para deixar o texto mais curto.

## Tamanho e duas entradas do Bloco 2

Desenvolver primeiro o argumento e contexto completos; buscar 2.750–3.000 caracteres na versão publicável, sem contar o bloco interno de fontes. 2.750 é alvo, não mínimo obrigatório nem gate; não alongar artificialmente texto completo. Só a versão pronta para publicação tem teto absoluto de 3.000 caracteres. Não cortar contexto ou ideia central silenciosamente: apresentar duas opções ao autor quando uma ideia central não couber. No `run-editorial-batch`, a versão contextual é interna ao `write-post`, sem novo stage, persistência ou alteração da fila `ready_for_research`/checkpoints; crítica e reviews avaliam a versão publicável. `develop-author-material` atende texto/pergunta fornecidos pelo autor sem selecionar topic ou mexer no backlog; resposta padrão fica na conversa, e artefatos necessários à revisão usam temporários aprovados com `persistence_dir=None` (e `--save-dir` temporário para bruto), removidos ao final.

## Modo diversidade do Bloco 1

Quando a rodada for executada em modo diversidade, `discover-signals` combina aproximadamente
metade das queries atuais com metade das `exploratory_questions` configuradas em
`config/frentes.yaml`. Cada signal/topic pode registrar contexto, mecanismo, ator e tipo de
mudança. O scoring calcula a distância em relação aos topics recentes; esse critério ajuda a
variar assuntos dentro da mesma frente, mas não substitui o gate de novidade. O HTML versionado
da leva mostra a distribuição e alerta quando um mecanismo concentra a pauta.
