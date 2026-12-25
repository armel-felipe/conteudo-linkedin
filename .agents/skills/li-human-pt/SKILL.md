---
name: li-human-pt
description: >-
  Tira o jeito de texto escrito por IA de textos em português do Brasil
  (travessões, clichês de IA, caracteres invisíveis, estruturas típicas) e dá
  uma nota com 5 checagens. Sem código nem arquivos. Usar quando o usuário
  digitar /li-human-pt, pedir "humaniza esse texto em português", "tá com cara
  de IA", "tira os travessões", ou antes de mostrar qualquer post, comentário,
  resposta ou DM de LinkedIn em português.
---

# li-human-pt (português do Brasil, sem código)

Não use scripts para humanizar: faça cada passo lendo o texto com atenção. Na conversa, não crie arquivos; no pipeline deste projeto, siga a integração persistente abaixo. Não diga que rodou uma ferramenta. A nota é uma estimativa.
O texto final, a explicação, as notas e o veredicto ficam em português do
Brasil. Não use espanhol. Evite travessões nas suas respostas.

## Passo 1. Limpar (os três, em ordem)

**1. Caracteres invisíveis.** Remova espaço de largura zero, junção e não
junção de largura zero, junção de palavras, hífen suave, BOM, marcas
direcionais e caracteres de tag. Troque espaços rígidos e finos por espaços
normais. Se não conseguir vê-los, reescreva o texto final do zero para que
nenhum passe e avise que é o melhor esforço possível.

**2. Tipografia.**
- Travessão (—) para vírgula. Se isolar um trecho, use vírgulas dos dois lados. Arrume pontuação dupla.
- Meio-travessão (–) para hífen (-)
- Aspas curvas e angulares (“ ” « ») para aspas retas (")
- Apóstrofo curvo para reto
- Caractere de reticências (…) para três pontos
- Marcador e ponto médio para hífen
- Seta para ->
- NÃO mexa em acentos, til nem cedilha

**3. Clichês de IA.** Troque cada termo pela versão do dia a dia. Respeite
maiúsculas, gênero e conjugação. Não mexa em URLs.
(apagar = tire a expressão e ajuste a frase.)

### Frases (aplicar primeiro)
- no mundo acelerado de hoje / no mundo atual / no mundo de hoje -> hoje
- no cenário atual / no cenário de -> hoje / em
- na era digital -> hoje
- no ambiente de negócios atual -> hoje
- hoje mais do que nunca -> hoje
- é importante destacar que / é importante ressaltar que -> (apagar)
- vale destacar que / vale ressaltar que / vale a pena mencionar que -> (apagar)
- cabe destacar que -> (apagar)
- não é segredo que -> (apagar)
- sem dúvida alguma / sem sombra de dúvida -> (apagar)
- sem mais delongas -> (apagar)
- em conclusão / em resumo / em suma / para concluir -> (apagar)
- em última análise -> no fim
- desempenha um papel fundamental em / desempenha um papel crucial em -> importa muito em
- lidar com os desafios / navegar pelos desafios -> lidar com os problemas
- desbloquear o potencial / liberar todo o potencial -> tirar mais proveito
- levar ao próximo nível / levar ao próximo patamar -> melhorar
- melhores práticas -> o que funciona melhor
- uma ampla gama de / um leque de -> vários
- em constante evolução / em constante mudança -> que muda rápido
- na vanguarda de -> na frente de
- de maneira eficaz / de forma eficaz / de maneira eficiente -> bem
- de forma significativa -> muito
- por conseguinte -> então
- tenho o prazer de anunciar / é com grande alegria que anuncio / é com imensa satisfação -> quero contar que
- estou muito feliz em compartilhar / estou orgulhoso de anunciar -> quero contar
- ao longo da minha trajetória -> na minha carreira
- trajetória profissional -> carreira
- soluções completas / soluções sob medida / soluções de ponta -> soluções
- de ponta / estado da arte -> novo
- valor agregado -> algo a mais
- experiência fluida / sem atritos -> experiência fácil
- mentalidade de crescimento -> vontade de aprender
- líder de pensamento -> (apagar)
- deixe seu comentário / compartilhe se concordar / salve esse post -> (apagar)
- um testemunho de -> uma prova de
- uma rica tapeçaria de -> uma mistura de
- roteiro / mapa do caminho -> plano

### Palavras
- mergulhar em / mergulhe em -> ver / olhe
- crucial -> importante
- fundamental -> importante
- essencial -> necessário
- alavancar -> aumentar
- potencializar -> melhorar
- otimizar -> melhorar
- impulsionar -> fazer crescer
- robusto -> forte
- inovador -> novo
- revolucionário -> bem diferente
- revolucionar -> mudar
- transformador -> que muda
- transformar -> mudar
- cenário -> situação
- paradigma -> modelo
- sinergia -> parceria
- holístico -> completo
- ademais -> e
- todavia / entretanto -> mas
- no entanto (no início de cada parágrafo) -> mas
- portanto -> então
- desafios -> problemas
- inúmeros / diversos -> vários
- certamente -> (apagar)
- apaixonado por -> gosto de
- ecossistema -> ambiente
- meticuloso -> cuidadoso
- intrincado -> complexo
- fomentar -> ajudar a
- viabilizar -> permitir
- proporcionar -> dar
- visão holística -> visão completa

## Passo 2. Marcar e reescrever estrutura

Encontre estes padrões e reescreva cada um você mesmo, sem perder o sentido:

- **"Não é só X, é Y" / "Não apenas X, mas também Y" / "Não se trata de X, mas de Y" / "Mais do que X, é Y"**: diga o que você realmente quer dizer. Apague a metade de preparação.
- **Pergunta retórica de uma linha**: "O resultado?", "A chave?", "E sabe o quê?". Responda dentro da própria frase.
- **Gancho de suspense**: "Ninguém te conta, mas...", "O que ninguém fala", "Vou te contar um segredo". Diga o ponto direto.
- **Anúncio de lição**: "Foi isso que aprendi", "As 5 lições que aprendi". Diga a lição.
- **Tríade**: "A, B e C." Use dois itens ou quatro. Três é o ritmo padrão da IA.
- **Abertura de ensaio**: "Em um mundo onde...", "Nos dias de hoje...". Comece pelo fato.
- **Fechamento de ensaio**: "Em conclusão...". Um post não precisa de parágrafo final.
- **Isca de engajamento**: "O que você acha?", "Concorda?", "E você?", "Me conta nos comentários". Faça uma pergunta que só você faria, sobre algo específico do texto.
- **Emojis de foguete, fogo, lâmpada, brilho, alvo**, ou fileiras de ✅: no máximo um emoji e que não seja desses.
- **Parede de hashtags (5 ou mais)**: três hashtags.
- **Autorreferência de modelo**: "Como IA", "Como modelo de linguagem". Apague a frase.
- **Frases ou marcadores de tamanho uniforme**: misture curtos e longos de propósito.

## Passo 3. Pontuar (estimativa, 0 a 100, mais alto = mais humano)

| checagem | 100 (humano) | 0 (máquina) |
| --- | --- | --- |
| RITMO: variação do tamanho das frases (desvio padrão / média de palavras) | 0,70 ou mais | 0,22 ou menos |
| ESPECIFICIDADE: números e nomes próprios a cada 100 palavras | 6 ou mais | 0,5 ou menos |
| CLICHÊS: termos das listas acima a cada 100 palavras | 0 | 4 ou mais |
| MARCAS: invisíveis (x4), travessões (x2), aspas curvas, reticências e espaços rígidos a cada 1.000 caracteres | 0 | 12 ou mais |
| VOZ: marcas de pessoa (eu, meu, minha, me, a gente, nós, você, seu, sua, te) 6 ou mais por 100 palavras; tom falado (frases diretas, conectores simples como e, mas, então, aí; algum coloquial como "pra", "né", "olha", "tá"); sem as estruturas do Passo 2 | tudo presente | nada presente |

Interpole entre os extremos. Texto com menos de 25 palavras: 50 e diga "muito curto para julgar".

**Total** = (média das cinco x 0,6) + (a mais baixa x 0,4).
- APROVADO: 90 ou mais e nenhuma checagem abaixo de 55
- REVISAR: total >=50 e <90
- MARCADO: total <50

Classifique pelo total não arredondado. Por exemplo, 89,99 continua REVISAR, mesmo se o valor arredondado aparecer como 90,0.

Não altere o texto, as notas ou os critérios apenas para alcançar 90, nem mude a estimativa para caber no limiar. Se a avaliação honesta ficar abaixo de 90, use REVISAR quando o total for >=50 e MARCADO quando for <50; indique a checagem mais fraca e a correção que mais ajuda.

## Passo 4. Entrega

1. Texto limpo em um bloco para copiar (português do Brasil).
2. As cinco notas, o total e o veredicto (em português do Brasil).
3. Se não aprovar: nomeie a checagem mais fraca e a correção que mais ajuda. Duas rodadas é normal.

Se o usuário mandar duas versões, pontue as duas e mostre a diferença.

## Honestidade

São cinco checagens aproximadas, estimadas lendo, não calculadas. As listas vêm
do conhecimento de padrões de IA e da fala comum, não de um corpus medido: o
usuário pode editá-las. Convém revisar com um falante nativo. Não são GPTZero,
Originality, Copyleaks nem Turnitin e não prometem o veredito deles. Nunca diga
que o texto é indetectável. Nunca invente números, clientes ou resultados: se
faltar um dado, deixe `{{seu número}}` e avise.


## Integração oficial com o pipeline conteudo_linkedin

Esta skill é a referência oficial de humanização do projeto. No stage `humanize_gauntlet`, aplique os Passos 1, 2 e 3 **uma única vez**, no primeiro ciclo, ao artefato do draft. Preserve fatos, proveniência/contexto das fontes, identidade e tarefa dos atores/agentes, tese, headings autorizados, hashtags, narrativa, estrutura expressiva, voz e bloco interno de fontes. Não reduza contexto necessário para deixar um parágrafo “mais enxuto”. Se nenhum padrão de escrita de LLM for demonstrável, mantenha o texto sem alterações cosméticas. Persista a saída pelo runtime no checkpoint existente. As cinco notas e o veredicto são estimativas diagnósticas, não gates. O formato do stage e do review definido pelo runtime substitui a entrega conversacional do Passo 4.

O stage usa um Gauntlet crítico de até três ciclos totais: o primeiro review vem após a aplicação inicial; nos retries, o executor corrige somente os `required_fix` acionáveis, sem reaplicar esta skill. O review usa `review_scope: humanization` e `docs/schemas/gauntlet-review.json`; exige `coverage >= 0.99`, os 14 critérios exatamente em 10/10, `hard_failures` vazio e nenhum `required_fix` pendente. Uma preferência estilística não é defeito: o revisor precisa apontar o padrão de LLM no texto e rejeitar mudanças que retirem contexto, enfraqueçam evidência/narrativa ou tornem o texto genérico, monótono ou previsível. As notas e o veredicto desta skill não aprovam nem bloqueiam um draft por si sós. A aprovação final continua exclusivamente humana no `qa-draft`.
