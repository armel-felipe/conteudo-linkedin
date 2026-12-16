# Design: frente editorial Futuro do trabalho

## Intenção

Criar uma frente editorial reutilizável para pautas sobre mudanças no emprego, competências, contratação, desenvolvimento de talentos e desenho do trabalho. A frente evita classificar esses temas apenas como IA aplicada quando a questão central é mais ampla.

## Abordagem aprovada

Adicionar `futuro_do_trabalho` a `config/frentes.yaml`, com nome, prioridade, keywords, perguntas de pesquisa e perguntas exploratórias; adicionar a chave correspondente a `config/authors.yaml`; cobrir a configuração com testes. Não alterar o comportamento geral do pipeline nem migrar topics existentes.

## Classificação desta pauta

Usar `futuro_do_trabalho` como pilar principal do post sobre mercado de trabalho em 2027. `ia_aplicada` pode ser um pilar secundário quando a IA for central ao recorte.

## Critérios de sucesso

- A nova frente aparece em ambas as configurações com chaves correspondentes.
- As perguntas e keywords cobrem contratação, competências, emprego e desenho do trabalho sem reduzir o tema à adoção de IA.
- Testes validam identidade, cobertura temática e estrutura das perguntas.
- Nenhuma outra frente ou topic é alterado.
