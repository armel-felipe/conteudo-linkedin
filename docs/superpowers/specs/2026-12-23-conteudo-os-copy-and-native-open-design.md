# Design: copiar IDs e abrir artefatos do conteudo_os

**Data:** 2026-12-23  
**Status:** superseded em 2026-12-23 por `docs/superpowers/specs/2026-12-23-conteudo-os-direct-local-links-design.md`; mantido como registro histórico da abordagem de auxiliar nativo.

## Objetivo

No painel `research/topics/conteudo_os.html`, facilitar copiar o ID de um topic e abrir YAMLs/Markdowns no aplicativo adequado sem expor o conteúdo como uma URL/texto bruto no browser. A experiência prioritária no browser integrado do Orca deve abrir arquivos no leitor/editor nativo do Orca, sem forçar VS Code.

## Abordagens consideradas

1. **Manter os links relativos atuais:** simples e independente, mas no browser integrado `.md` abre como texto de página, sem a experiência de arquivo do Orca. Rejeitada.
2. **Chamar o app padrão do macOS diretamente:** preserva a escolha do sistema, mas não garante a abertura nativa no Orca. Rejeitada como rota principal.
3. **Auxiliar local (escolhida):** um serviço limitado a `127.0.0.1` recebe pedidos de abertura e delega ao Orca. O Orca oferece `orca file open <caminho>`, que abre Markdown como aba de arquivo sem trocar a tela atual. Após a revisão de segurança, browsers externos não usam o helper.

## Experiência e comportamento

- Ao lado do ID de cada topic, mostrar um botão acessível com ícone de dois quadrados. Clicar copia somente o ID e dá confirmação discreta, anunciada também para tecnologias assistivas.
- Os links para topics YAML, signals YAML, brief, draft e backlog mantêm seus rótulos, mas passam pelo auxiliar local. Links externos de fonte continuam normais.
- Se um artefato local não puder ser resolvido dentro do repositório (por exemplo, um symlink para fora), o painel mostra o rótulo como indisponível em vez de manter um link relativo direto.
- A mesma validação vale para o link de backlog no cabeçalho; destinos fora das famílias de artefatos suportadas não entram na allowlist nem recebem `href` local.
- O auxiliar abre artefatos do pipeline como abas nativas somente quando a página está no browser integrado do Orca. Browsers externos não usam este auxiliar.
- A página permanece aberta durante a abertura do artefato.
- Mensagens de erro com uma ação necessária permanecem visíveis até serem dispensadas; a região de status fica montada para tecnologias assistivas.

## Implementação proposta

- Criar um pequeno auxiliar HTTP em Python, iniciado explicitamente pelo autor enquanto usa o painel e vinculado apenas a `127.0.0.1`. O painel continua sendo o HTML regenerado em `research/topics/conteudo_os.html`.
- O gerador emitirá os links com caminhos relativos codificados; o auxiliar resolverá e validará os destinos dentro do projeto, permitindo apenas os artefatos linkados pelos topics ativos, pelos signals descobertos sem topic e pelo backlog do painel atual. A lista é recalculada a partir dos dados atuais; artefatos históricos ou não linkados são rejeitados. Não aceitará caminhos arbitrários.
- No ambiente Orca observado, o browser se identifica como Electron, sem uma API `window.orca` ou marcador específico do Orca. O helper usa esse indício para escolher `orca file open`; outros hosts Electron também podem ser classificados como Orca.
- A página local do Orca omite o cabeçalho `Origin` no fetch ao auxiliar. Para reduzir a superfície de abuso por contextos opacos que compartilham `Origin: null`, o helper só aceita `GET` sem `Origin` e com User-Agent contendo `Electron/`. Requisições com `Origin` presente são rejeitadas, inclusive `Origin: null`; browsers externos não abrem artefatos pelo helper. A preflight `OPTIONS` só é aceita de Electron com `Origin` ausente ou `null`.
- O auxiliar executará processos com argumentos separados, sem shell, e responderá localmente sem navegar a página para uma tela de conteúdo.
- O gerador e o helper não editarão os artefatos. As alterações persistentes continuarão ocorrendo nos arquivos de origem, não no painel.

## Segurança e limites

- Bind somente em loopback; sem exposição à rede local.
- Validar resolução de caminhos contra a raiz do repositório e rejeitar traversal, symlinks para fora da raiz e arquivos não autorizados.
- O renderizador não pode reintroduzir um link local direto quando o helper rejeita o caminho; o histórico do gerador compartilhado permanece idêntico por padrão.
- IDs nulos/inválidos não geram botão de cópia; a renderização histórica de um ID nulo continua vazia.
- Não usar credenciais, não instalar dependências e não abrir VS Code explicitamente.
- O helper precisa estar rodando para os links de abertura funcionarem; a documentação da forma de iniciar e parar o processo faz parte da entrega.
- Fora de escopo: editor embutido no HTML, mudança de status pelo painel, publicação/agendamento e alterações nos arquivos YAML/brief/draft.

## Decisão de segurança após revisão

Em 2026-12-23, o autor escolheu restringir a rota do helper ao Orca, em vez de adicionar um token de sessão ou manter a abertura por browsers externos. A restrição de origem acima substitui a proposta inicial de usar `/usr/bin/open` em browsers não-Electron. O helper permanece explicitamente iniciado, limitado a loopback e sujeito à heurística Electron; outro renderer Electron ainda pode satisfazer esse indício.

## Verificação

- Testes unitários do auxiliar para a rota Orca, allowlist de artefatos, caminhos com espaços e Unicode, traversal, origem e falha quando o arquivo não existe, com subprocessos simulados.
- Atualizar testes do HTML para validar os novos controles de cópia e os links delegados ao auxiliar.
- Teste manual no Orca: o draft abre em uma aba de arquivo nativa sem roubar o foco e o painel permanece aberto; browsers externos são rejeitados.
- Verificar que o botão copia o ID correto e que nenhum comando chama um editor específico.
