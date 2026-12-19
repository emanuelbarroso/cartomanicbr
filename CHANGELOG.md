# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).
Versionamento: [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [Unreleased]

## [1.3.0] - 2026-12-19

### Alterado

- **Geometria atualizada para a Malha Municipal 2025 do IBGE** (via
  `geobr`), no lugar da de 2022: 5.571 municípios, agora com **Boa
  Esperança do Norte (MT, 5101837)**, instalado depois do Censo 2022 (o
  território saiu sobretudo de Nova Ubiratã e Sorriso). Os códigos dos
  outros 5.570 não mudaram, então classificações e projetos existentes
  continuam valendo. Estados também passam à malha 2025.
- Quem já usa o app recebe a geometria nova sozinho na próxima execução;
  o snapshot de 2022 continua no buffer, se quiser voltar a ele.
- Obtain from Internet > Municípios baixa a malha 2025.

### Corrigido

- **Download de geometria falhava com "Failed to download v2 metadata".**
  O `geobr` lista os arquivos pela API do GitHub, que aceita só 60
  consultas por hora por IP sem login. Quando isso falha, o app agora
  baixa o mesmo arquivo direto da release de dados do `geobr` (downloads
  de release não têm esse limite), e se os dois caminhos falharem mostra
  um só erro claro.

### Estatísticas gerais

- Com o Censo 2022 como fonte, o município criado depois do censo aparece
  sem população e sem área oficial, com aviso -- os números dele estão nos
  municípios de origem, então os totais continuam batendo com o IBGE. Nas
  estimativas (2024 em diante) ele já tem população própria.

### Testes

- 74 testes (eram 69): download de geometria (geobr, alternativa direta,
  erro único) e o município pós-censo nas Estatísticas gerais.

## [1.2.0] - 2026-12-19

### Adicionado

- **Censos anteriores (1991, 2000, 2010).** Nova fonte em Data > Obtain
  from Internet, "População dos censos anteriores (1991-2010)", via
  tabela 202 da API de agregados do IBGE -- uma cópia vem empacotada.
  Nas Estatísticas gerais, "Censo 2010", "Censo 2000" e "Censo 1991"
  entram como opções de população. Município que ainda não existia
  naquele censo aparece sem população, com um aviso dizendo quantos são
  -- a população dele está no município de origem, então os totais batem
  com o IBGE (146.825.475 / 169.799.170 / 190.755.799).
- Quem já usa o app recebe a cópia empacotada sozinho na próxima
  execução (é o primeiro dataset novo entregue pelo mecanismo da 1.1.2).

### Testes

- 69 testes (eram 65): leitura da tabela 202, totais do Brasil da cópia
  empacotada, e as novas opções/aviso das Estatísticas gerais.

## [1.1.2] - 2026-12-19

### Corrigido

- **Atualizar o app apagava os dados baixados pelo usuário.** Downloads e
  CSVs importados eram gravados dentro da pasta de instalação, e o
  instalador sobrescrevia o catálogo a cada atualização. Agora os dados
  do usuário ficam em `%LOCALAPPDATA%\CartomanicBR\data`, fora da
  instalação -- atualizar ou desinstalar não mexe neles.

### Alterado

- Os dados empacotados mudaram de `data/geo_cache/` pra `data/bundled/` e
  são só leitura em runtime. Na primeira execução, o app:
  - **migra** o armazenamento antigo (de uma instalação 1.1.x) pro local
    novo, com tudo que o usuário tinha baixado desde a última atualização;
  - **copia** os snapshots empacotados que o usuário ainda não recebeu,
    sem sobrescrever os dele -- é assim que dataset novo de uma versão
    futura chega a quem já usa o app. Cada snapshot empacotado é oferecido
    uma vez só: se o usuário substituir ou apagar, ele não volta.
- Variável de ambiente `CARTOMANIC_DATA_DIR` pra trocar o local dos dados
  (usada pelos testes e pra atualizar os dados empacotados).

### Testes

- 65 testes (eram 53): migração, cópia dos dados empacotados (uma vez só,
  sem sobrescrever, respeitando o buffer cheio) e local dos dados. Os
  testes nunca tocam o `%LOCALAPPDATA%` real.
- Testes de janela compartilham uma raiz Tk só: criar e destruir uma por
  teste fazia o Tcl falhar de vez em quando no Windows, pulando testes
  aleatoriamente.

## [1.1.1] - 2026-12-19

### Corrigido

- **Editor de esquema: nomes repetidos corrompiam o esquema.** Duas
  categorias com o mesmo nome (o jeito mais fácil: remover C1 de C1/C2/C3
  e usar "Adicionar Várias", que criava outro "C3") faziam o Salvar falhar
  no meio -- o esquema antigo já tinha sido apagado e o novo ficava pela
  metade. Agora o editor recusa nome repetido (ao adicionar, renomear e
  salvar), "Adicionar Várias" pula nomes já usados, e gravar o esquema
  (inclusive via Import JSON) é atômico: ou grava tudo, ou não muda nada.
- **Import JSON** recusa duas categorias com o mesmo nome, com mensagem
  clara, junto dos demais erros de validação.
- **Obtain from Internet: download salvo no dataset errado.** O destino
  era lido do formulário quando o download *terminava*; trocar o "Tipo de
  dado" durante o download gravava o resultado em outro dataset (ex.:
  geometria salva como estimativa de população, quebrando as
  Estatísticas gerais). O destino agora é fixado ao iniciar, e o
  formulário fica travado enquanto baixa.

### Testes

- 53 testes (eram 44): esquema atômico e sem nomes repetidos (motor,
  Import JSON e editor) e destino do download fixo.

## [1.1.0] - 2026-11-24

### Adicionado

**Estatísticas gerais**
- Nova janela (Data > Estatísticas gerais..., ou botão de gráfico na
  barra), não-modal, com abas Brasil / Regiões / Estados: por categoria,
  quantidade de municípios, área oficial (km²) e população, cada uma com
  seu %, mais em quantas UFs a categoria aparece.
- População selecionável entre Censo 2022 e os anos de estimativa do IBGE.
- Checkbox "Só estados incluídos no projeto".
- Em esquema hierárquico, segue o modo de visualização do mapa (`=` /
  `≥`, com Subtotal e "Outras categorias" pra manter os % somando 100%).
- Atualiza sozinha a cada mudança de classificação, esquema, modo,
  estados incluídos ou projeto.

**Dado geográfico**
- Duas novas fontes em Data > Obtain from Internet, via API de agregados
  do IBGE: "População e área (Censo 2022)" (tabela 4714, com área
  territorial oficial) e "População estimada (IBGE)" (tabela 6579, todos
  os anos depois do Censo). Uma cópia de cada vem empacotada, pra
  funcionar sem internet.

**Classificação**
- "Adição em Série": checkbox "Ocultar municípios já classificados em
  outra categoria", que tira da lista da esquerda quem já tem outra
  categoria (salva ou pendente) e mostra quantos foram ocultados.

### Testes

- 44 testes (eram 24): contas das estatísticas, leitura das respostas da
  API do IBGE (sem rede) e os primeiros testes de `gui/` -- smoke tests
  da Adição em Série e das Estatísticas gerais, abrindo janelas Tk de
  verdade (pulados onde não há Tk).

## [1.0.0] - 2026-10-05

Primeira versão pública. Reconstrução completa do legado `pybrmania`.

### Adicionado

**Projeto**
- Novo/Abrir/Salvar/Salvar Como/Fechar, com detecção de alterações não
  salvas e confirmação antes de descartar.
- Arquivo de projeto `.cmbr` (DuckDB) -- só metadados e tabelas pequenas,
  nunca geometria.
- Nome raiz da árvore editável, refletindo o que o projeto classifica.
- Um projeto novo começa sem nenhum estado; "Adicionar Estado"/"Adicionar
  Tudo" (com confirmação) povoam a árvore; "Remover Estado"/"Remover Tudo"
  fazem o inverso sem apagar classificação já feita.

**Dado geográfico**
- Data > Obtain from Internet (município via `geobr`/IBGE) e Obtain from
  CSV, com buffer de retenção de até 5 snapshots por dataset (substituir
  ou adicionar).
- Geometria de estados/municípios empacotada como GeoParquet.
- Detecção automática de ilhas geograficamente distantes (Fernando de
  Noronha/PE, Trindade e Martim Vaz/ES) via dissolve de geometria + teste
  de distância real -- desenhadas num quadro ampliado à parte, sem
  distorcer a escala do mapa principal.

**Classificação**
- Esquemas de legenda discretos ou hierárquicos, com editor completo
  (adicionar, adicionar várias em lote, remover, reordenar, cor).
- Gerador de gradiente de cor (2 cores + 4 receitas de interpolação) pra
  colorir um esquema hierárquico inteiro de uma vez.
- Clique esquerdo no mapa cicla categorias; clique direito limpa a
  classificação do município.
- "Adição em Série": mover municípios entre duas listas (com busca e
  destaque) e aplicar tudo de uma vez.
- Modos de visualização hierárquica: Tudo / `=` Exato / `≥` Hierarquia.
- Export/Import JSON do esquema + classificação, com validação completa
  antes de aplicar qualquer coisa (todo erro é acumulado e mostrado de
  uma vez).

**Mapa**
- Canvas interativo com hover (nome de município/UF ou estado),
  zoom, e redesenho automático (com debounce) ao redimensionar a janela.
- Preview de impressão: papéis A0-A5, retrato/paisagem, legenda opcional.

**Performance**
- Cache por estado do split ilha/continente (o cálculo geométrico mais
  caro do projeto).
- Recolorir incremental (por tag do Canvas) em vez de redesenhar o mapa
  inteiro a cada classificação.

**Distribuição**
- Empacotamento Windows via PyInstaller (`--onedir`) + instalador Inno
  Setup (LZMA2/ultra64, ~75% de compressão sobre a pasta instalada,
  instalação por usuário sem UAC, português brasileiro).

### Testes

- 24 testes automatizados cobrindo `engine/` (snapshot store, projeto,
  import/export de classificação). Camada `gui/` validada manualmente ao
  longo de todo o desenvolvimento.

[Unreleased]: https://github.com/emanuelbarroso/cartomanicbr/compare/v1.3.0...HEAD
[1.3.0]: https://github.com/emanuelbarroso/cartomanicbr/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/emanuelbarroso/cartomanicbr/compare/v1.1.2...v1.2.0
[1.1.2]: https://github.com/emanuelbarroso/cartomanicbr/compare/v1.1.1...v1.1.2
[1.1.1]: https://github.com/emanuelbarroso/cartomanicbr/compare/v1.1.0...v1.1.1
[1.1.0]: https://github.com/emanuelbarroso/cartomanicbr/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/emanuelbarroso/cartomanicbr/releases/tag/v1.0.0
