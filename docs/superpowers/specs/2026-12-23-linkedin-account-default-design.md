# Conta esperada do LinkedIn

## Intenção

Evitar pedir confirmação em toda publicação quando a conta já foi conferida e é a conta padrão do projeto, mantendo bloqueio seguro quando a conta visível for diferente ou não puder ser identificada.

## Abordagens

- **Variável local e instruções do projeto (escolhida):** guardar `LINKEDIN_EXPECTED_ACCOUNT` no `.env`, documentar a chave em `.env.example` e atualizar `AGENTS.md` e `publicar-linkedin`. É suficiente para o fluxo assistido no navegador e não introduz um loader de configuração.
- **Validação em código:** criar um programa que carregue o `.env` e aplique a regra. Não se encaixa no fluxo atual, que observa e opera a sessão do navegador; também aumentaria o risco de ler variáveis não relacionadas.

## Desenho

- O valor padrão inicial será `Felipe Armel Dias da Silva`.
- O agente lê somente `LINKEDIN_EXPECTED_ACCOUNT` do `.env`; não deve executar nem exibir o arquivo inteiro.
- Antes de qualquer mutação no LinkedIn, observa o nome da conta ativa. Se corresponder exatamente ao valor configurado, prossegue sem pedir confirmação. Se divergir, faltar ou não puder ser lido, não inicia a publicação e pede confirmação/intervenção humana.
- A variável identifica a conta esperada; não autoriza login, troca automática de conta nem leitura de credenciais.
- A regra fica persistida no contrato de operação do projeto e na skill de publicação. O `.env` local permanece ignorado pelo Git; `.env.example` documenta a configuração.

## Fora de escopo

Não automatizar login ou seleção de conta, não armazenar credenciais e não alterar a regra para outros projetos.

## Verificação planejada

Confirmar que `.env` contém a chave sem imprimir outras variáveis, que `.env.example`, `AGENTS.md` e a skill usam a mesma regra, e executar os testes de contrato da skill e do fluxo de publicação.
