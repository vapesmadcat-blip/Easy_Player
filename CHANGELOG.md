## 5.3.0 rev.22 — atalho por data e contagem para assinaturas de diretório

- Guarda um corte temporal em nanossegundos junto ao MD5 raso e, numa atualização repetida, dispensa recalcular o digest quando as contagens de arquivos/subpastas continuam iguais e nenhuma data de arquivo, subpasta ou pasta é posterior ao corte.
- Mudanças, arquivos adicionados/removidos/renomeados e diretórios novos continuam invalidados; bancos existentes recebem a coluna nova sem perder as assinaturas já salvas.
- Testes locais sintéticos mediram cerca de 24% menos tempo na árvore de 4.000 arquivos e 26% numa pasta direta de 6.000 entradas, em filesystem do sandbox; isso não representa WSL/DrvFs.
- Mantém esta cópia de teste na rev.22; não instala, publica nem atualiza repositório/instalador.

## 5.3.0 rev.21 — três indicadores de progresso

- Mantém as etapas e os textos existentes e numera cada fase (`1/4`, `2/4` etc.) nas telas de atualização SQLite e busca de duplicados.
- Acrescenta três indicadores da mesma largura: pulso animado de atividade, percentual da etapa e percentual geral da operação.
- A busca de duplicados mantém o pulso ativo também durante ordenações e comparações bloqueantes, atualizando a tela por um ticker temporário que é encerrado ao concluir.
- Atualiza revisão, ajuda e testes somente na cópia local; não instala nem publica.

## 5.3.0 rev.20 — gauges de progresso

- Mantém os textos e as etapas existentes e acrescenta dois gauges da mesma largura: etapa atual e progresso geral da operação.
- O gauge da etapa mostra avanço em incrementos de 5%; o geral distribui o avanço igualmente pelas quatro fases da atualização SQLite e pelas seis fases da busca de duplicados.
- Nas fases sem total conhecido, o gauge da etapa usa um marcador móvel em vez de inventar uma porcentagem.
- Atualiza revisão local, ajuda e testes; não instala nem publica.

## 5.3.0 rev.19 — caminho Unix e Windows

- “Mostrar caminho” agora exibe dois campos: o caminho completo Unix/Linux e sua conversão Windows, por exemplo `C:\Users\...` em vez de `/mnt/c/Users/...`.
- Usa `wslpath` quando disponível e tem fallback para caminhos de unidades WSL montadas em `/mnt/<letra>`; caminhos Linux sem unidade Windows mostram essa indisponibilidade claramente.
- Avança a revisão local para 19 e atualiza a ajuda e os testes de regressão.

## 5.3.0 rev.18 — moldura contextual e filtros imediatos

- Em listas, Histórico e playlists, a interface usa moldura dupla dourada; na navegação normal, mantém a moldura arredondada azul.
- F5/F6/F7 agora filtram também os resultados da busca recursiva e mantêm o cache bruto e a lista SQL “Última pesquisa” sem alteração.
- Remove F6 da seleção múltipla; Ctrl+Espaço e Alt+Enter continuam disponíveis para seleção inteira.
- Avança a revisão local para 18 e atualiza a ajuda e os testes de regressão.

## 5.3.0 rev.17 — instruções de instalação e pacote para teste

- Corrige o bloco manual de instalação: entra primeiro na pasta de fontes do usuário no WSL, baixa ali o pacote e checksum, valida o checksum e só então instala.
- Alinha o nome/versão do pacote Debian (`eazy_5.3.0_all.deb`) com os URLs da pré-release `v5.3.0` para teste de instalação.
- Atualiza os rótulos de revisão para rev.17.

## 5.3.0 rev.16 — cancelamento imediato da leitura da árvore

- A montagem da árvore roda em processo separado; Esc pode ser lido enquanto os diretórios estão sendo consultados.
- Esc encerra o processo de leitura (incluindo subprocessos de ordenação) e fecha o painel sem aguardar a varredura.
- Mostra o estado “Lendo diretórios... Esc cancela imediatamente” e mantém a pasta atual sem alterações ao cancelar.

## 5.3.0 rev.15 — menu Ctrl+P mais limpo

- Oculta os códigos internos de navegação (`manage-sql`, `dir`, `c:...`) sem alterar o retorno usado pelo programa.
- Remove o caminho absoluto da descrição do diretório atual e reduz as dimensões do diálogo para uma apresentação mais compacta.
- Mantém o gerenciamento como primeiro item e a ordem principal de listas solicitada.

## 5.3.0 rev.14 — ordenação do menu Ctrl+P

- Mantém **Zerar/apagar uma lista SQL** como primeiro item.
- Coloca **Última pesquisa** imediatamente depois de **Histórico**; diretório, filas 1–3 e seleção global ficam no grupo principal, antes de duplicados e listas personalizadas.
- Atualiza a ajuda e adiciona teste de regressão para a ordem dos itens.

## 5.3.0 rev.13 — acesso visível ao gerenciamento de listas

- Ctrl+P agora mostra **Zerar/apagar uma lista SQL** como primeira opção, para não ficar escondida após muitas listas.
- O seletor de listas permite abrir uma lista e escolher entre limpar o conteúdo ou excluir a tabela; a confirmação mantém os arquivos físicos intactos.

## 5.3.0 rev.12 — gerenciamento de listas e consulta direta indexada

- Ctrl+P: ações confirmadas para limpar o conteúdo ou excluir listas SQL elegíveis; filas fixas e listas legadas protegidas continuam preservadas. Nenhum arquivo de mídia é removido por essas ações.
- Consulta direta ao entrar em diretórios: troca da verificação recursiva do catálogo por checagem indexada de caminho/pasta-pai; diretórios vazios existentes também são consultáveis.
- Sem watcher ativo, a sincronização normal continua proporcional às entradas imediatas da pasta corrente; navegar não percorre recursivamente a árvore.

## 5.3.0 rev.11 — inicialização sem filas/listas SQL
- Adiciona `--no-lists`, que pula `--list-init` e a leitura das filas persistentes; cria apenas arquivos temporários vazios para compatibilidade. As filas persistentes não são apagadas e ficam indisponíveis até reiniciar sem a opção.
- Mantém sessão e seleção persistentes, sem ativar o modo anônimo `--ignore`; também não grava a lista SQLite de Última pesquisa nesta execução.
- Documenta o modo e adiciona testes que confirmam que o bootstrap não chama o indexador SQL nem carrega o conteúdo das filas.
## 5.3.0 rev.10 — filtro em memória na árvore
- Cacheia nomes, tipos e vínculos com os diretórios ancestrais quando a árvore é carregada. Digitar, apagar e limpar reaplicam o filtro sobre o snapshot em memória, sem reler diretórios, chamar `stat` ou iniciar subshells.
- A árvore é reconstruída ao trocar a pasta, o modo de ordenação ou o estado do F4; com F4 ligado, a leitura de arquivos ocorre nessa carga e é reutilizada nas teclas seguintes.
- Mantém o filtro limitado ao painel e conserva o comportamento de ordenação local da rev.8 e do filtro introduzido na rev.9.
## 5.3.0 rev.9 — filtro local no navegador em árvore
- Digitar no painel filtra nomes de diretórios sem alterar o filtro/lista principal; Backspace apaga um caractere e Ctrl+U limpa. A comparação não diferencia maiúsculas/minúsculas e mantém os ancestrais dos resultados.
- Com F4 ligado, a busca inclui nomes de arquivos; com F4 desligado, considera apenas diretórios. Os arquivos exibidos continuam usando a ordenação local ativa da árvore.
- Mantém a herança de ordenação e os modos locais introduzidos na rev.8.
## 5.3.0 rev.8 — ordenação local no navegador em árvore
- Ao abrir a árvore, a ordenação ativa da lista principal é herdada; o modo `data` herdado espelha a lista pelo mtime.
- Na árvore, F1 ordena por tamanho, F2 por nome e Ctrl+T pelo último acesso (atime), sem alterar a ordenação global; F4 alterna a exibição de arquivos usando a ordenação local.
- Atualiza os Helps, a man page, o instalador beta, a revisão dos pacotes e os testes para rev.8; mantém os artefatos rev.7 como histórico.
## 5.3.0 rev.7 — identificação de versão na interface

- Corrige a revisão exibida por `eazy --version`, pelo rótulo inferior do FZF, pela sessão salva e pelos materiais do pacote.
- O rodapé mantém o caminho/estado do item focado junto da versão; o fallback para fzf antigo também mostra a etiqueta.
- Sincroniza Help, man page, instalador beta, Makefile e metadados Debian para rev.7.

## 5.3.0 rev.1 — navegador em árvore de diretórios

- No navegador principal, setas **esquerda** e **direita** abrem um painel de árvore de diretórios (sem dependência de fzf/dialog/tree).
- Na árvore: ↑/↓ move, → entra na pasta, ← sobe ao pai, **Enter** confirma e o eazy navega para essa pasta, **Esc** (ou q) cancela e volta à lista normal sem mudar de pasta.
- Base: 5.2.0 rev.56. Versão passa a **5.3.0**.


## 5.2.0 rev.56 — filesystem correto no indicador HD

- O cabeçalho consulta o filesystem que contém a pasta atualmente navegada, passando seu caminho absoluto a `df`; em WSL, navegar em `/mnt/c/...` consulta o mount de `/mnt/c`, enquanto `/home/...` consulta o filesystem de `/home`.
- A ajuda explica a ordem `livre/total` e a associação ao mount da pasta; testes verificam os caminhos encaminhados em redraws do FZF.
- Atualiza o instalador local, a man page e os empacotadores para incluir `eazy-live-watch.py`, `full.c` e `eazy-convert-m3u.py`; o tarball, ZIP e pacote Debian rev.56 recebem nomes próprios e SHA256.
- Corrige o fallback de cópia OSC 52 no editor de notas para não declarar uma variável `local` fora de função.
- Atualização beta da rev.55; a release estável v5.2.0 publicada permanece intacta.

## 5.2.0 rev.55 — tamanho recursivo de diretórios selecionados

- Espaço/Tab em diretório atualiza o indicador `Dir` do cabeçalho com a soma dos bytes dos arquivos dentro da árvore selecionada, em vez do tamanho do registro do diretório.
- Soma arquivos regulares uma vez, sem adicionar tamanhos de metadados das pastas; refresca tamanhos dos arquivos encontrados ao selecionar a árvore.
- Adiciona teste SQLite para subpastas, cache de tamanho obsoleto, promoção global e remoção da seleção; não cria release.

## 5.2.0 rev.54 — edição explícita de parâmetros dos players

- O menu F9 agora separa “Editar o valor atual”, “Substituir por uma nova linha (campo vazio)” e “Remover todos os parâmetros”, por player; mostra o valor atual, confirma quando salva e atualiza imediatamente os valores em memória e no arquivo de configuração.
- Amplia os testes para cobrir edição, substituição e remoção persistida de MPV e MPlayer, além de preservar as demais configurações.
- Corrige o fluxo confuso da rev.53; não cria release.

## 5.2.0 rev.53 — correções baseadas no beta rev.52

- Limpar os argumentos extras de qualquer player, inclusive MPV, remove a chave persistida; o assistente geral não recria entradas vazias.
- Ctrl+K → Z remove corretamente diretórios vazios e arquivos regulares de 0 bytes, com ou sem extensão. Corrige a remoção literal dos rótulos [DIR]/[FILE 0B], protege a raiz pesquisada e preserva pastas com symlinks/conteúdo.
- Adiciona testes para limpeza de MPV, diretórios com espaços, arquivos 0 B, DRY-RUN, proteção da raiz e confirma que os 17 testes de cópia de árvore continuam passando. Não cria release.

## 5.2.0 rev.52 — edição dos parâmetros extras dos players

- Adiciona no F9 acesso direto à configuração dos parâmetros extras, exibindo mpv, MPlayer, VLC/cvlc e ffplay junto aos valores atuais.
- Selecionar um player abre o campo de edição correspondente; alterações são persistidas imediatamente, e um campo vazio remove a entrada salva daquele player, inclusive MPV.
- O assistente de configuração padrão reutiliza a mesma tela em vez de abrir quatro caixas sequenciais.
- Inclui teste de seleção/edição/persistência; não cria release.

## 5.2.0 rev.51 — edição Windows inicial

- Inclui `eazy-win.py`, uma edição Windows independente em preview, baseada no protótipo enviado: navegação local, seleção amarela, menu M3U/M3U8 e configuração persistente em `%APPDATA%\\Easy\\integration.json`.
- O F9 configura as pastas de saída Windows e Linux/WSL, a distribuição WSL e consulta volumes/sistemas de arquivos do Windows. A conversão usa o helper compartilhado, grava no destino do sistema de destino e mantém o original.
- A edição Windows ainda não tem paridade com o navegador Linux/WSL, o banco SQLite nem as operações completas de arquivos; exige Python 3 e `eazy-convert-m3u.py` ao lado do script.
- Atualiza a revisão de teste e acrescenta testes da interface Windows, dos destinos M3U nos dois sentidos e da persistência da integração; não cria release.

## 5.2.0 rev.50 — destinos de integração no F9

- Acrescenta F9 → Integração para configurar a pasta de saída Windows e a pasta de saída Linux, além de listar pontos montados e seus sistemas de arquivos detectados.
- Direciona M3U convertido para a pasta do sistema de destino: Linux → Windows grava no destino Windows; Windows → Linux grava no destino Linux. A pasta é validada/criada com confirmação e a origem permanece intacta.
- Mantém o escopo no Eazy Linux/WSL; a PoC Windows recebida fica como referência para etapa futura, sem integrar ainda.

## 5.2.0 rev.49 — ações e conversão de playlists M3U

- Enter em arquivos `.m3u` e `.m3u8` abre um menu específico para navegar no Eazy, reproduzir imediatamente, converter caminhos automaticamente ou cancelar.
- Integra `eazy-convert-m3u.py` para converter caminhos Linux/WSL e Windows, preservando linhas de metadados e o original; novas conversões usam nomes livres e não sobrescrevem conversões anteriores.
- Inclui o utilitário no instalador/desinstalador e na distribuição tarball; não altera Help/man nem executa instalação.

## 5.2.0 rev.48 — decisões de conflito antes da cópia

- A simulação apresenta cada colisão antes de qualquer escrita e usa as mesmas opções da rev.46: renomear automaticamente, sobrescrever, pular este item e continuar, pular os conflitos restantes ou cancelar.
- As decisões são guardadas no plano da cópia. Após a confirmação final, a cópia real não abre diálogos de conflito; se o destino mudar inesperadamente após a simulação, a operação para por segurança sem perguntar no meio.
- Testes cobrem decisões distintas em conflitos separados, `skip_all`, cancelamento da simulação e recusa da confirmação final, verificando que não há prompts durante a execução real.

## 5.2.0 rev.47 — seleção SQL explícita e prévia de cópia

- Ctrl+Y/Ctrl+U no navegador normal preservam a seleção amarela (`selected=1`) até a decisão; se existir seleção global (`selected=2`), mostram a quantidade e oferecem usar somente a seleção atual ou unir também a global.
- Ctrl+K mantém a mesma decisão quando a ação escolhida é copiar ou mover. Listas, pesquisa, downloads e Duplicados não são alterados por essa regra.
- Antes de copiar, mostra uma prévia com itens, tamanho estimado, espaço livre e conflitos previstos; permite renomear, sobrescrever, pular todos, cancelar ou manter as perguntas individuais por conflito.
- A suíte de cópia testa conflitos previstos, decisões em lote e cancelamento antes da escrita; testes SQLite cobrem contagem, escolha local, união opcional e preservação dos estados `1` e `2`.

## 5.2.0 rev.46 — cópia segura de árvores

- Preserva a hierarquia dos caminhos selecionados ao copiar diretórios e não mescla árvores distintas só porque têm pastas com o mesmo nome.
- Em conflitos, oferece renomeação automática, sobrescrita explícita, pular o item e continuar, pular os conflitos restantes ou cancelar.
- Recusa destinos dentro da origem e testa hierarquia, colisões, cancelamento e proteção contra cópia sobre a própria origem.

## 5.2.0 rev.45 — navegação, seleção e Ctrl+K

- Ao entrar em uma pasta coberta por monitor ativo, pula a assinatura MD5 rasa somente se já houver assinatura indexada, o backend estiver pronto e a fila não tiver eventos; qualquer incerteza ou ticket pendente mantém a reconciliação normal.
- A alternância SQL da seleção retorna as estatísticas no mesmo comando; o cabeçalho reutiliza o resultado durante a sessão FZF em vez de relançar consultas a cada atualização.
- Ctrl+K prioriza somente os itens amarelos imediatos do diretório atual, sem promover nem consumir seleção global. Sem amarelos, usa somente o arquivo sob o cursor; opções sem alvo de arquivo (manutenção, sistema, swap e similares) continuam disponíveis.
- Reduz subprocessos no cálculo da contagem do menu Ctrl+K e na alternância de seleção de pastas.
- Verificado com testes sintéticos de seleção global/local, cursor, descendentes, alternância de arquivos/pastas e fila do monitor; a medição local do sandbox não substitui teste de tempo real no WSL/DrvFs.

## 5.2.0 rev.44 — escopo de pastas, curingas e filtros em listas

- A pesquisa e a identificação de duplicados usam a união das pastas marcadas globalmente; sem pastas marcadas, preservam a pasta atual. A exclusão da configuração do Easy permanece aplicada.
- A pesquisa SQLite e o fallback aceitam curingas de nome (`vid*`, `movie.*`, `*.mp4`) junto com extensões literais, inclusive quando “DIGITAR” é a única opção marcada.
- F4–F7 aplicam o filtro de categoria ao conteúdo de playlists, filas e histórico. O cache da lista leva o filtro em conta e arquivos genéricos como `.txt` não são mais classificados como vídeo.
- Alinha o filtro de vídeo do navegador para incluir `.mpg`, `.mpeg` e `.m2ts`.

## 5.2.0 rev.43 — lista de raízes monitoradas no F9

- O F9 mantém uma lista persistente de diretórios, com ações para adicionar, remover, iniciar e parar uma raiz individual, ou iniciar/parar todas.
- Cada raiz usa diretório de estado e fila exclusivos; raízes iguais ou sobrepostas são recusadas para evitar monitores duplicados e tickets cruzados.
- Um monitor legado ativo é transferido para a lista quando o menu é aberto, preservando a opção de itens ocultos.
- A parada remove um `full` órfão somente quando o executável corresponde exatamente ao binário privado daquela raiz; não usa `killall full` nem encerra outros programas com o mesmo nome.
- Antes de atualizar o SQLite pelo F9, os monitores cadastrados ativos são parados; após sucesso ou falha, as mesmas raízes são reativadas.
- Mantém os backends Linux/inotify e Windows/FileSystemWatcher existentes, sem executar instaladores.

## 5.2.0 rev.42 — confirmação de arquivos novos em /mnt no WSL2

- O `FileSystemWatcher` marca criações de arquivos como evento próprio; no WSL2, confirma a entrada ativa no SQLite e repete a sincronização rasa da pasta se DrvFs ainda não expôs o novo caminho na primeira leitura.
- A lógica nova só roda para eventos de criação do watcher Windows; o backend e o comportamento de atualização no sistema de arquivos Linux permanecem inalterados.

## 5.2.0 rev.41 — eventos em unidades Windows no WSL2

- Para raízes em `/mnt/<unidade>`, acrescenta `FileSystemWatcher` nativo do Windows ao monitor C `/s /start`; ambos encaminham eventos ao mesmo fluxo SQLite/refresh, sem varredura periódica da árvore.
- Para raízes Linux, mantém o monitor recursivo C/inotify da rev.40; o indexador SQLite permanece inalterado.

## 5.2.0 rev.40 — monitor recursivo em tempo real

- Integra o monitor C inotify com fila privada de tickets NUL-delimitados e preserva `/h`, `/o`, `/s` e `/start`; o F9 escolhe a raiz recursiva e decide se inclui itens ocultos.
- Sincroniza pais afetados com SQLite e percorre árvores novas; tickets permanecem na fila até todas as operações do indexador terem sucesso.
- Quando suportado pelo FZF, `--listen` pede a recarga imediata da pasta ativa; sem listener, a próxima alteração de filtro consome o marcador. Não há consulta ao banco a cada tecla.
- Instala e distribui `eazy-live-watch.py` e `full.c`; não altera em escopo amplo o armazenamento de temporários.

## 5.2.0 rev.39 — aviso durante a abertura

- Mostra no terminal as etapas de preparação do SQLite, conferência da pasta inicial e montagem da primeira lista, para indicar atividade durante a abertura.
- Limpa o aviso antes do FZF e não o exibe em modos não interativos ou de manutenção.

## 5.2.0 rev.38 — exclusão segura e limpeza do histórico

- No Histórico, Delete, Shift+Delete e Alt+D removem somente uma ou várias entradas SQLite; nenhum desses atalhos apaga arquivos de mídia.
- Adiciona ao F9 a opção “Limpar histórico”, com confirmação, removendo apenas os registros SQLite e preservando os arquivos físicos e o histórico legado.

## 5.2.0 rev.37 — preservação dos arquivos de cache

- Invalida caches de listagem por geração, preservando os arquivos `.lst` e `.meta` existentes em vez de apagá-los.
- Mantém a atualização F9 com progresso explícito durante a conferência de registros antigos no SQLite.

## 5.2.0 rev.36 — progresso da limpeza SQLite no F9

- Mostra a etapa que confere registros antigos e marca itens removidos, com contador e pasta examinada, evitando a aparência de travamento em 99%.
- Mantém o painel PTY ancorado no mesmo lugar e identifica explicitamente se o caminho exibido é item, diretório ou pasta em conferência.

## 5.2.0 rev.35 — painel PTY e atualização incremental por diretório

- Substitui o gauge do F9 por uma tela PTY com etapa, atividade, pasta inicial, caminho atual, tempo e progresso real.
- Na atualização geral, calcula e salva no SQLite uma assinatura MD5 da listagem imediata de cada diretório.
- Nas próximas atualizações, percorre as pastas para conferir suas assinaturas e evita enviar ao atualizador de linhas os arquivos de diretórios inalterados; pastas descendentes continuam sendo verificadas para detectar mudanças profundas.
- O percurso usa um walker Python único, reaproveita metadados coletados e exclui a configuração do Easy.

## 5.2.0 rev.34 — atualização de índice visível e proteção da configuração

- F9 inicia por padrão na pasta atual, exibe o ponto de partida confirmado e mostra progresso desde a enumeração até o processamento SQLite.
- Atualização e pesquisas ignoram a pasta de configuração efetiva do eazy; consultas também filtram entradas antigas e resultados em cache.
- Protege a árvore de configuração (e seus ancestrais) contra exclusão física iniciada por seleção, playlist ou marcação do player.

## 5.2.0 rev.33 — reprodução de listas e parâmetros dos players

- F12 reproduz a lista ativa; Ctrl+E embaralha a lista ativa sem alterar a ordem persistida.
- Preserva F12 para amostragem no modo Duplicados e mantém o shuffle anterior fora de listas.
- Com `EXIT_DIR_MODE=navegador` e sessão salva, reabre na pasta do navegador em vez do diretório chamador.
- Permite configurar argumentos extras por player (mpv, MPlayer, cvlc e ffplay), interpretados como argumentos separados sem `eval`.

## 5.2.0 rev.32 — `.ts` tratado como TypeScript

- Remove `.ts` das extensões reconhecidas, filtradas e coletadas como vídeo.
- Arquivos `.ts` passam a aparecer como arquivos genéricos, sem associação ao grupo de vídeos.
- Reclassifica uma única vez no SQLite arquivos `.ts` antigos que estavam marcados como vídeo, sem forçar recatalogação de diretórios intactos.

## 5.2.0 rev.31 — assinatura rápida de diretórios e identificação em borda

- Mostra a versão no canto inferior direito da borda do fzf, sem ocupar o cabeçalho.
- Compara uma assinatura MD5 determinística dos metadados dos itens ao reentrar em cada diretório; só atualiza registros do índice quando a assinatura muda.
- Mantém a otimização de preview sob demanda e o acumulador de seleção.

## 5.2.0 rev.30 — preview sob demanda e identificação visível

- Mostra `eazy 5.2.0 rev.30` no cabeçalho do navegador, na saída do Ctrl-Q e em `eazy --version`.
- Evita executar leitura detalhada de preview quando desativado e reduz consultas SQLite repetidas ao digitar o filtro.
- Preserva as estatísticas/acumulador de seleção e a interoperabilidade das playlists M3U.

## 5.2.0 — persistência local SQLite para filas e listas temporárias

- Migra as filas 1–3 e listas personalizadas do armazenamento permanente em arquivos para tabelas SQLite individuais no banco local.
- Inclui `migrate_eazy_lists.py`, com prévia, transações, backup do banco e preservação dos arquivos antigos durante a migração.
- Faz Ctrl+P e criação, inclusão, remoção, validação e reprodução de listas consultarem o catálogo e as tabelas SQLite; os arquivos temporários são apenas snapshots efêmeros de compatibilidade.
- Usa lookup de arquivos em lote ao abrir listas e sincroniza diretórios incrementalmente quando a assinatura de conteúdo muda.
- Preserva a migração do histórico SQLite, corrigida na 5.1.3, e mantém o arquivo de histórico legado intacto.
- Corrige a resolução do nome lógico no cabeçalho de listas SQL e registra a revisão de teste no `--version`.
- Atualiza Help TXT/HTML, man page, instaladores e artefatos de distribuição para 5.2.0.

## 5.1.3 — migração segura do histórico SQLite

- Reconstrói `history_items` diretamente do arquivo legado, preservando ordem, caracteres e a origem intacta.
- Usa a mesma barreira de migração em Ctrl+G e Ctrl+P → Histórico; contagens, caminhos e metadados vêm do SQLite.
- Corrige a leitura de timestamps pelo shell e inclui `eazy-index.py` nos instaladores e pacotes.

## 5.0.0 — Central de streaming integrada
- Restaura o seletor de navegador do easiea ao abrir o Help HTML e arquivos HTML.
- Usa o `easiea` enviado como base, preservando melhorias de seleção, exportação, manutenção e diagnóstico.
- Integra o `eazy-yt-stream` com pesquisa persistente, histórico de filmes assistidos, pergunta de favorito ao terminar, favoritos, duração dos vídeos e paginação de 30 resultados.
- Inclui o stream, IA, editor de notas, eazy-tor, man page e help no instalador e no pacote Debian.
- Remove o caminho fixo `/home/jim` do empacotamento e mantém os componentes em `/usr/bin` e `/usr/lib/eazy`.

## 3.2.10 — Enter py/sh/html com menu (estilo PDF)
- Ramo principal do Enter chama menu_arquivo_* para py, sh e html.

## 3.2.9 — Menus numerados
## 3.2.8 — Alt-X qtd/bytes
## 3.2.7 — SHELL_CMD e menus sh/html
## 3.2.6 — PYTHON_CMD
