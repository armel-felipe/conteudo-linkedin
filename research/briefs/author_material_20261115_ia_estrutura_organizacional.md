# Brief de evidências — Material autoral

- **Material:** `content/drafts/author_material_20261115_ia_estrutura_organizacional.md`
- **Idioma/região:** português brasileiro (pt-BR)
- **Pergunta neutra:** o que as fontes recentes permitem afirmar sobre a adoção de agentes de IA na Accenture e sobre mudanças possíveis na estrutura organizacional?
- **Tese do autor:** a IA não apenas automatiza tarefas; ela pressiona o desenho das organizações, sem eliminar a necessidade de decisão, responsabilidade e coordenação humanas.
- **Arquitetura:** tese analítica. Duas fontes recentes sustentam o enquadramento; as implicações de liderança permanecem explicitamente como análise do autor.
- **Plano de busca:** verificar a afirmação factual da CNN Brasil na matéria indicada e a interpretação sobre organogramas na publicação primária da Korn Ferry. Busca favorável e desconfirmadora: conferir, respectivamente, se as fontes sustentam a equivalência de capacidade e a hipótese de uma estrutura com base menor/meio mais amplo; conferir também se os textos apresentam isso como quadro já consolidado ou como projeção.
- **Rotas:** `news → grounding` e `company_blogs → grounding`, conforme `config/sources.yaml`. O diagnóstico do Last30Days indicou `grounding` disponível. A ferramenta de busca web do host não retornou resultados nesta execução; os dois URLs fornecidos foram abertos diretamente. Não foi feita busca comunitária adicional nem obtida uma terceira fonte independente.

## Registro de evidências

| Afirmação | Status | Fonte e suporte | Limites |
|---|---|---|---|
| A Accenture opera mais de 2 mil agentes de IA em operações internas. | Confirmada pela fonte indicada | CNN Brasil, “IA transforma consultoria: 2 mil agentes substituem 10 mil pessoas”, 13/11/2026. A matéria atribui o dado a Rodolfo Eschenbach e descreve a área de operações. | Declaração em entrevista, não auditoria independente. |
| Eschenbach estimou o trabalho dos agentes como equivalente ao de aproximadamente 10 mil pessoas. | Confirmada pela fonte indicada | CNN Brasil, mesma matéria: a resposta citada é “mais ou menos 10 mil pessoas”. | É uma equivalência aproximada declarada pelo executivo; a matéria não detalha metodologia de cálculo. |
| O uso de IA reduziria a necessidade de crescimento proporcional do quadro. | Confirmada com nuance | CNN Brasil, mesma matéria: Eschenbach diz que a empresa continua crescendo receitas e precisa contratar menos do que contrataria sem a tecnologia. | A fonte distingue menor ritmo de contratação de uma redução atual do quadro. O draft preserva essa nuance ao falar em “menor necessidade de expansão proporcional”. |
| A estrutura de projetos pode ficar mais enxuta e mais sênior. | Confirmada pela fonte indicada | CNN Brasil, mesma matéria, seção “Análise mais rápida, equipes mais seniores”. | Relato sobre a Accenture; não generalizar como resultado universal. |
| A Korn Ferry discute organogramas com base de funções de entrada mais estreita e meio mais amplo. | Confirmada com ressalva | Korn Ferry, “The Org Chart Goes Trapezoidal”, 10/11/2026. O artigo diz que alguns esperam um meio mais amplo e menos posições de entrada, e registra que muitas empresas ainda não alteraram seus organogramas. | É uma hipótese/opinião de especialistas e um movimento em discussão, não uma mudança já estabelecida. O texto do autor usa “pode dar lugar”, sem apresentar a tendência como fato consumado. |
| O organograma futuro pode representar mais a responsabilidade por resultados do que a execução de tarefas. | Interpretação do autor | Síntese autoral apoiada pelos dois textos, não citação nem previsão atribuída às fontes. | Mantida como hipótese (“provavelmente”). |

### Claim ledger e metadados

- **CNN Brasil**
  - Classe: imprensa / entrevista jornalística.
  - Grupo de independência: `cnn_brasil_interview`.
  - Idioma/região: pt-BR / Brasil.
  - Data: 13/11/2026.
  - Ownership/patrocínio da matéria: publisher CNN Brasil; patrocínio específico não indicado na página consultada.
  - Limitação: os números e a equivalência são declarações do executivo da empresa.
  - URL: https://www.cnnbrasil.com.br/economia/money/negocios/ia-transforma-consultoria-2-mil-agentes-substituem-10-mil-pessoas/
- **Korn Ferry**
  - Classe: publicação corporativa / análise de consultoria.
  - Grupo de independência: `korn_ferry_editorial`.
  - Idioma/região: en-US / Estados Unidos, com discussão de empresas em geral.
  - Data: 10/11/2026.
  - Ownership/patrocínio: publicado no site da própria Korn Ferry; patrocínio externo não indicado.
  - Limitação: opiniões de especialistas da própria consultoria; a matéria informa que a maior parte das empresas ainda não mudou seus organogramas.
  - URL: https://www.kornferry.com/insights/this-week-in-leadership/the-org-chart-goes-trapezoidal

## Revisão factual e editorial

- Revisão factual: afirmações factuais citadas estão associadas às fontes consultadas; não foram encontrados dados contraditórios nas páginas indicadas. O principal limite é a ausência de verificação independente dos números declarados pela Accenture e a natureza prospectiva da análise da Korn Ferry.
- Revisão editorial: preservados estrutura, tese, ordem e voz. A humanização alterou somente a formulação “O desafio estratégico passa a ser identificar...” para “O desafio estratégico, na minha avaliação, é decidir...”. A segunda leitura de escrita-humana não apontou nova alteração necessária. Nenhuma mudança factual ou estrutural foi feita.
- Limite editorial: o teto de 3.000 caracteres aplica-se ao texto de publicação; o registro interno de fontes fica fora do texto e é removido na publicação.
- Hashtags: quatro, preservadas conforme fornecidas pelo autor; não foram inventados sinais ou scores.
- Pendência: não houve uma terceira fonte independente que corroborasse as alegações da Accenture ou a tendência organizacional. As duas fontes são independentes entre si, mas cada uma sustenta principalmente seu próprio caso. Metadados de ownership além do que aparece nos próprios sites não foram verificados.

## Histórico de revisão humana

- `humanize_pass_1`: uma alteração mínima de formulação, descrita acima.
- `humanize_review_1`: preservação de tese e estrutura; sem deriva factual.
- `humanize_pass_2`: nenhuma alteração adicional.
- `humanize_review_2`: texto mantido; nenhum novo ajuste necessário.
- QA humano (`qa-draft`): pendente. O autor decide se aprova, pede modificação ou edita diretamente.
