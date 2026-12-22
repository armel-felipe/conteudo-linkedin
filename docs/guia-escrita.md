# Guia de Escrita e Preenchimento de Conteúdo — LinkedIn

Fonte única de regras editoriais. As skills e o `AGENTS.md` referenciam este arquivo; mudanças editoriais entram aqui primeiro.

## 1. Formato

- 2.750–3.000 caracteres como faixa-alvo do texto publicável, sem contar o bloco interno de fontes.
- 2.750 caracteres não é mínimo obrigatório nem gate: não alongar artificialmente um texto completo para alcançar o alvo; abaixo da faixa continua válido quando o argumento está completo.
- Não cortar contexto, evidência ou ideia central para caber na faixa. Se uma ideia central não couber, apresentar duas opções concretas de corte ao autor.
- O antigo teto de aproximadamente 1.600 caracteres deixa de funcionar como teto intermediário.
- Teto absoluto da versão pronta para publicação: 3.000 caracteres de texto, sem contar o bloco interno de fontes.
- A versão de desenvolvimento não tem teto de caracteres: construir primeiro o argumento e contexto completos; condensar depois, sem cortar silenciosamente uma ideia central.
- A versão de desenvolvimento é etapa de trabalho, não uma entrega longa adicional por padrão.
- Formato de publicação: texto + imagem (anexo manual na publicação).

## 2. Estrutura e fecho

- A arquitetura do post é escolhida depois da pesquisa, quando as evidências disponíveis e o objetivo do autor já estão claros.
- A pergunta final é opcional. O fecho pode ser uma conclusão, uma implicação operacional ou uma pergunta genuína que abra conversa; não acrescentar pergunta só para cumprir um formato.
- O critério legado `pergunta final` no schema de revisão mede a adequação do fecho — conclusão, implicação ou pergunta — e não exige que o post termine com uma pergunta.

## 2b. Etapas de desenvolvimento e publicação

**Etapa de desenvolvimento:** depois da pesquisa, montar o raciocínio completo, com contexto e evidências, sem aplicar o limite de 3.000 caracteres. Preservar títulos, ordem, tese e voz do autor por padrão. Revisar o argumento completo antes de decidir o que condensar; não corte silenciosamente uma ideia central.

**Etapa de publicação:** preparar a versão final para LinkedIn buscando 2.750–3.000 caracteres de texto; o bloco interno de fontes não entra na contagem. 2.750 não é mínimo obrigatório: não preencher espaço com repetição ou contexto dispensável, e manter abaixo do alvo quando o texto completo não se beneficia de mais conteúdo. O teto absoluto é 3.000 caracteres. Informar as nuances ou evidências relevantes que ficaram de fora; se a condensação exigir remover uma ideia central, oferecer duas opções ao autor. Não entregar a versão longa além da final por padrão.

No lote de topics, `write-post` faz internamente a versão contextual antes da condensação. Isso não cria stage ou persistência adicional e não altera a seleção `ready_for_research`, a fila congelada ou os checkpoints de `run-editorial-batch`. `critique-post` e as revisões humanas avaliam a versão pronta para publicação.

## 3. Leitor-alvo e premissas

- O leitor NÃO conhece os casos das fontes. Ele não viu o thread do Reddit, não leu o artigo, não acompanhou o anúncio. Todo caso citado precisa se sustentar sozinho dentro do post.
- Premissas do leitor: opera ou lidera operações (logística, delivery, fulfillment, CX), entende prazo/custo/SLA sem explicação, NÃO acompanha o noticiário de IA em tempo real e desconfia de hype.
- Escrever para esse leitor significa: nenhum caso, número ou termo de mercado entra sem contexto mínimo para ser entendido de primeira.
- Identifique concretamente a origem e o escopo da informação. Em vez de “uma pesquisa da Gartner”, diga qual pesquisa, quando foi feita e o que pretendia avaliar quando esses dados estiverem disponíveis; se não estiverem, declare a lacuna e não invente título, data ou método. Em vez de “um agente”, diga que tipo de agente é e qual tarefa executa (por exemplo, agente de IA que responde tickets ou revisa código).
- Cada parágrafo deve ser compreensível em seu contexto local, sem conhecimento prévio presumido ou referente ambíguo. O leitor deve conseguir identificar o sujeito, a situação, a decisão ou ação, o critério e o efeito relevantes. Não repita mecanicamente dados já claros, mas não remova o contexto necessário para entender e avaliar uma afirmação.
- Contexto sem metadiscurso: explique o caso diretamente na narrativa. Não escreva “para quem não viu a fonte”, “para quem não acompanhou” ou equivalentes; essas frases denunciam o andaime do processo.

## 4. Completude narrativa e evidências

O caso precisa se sustentar para um leitor que não conhece as fontes. Use os quatro batimentos — promessa → quebra → reação → custo — somente quando houver evidência para cada etapa relevante. Eles são uma opção de narrativa de caso, não uma obrigação para todo post. Se uma etapa não estiver sustentada, marque-a como desconhecida ou não aplicável, ou escolha outra arquitetura; nunca preencha a lacuna por inferência nem invente detalhes para completar uma sequência. Detalhes concretos da pesquisa podem dar corpo à narrativa quando sua origem estiver no brief.

## 5. Fio narrativo

- A abertura segue a arquitetura escolhida: em posts de tese ou análise, pode começar pela regra do autor; em posts guiados por caso ou decisão, pode começar por um fato ou decisão verificados e derivar depois a leitura de liderança. No segundo caminho, estabeleça já na abertura a tensão analítica que torna o caso relevante — ele não deve virar notícia isolada com opinião carimbada no fim.
- Cada parágrafo puxa o próximo por uma progressão adequada à arquitetura escolhida, não por justaposição de evidências.
- Evitar carimbo recorrente de opinião ("A leitura que eu faço:") em todo post: o aprendizado deve ser consequência natural da história. O carimbo pode aparecer, mas não como fórmula fixa de fechamento.

## 6. Seleção da estrutura narrativa

Depois de inspecionar as evidências, escolha a arquitetura que melhor acompanha o material e o objetivo do autor. As sete opções iniciais e seus gatilhos são:

1. **Narrativa de caso** — há um caso concreto cuja expectativa, ruptura, resposta e consequência podem ser sustentadas. Use os quatro batimentos apenas quando todos forem evidenciados; etapas sem suporte ficam desconhecidas/não aplicáveis ou são omitidas.
2. **Decisão sob pressão** — o material documenta uma decisão em contexto de incerteza, incluindo informação disponível ou lacunas, opções/trade-offs, decisão e consequência.
3. **Mecanismo operacional** — a contribuição está em explicar como algo funciona e onde ocorre uma mudança ou falha, quem é afetado e qual consequência observável decorre.
4. **Conflito de interesses** — evidências mostram atores com posições ou incentivos diferentes; explicite quem controla, paga ou ganha, inclua contraponto e derive uma implicação sustentada.
5. **Número com contexto** — uma métrica é central e requer esclarecer o que mede, o que exclui, qual recorte/comparação permite e que conclusão limitada autoriza.
6. **Antes/depois** — há estados anterior e posterior comparáveis, uma intervenção identificável, mecanismo plausível e resultado observado com seus limites.
7. **Tese analítica** — evidências diversas sustentam uma afirmação; organize-as com objeção ou limites pertinentes e uma conclusão calibrada.

São arquiteturas, não templates para preencher. Outras estruturas são válidas quando nenhuma opção se ajusta: escolha a que serve à evidência e justifique brevemente. Não complete lacunas com suposições para encaixar o material. Cada evidência deve ter função narrativa (provar, complicar ou resolver); dados interessantes sem função não bastam.

Varie aberturas, organização do corpo e fechos quando isso couber, e observe padrões recentes para evitar repetição. Essa variação formal não é rotação mecânica: nunca troque uma arquitetura apropriada apenas para alternar formatos. A abertura pode antecipar a conclusão, desde que o desenvolvimento a sustente.

## 7. Critérios de qualidade

- Experiência concreta > conceito.
- Densidade: uma ideia por post.
- Apresentar os dois lados de um debate antes de tomar posição, quando isso ajudar a esclarecer a tese.
- Alternar análise de mercado com experiência ou observação própria.
- Usar mecanismos operacionais concretos: prazo, custo, qualidade, dados, decisão, escala e execução.
- Para posts longos, explicitar a promessa logo na abertura.
- Liderança parte de tensão prática, não de frase motivacional.

## 8. Voz observada do autor

- Primeira pessoa quando a experiência ou a conclusão é do autor: "na prática, esbarro", "a leitura que eu faço".
- Tom profissional, direto e analítico, com marcas coloquiais pontuais: "Olha, acho...", "Sei lá", "isso é ouro", "Bora pra frente".
- Parágrafos curtos a médios, com progressão de situação para análise, decisão e aprendizado.
- O fecho pode ser conclusão, implicação ou pergunta genuína; a pergunta final é opcional.
- Contrastes são usados para organizar o raciocínio, mas devem carregar uma diferença real, não virar fórmula automática.

## 8b. Coerência e acabamento de estilo

Como diagnóstico editorial, verificar se:

- Há um fecho principal por texto; evitar conclusões múltiplas que repetem a tese.
- Contrastes substantivos foram preservados; revisar contrastes repetidos usados apenas para ênfase ou ritmo.
- Transições que anunciam ou resumem sem avançar contexto, evidência ou raciocínio podem ser cortadas.
- Vocabulário, cadência, opiniões e estrutura deliberados do autor foram preservados. Em rascunhos de material autoral, manter tese e ordem por padrão.

Edits de estilo não devem alterar fatos, tese, estrutura central, contexto ou evidências apenas para obter concisão estética. Humanização não pode abreviar ou generalizar fonte, agente, tarefa ou explicação até que o leitor perca contexto: não cortar contexto necessário para o leitor. Se o tamanho parecer excessivo por causa de informação necessária, devolver a decisão à etapa editorial para reorganizar ou condensar sem perda, não apagar contexto no passe de `li-human-pt`.

Este diagnóstico é apenas consultivo: não cria gate, nota mínima, retry ou bloqueio, e não exige edição em todo draft. O feedback deve citar o trecho específico e oferecer uma sugestão proporcional.

## 9. Ajustes aprendidos em revisão humana (2026-09-14, topic_20260914_04)

- **Explicitar o sujeito**: "agentes de IA" em vez de "agentes" solto.
- **Batidas da história com conectores narrativos, não rótulos secos**: "A promessa do processo é que o humano no loop aprova o que importa. Então, logo depois veio a quebra:" em vez de "A promessa: ... A quebra veio depois:". A estrutura dos 4 batimentos permanece, mas costurada como narrativa falada.
- **Veredicto com marca de primeira pessoa e como provocação**: "Fica uma provocação ao framework: a aprovação antiga deveria continuar valendo? Eu penso que não deveria." em vez de "O framework pergunta: ... Não deveria.". O "eu penso que" antes do veredicto é assinatura do autor.
- **Trocar aforismo por instrução prática**: "Para evitar esses problemas, o melhor é acompanhar de perto a execução:" em vez de "O controle que vale vive perto da execução:". Menos frase de efeito, mais mecanismo acionável.
- **Hedge epistêmico em leitura de mercado**: "O mercado parece estar tratando esse assunto como função de C-level" em vez de "O mercado trata isso como...". Não carimbar certeza sobre movimento de mercado.
- **Decisão vira recomendação direta ao leitor no imperativo**: "Antes de dar autonomia para seu agente, defina o gate. E garanta um humano com tempo e contexto para dizer não." em vez de "A decisão que eu tomo: antes de dar autonomia, defino o gate. E garanto...". A experiência própria abre o post; o fechamento prático fala com o leitor.
- **Pergunta final ecoa as dimensões do mecanismo**: "quem aprova os writes dos seus agentes, e tem autoridade, processo e tempo de verdade para barrar?" — incluir na pergunta os mesmos critérios da decisão (autoridade, processo, tempo), não só um adjetivo ("de verdade").

## 9b. Clareza de termos operacionais

Todo termo operacional citado precisa ter significado imediato no contexto do post, sem depender de gíria de report. Em especial:

- “Rapidez” e “velocidade” em última milha significam promessa de prazo curto / entrega no menor tempo possível, não velocidade do veículo. Quando aparecerem, escrever prazo curto, entrega mais rápida ou “no menor tempo possível”, e reservar “velocidade” para contextos em que o sentido for óbvio.
- “Previsibilidade” e “confiabilidade” significam cumprir a janela prometida de forma repetida.
- “WISMO”, “FCR”, “SLA” e siglas do setor só entram com o mecanismo claro para quem não é da área (o que mede, o que sinaliza).
- Números percentuais de pesquisa sempre entram com o denominador explícito: 55,7% de quê? 88,4% do quê? Contra qual grupo?
- Toda lista de indicadores precisa declarar o que está sendo medido. Não escrever “cinco sinais” ou “três métricas” sem completar a relação: sinais de quê, para qual decisão e com que consequência operacional.
- Toda expressão abstrata ou metáfora operacional precisa ser traduzida na primeira ocorrência. Explicar o que significa no caso concreto, quem age, qual decisão está em jogo, qual indicador ou critério orienta a escolha e qual consequência aparece. Se “proteger o padrão”, “dar autonomia”, “ganhar eficiência” ou expressão equivalente puder ser lida de mais de uma forma, substituir por uma descrição observável.
- Antes da entrega para validação, aplicar o teste de compreensão imediata: um leitor que não viu a pesquisa deve conseguir explicar com as próprias palavras o sujeito, a situação, a decisão, o critério e o efeito de cada parágrafo. Se não conseguir, o texto ainda não está pronto.

O revisor deve apontar como falha qualquer percentual com denominador implícito ou termo métrico ambíguo.

## 10. O que evitar

- Frases genéricas de IA: "Em um mundo cada vez mais...", "A inteligência artificial veio para...", "Mais do que nunca...", "Não é sobre X, é sobre Y...".
- Posts conceituais sem experiência concreta.
- Afirmações sem evidência: em drafts de topics, toda afirmação factual deve estar sustentada pelo brief; em material autoral, só pode ser usada se for rastreável ao registro de evidências da skill `develop-author-material`. Sinalizar ao autor lacunas, contradições e incertezas para decisão, sem apresentá-las como fatos confirmados.
- Frases de efeito que substituem uma decisão, um mecanismo ou uma consequência operacional.
- Transformar toda publicação em uma sequência previsível de tese, contraponto e pergunta sem preservar a experiência concreta.
- Post longo sem promessa explícita.

## 10b. Hashtags (obrigatório)

Todo draft aprovado termina com **3 a 5 hashtags**, ao final do texto publicado, antes do bloco interno de fontes.

- **Trazidas pelas fontes.** As hashtags vêm do material pesquisado: cada sinal carrega `source.source_hashtags`, extraídas do post/artigo original. O gerador prioriza essas hashtags reais — não inventa vocabulário próprio.
- **Fallback só quando a fonte não traz.** Se os sinais do topic não tiverem hashtags, o gerador deriva do tema (mecanismo central e pilar). Nesse caso, a origem fica registrada como `mecanismo` ou `pilar`, não como `fonte`.
- **Ruído é filtrado.** Hashtags de alcance de plataforma (`#fyp`, `#viral`, `#TechTok`), de identidade (`#COO`, `#Founders`) e truncamentos da fonte (`#Accounta`) não entram.
- **Formato:** PascalCase, sem acento e sem espaço (`#UltimaMilha`, `#AIgovernance`).
- **Registrar a origem.** Cada hashtag tem uma linha de justificativa ligando-a ao sinal que a trouxe.

Gerar com:

```bash
python hashtags.py <topic_id> --explain
```

Exemplo (topic de última milha, hashtags trazidas pelas fontes):

```text
#Delivery #Logistics #SupplyChain #Trucking
```

## 11. Fontes e não-invenção

- Todo fato de draft originado de topic tem origem no brief, com fonte/URL/data. Em material autoral, os fatos usados devem ser rastreáveis ao registro de evidências da skill `develop-author-material`, com fonte/URL/data.
- Todo draft deve registrar as fontes efetivamente usadas, com título, URL e data, em um bloco interno delimitado por `<!-- fontes: registro interno, nao publicar -->` e `<!-- fim do bloco de fontes -->`. Esse bloco não faz parte do texto publicado e é removido no Bloco 3. Para drafts de topics, as fontes vêm do brief; para material autoral, vêm do registro de evidências, sem exigir brief inexistente.
- Não generalizar números de pesquisa além do que a fonte afirma; não tratar pesquisa de empresa como consenso de mercado.

## 12. Revisão e QA

- Todo post passa pela skill oficial `li-human-pt` antes da aprovação.
- No fluxo atual, `li-human-pt` é aplicada uma única vez e seguida por `humanize_gauntlet`: até três reviews totais, com todos os 14 critérios em 10/10, `coverage >= 0.99`, nenhum `hard_failure` e nenhum `required_fix` pendente. O gate não autoriza uniformizar prosa nem cortar contexto; padrões de LLM exigem evidência textual concreta.
- As cinco notas e o veredicto produzidos pela skill são estimativas diagnósticas, não gates de aprovação.
- Contrato de revisão: `docs/schemas/gauntlet-review.json`.
- Aprovação de artefato exige `coverage >= 0.99`, todos os critérios `>=9/10`, `hard_failures` vazio e `evidence` com contexto do leitor, cadeia causal, decisão, consequência, limites e anchors literais.
- `approved` é marco editorial humano, carimbado no `qa-draft`; o arquivo permanece em `content/drafts/` até o Bloco 3.

## 13. Material fornecido pelo autor

Há duas entradas explícitas, detalhadas operacionalmente em `.agents/skills/develop-author-material/SKILL.md`:

- **Rascunho integral:** pesquisar afirmações factuais e contexto do texto; buscar fontes primárias e independentes quando disponíveis; enriquecer com contexto pertinente e rastreável. Preservar títulos, ordem e tese por padrão. Não remover títulos, reordenar ou alterar a tese sem pedido explícito. Distinguir fatos confirmados, afirmações sem suporte e incertezas para decisão do autor; afirmações factuais citadas no draft devem ser rastreáveis pelo registro de evidências, e as fontes registradas no bloco interno são as efetivamente usadas, não necessariamente herdadas de brief. Revisar o texto conforme este guia. Após crítica, revalidação e humanização, termina em draft `drafted` e convite ao QA humano posterior, sem executá-lo automaticamente. A entrega padrão é na conversa, fora do pipeline e sem persistência. Só salvar em `content/drafts/` mediante pedido explícito; se o autor pedir que o rascunho vire post, também criar topic `origin: author_material` ligado por `draft_file` e brief de evidências.
- **Consulta parcial:** pesquisar a dúvida ou trecho delimitado e responder ao autor de forma concisa, com fontes, datas e incertezas. Não editar, substituir nem criar versão modificada do draft, nem persistir alteração. Só incorporar a resposta ao texto após pedido explícito; nesse caso, seguir a entrada de rascunho integral e seus gates de revisão.

Material autoral convertido explicitamente em post não passa pela busca de keywords, geração de signals, clustering, score-opportunities ou backlog do Bloco 1. Modo A ainda pesquisa as afirmações e o contexto; a conversão cria um topic de origem autoral em `drafted` somente após os gates fail-closed de novidade e diversidade. O topic não conta para a meta de cinco nem entra em `content/backlog.md`. A pesquisa não autoriza aprovação: o QA humano marca `approved`; só depois o Bloco 3 pode agendar ou publicar. Material autoral sem pedido de conversão continua fora do fluxo de topics e sem persistência padrão.
