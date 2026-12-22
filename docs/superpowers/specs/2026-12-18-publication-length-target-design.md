# Design: faixa-alvo do texto publicável

## Intenção

Após o agendamento autorizado, atualizar a orientação editorial para buscar textos publicáveis de 2.750–3.000 caracteres, preservando contexto, evidências e voz sem alongar artificialmente o argumento.

## Abordagens

- **Só alterar o guia:** menor diff, mas deixa instruções operacionais ativas contradizendo a fonte editorial.
- **Guia + contratos ativos (proposta):** manter o guia como fonte única e alinhar resumos/instruções ativos e testes; preservar planos e especificações históricos. Evita divergência sem reescrever registros antigos.

## Decisões de design

- 2.750–3.000 caracteres é uma faixa-alvo, não um gate nem um mínimo obrigatório.
- 3.000 caracteres de texto publicável continua sendo o teto absoluto; o bloco interno de fontes fica fora da contagem.
- Primeiro desenvolver o raciocínio completo; depois preparar a versão publicável. Não inflar, cortar contexto ou remover uma ideia central para cumprir a faixa. Se o texto ficar abaixo do alvo e estiver completo, permanece válido.
- Atualizar `docs/guia-escrita.md`, instruções operacionais ativas e testes de contrato que codificam a faixa antiga. Não alterar documentos históricos.

## Fora de escopo

- Não mudar seleção de temas, stages, gates de qualidade, aprovação humana, persistência ou publicação.
- Não impor tamanho mínimo nem modificar o texto já agendado.

## Verificação prevista

Atualizar os testes de contrato pertinentes e executá-los; buscar a faixa antiga nas instruções ativas para confirmar que nenhuma regra operacional ficou contraditória. Preservar menções históricas.
