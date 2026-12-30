# Roteiro: montando o relatório no Power BI

Este roteiro monta o relatório a partir dos CSVs em `dados/tratados/`. A Parte 1 (modelo e medidas) pode ser pulada: o modelo já está pronto em `powerbi/`. Basta apontar o parâmetro `PastaDados` para a pasta `dados/tratados` do seu computador (**Transformar dados → Editar parâmetros**).

---

## Parte 1: Modelo de dados

### 1.1 Importar as tabelas

Em **Obter dados → Texto/CSV**, importe os 5 arquivos de `dados/tratados/`:

`fato_compras.csv`, `dim_produto.csv`, `dim_fornecedor.csv`, `dim_orgao.csv`, `dim_ipca.csv`

Os arquivos usam `;` como separador e `,` como decimal (padrão brasileiro). Antes de carregar, clique em **Transformar dados** e confira os tipos das colunas:

| Tabela | Coluna | Tipo |
|---|---|---|
| fato_compras | id_compra_item, sku, cnpj_fornecedor, codigo_uasg | **Texto** |
| fato_compras | data_compra | Data |
| fato_compras | quantidade, preco_unitario, valor_total | Número decimal |
| dim_produto | sku, codigo_catmat, codigo_pdm | **Texto** |
| dim_produto | fator_base | Número decimal |
| dim_fornecedor | cnpj_fornecedor | **Texto** |
| dim_orgao | codigo_uasg | **Texto** |
| dim_ipca | mes | Data |
| dim_ipca | ipca_numero_indice | Número decimal |

> **Atenção:** o Power Query tende a transformar `id_compra_item` e `cnpj_fornecedor` em número. Isso corta os zeros à esquerda e perde precisão. Eles precisam ser **Texto**.

### 1.2 Criar a tabela Calendário

**Modelagem → Nova tabela** e cole a fórmula `Calendario` de `dax/medidas.dax`. Depois:

1. **Ferramentas de tabela → Marcar como tabela de datas**, coluna `Data`.
2. Selecione a coluna `Ano Trimestre` → **Classificar por coluna** → `Ano Trimestre Ordem`.

### 1.3 Relacionamentos

Na exibição de **Modelo**, crie (todos um-para-muitos, filtro em direção única):

| De (lado 1) | Para (lado muitos) |
|---|---|
| Calendario[Data] | fato_compras[data_compra] |
| dim_produto[sku] | fato_compras[sku] |
| dim_fornecedor[cnpj_fornecedor] | fato_compras[cnpj_fornecedor] |
| dim_orgao[codigo_uasg] | fato_compras[codigo_uasg] |

A `dim_ipca` fica **sem relacionamento**: a medida `IPCA Indice` aplica o filtro de meses com `TREATAS`.

### 1.4 Medidas

1. **Página Inicial → Inserir dados**, crie uma tabela vazia chamada `_Medidas` (uma coluna qualquer, que depois pode ser ocultada).
2. Crie nela as medidas de `dax/medidas.dax`, na ordem do arquivo.
3. Copie o campo **Formato** de cada medida da lista no fim do arquivo. Exemplo: `+0.0%;-0.0%;0.0%` mostra o sinal nas porcentagens.
4. Em `dim_produto`, crie a coluna calculada `Produto Curto`, que está no mesmo arquivo. Ela encurta os nomes para caber nos gráficos.

> **Atenção:** se o Power BI apagar o formato com "p.p." de `Inflacao Cesta vs IPCA (p.p.)` ou de `Mediana vs Media (p.p.)` ao digitar, edite o arquivo `_Medidas.tmdl` com o Power BI fechado.

---

## Parte 2: Visuais (4 páginas)

As posições, fontes e cores abaixo são as do relatório em `powerbi/`. A página tem 1920 × 1080 px e usa só visuais nativos. Os nomes dos menus podem variar um pouco conforme a versão do Power BI.

### Estrutura comum

#### Posições

Ficam em Formatar visual › Geral › Propriedades.

| Visual | X | Y | Largura | Altura |
| --- | --- | --- | --- | --- |
| Faixa branca do topo | 0 | 0 | 1920 | 88 |
| Nome do relatório | 40 | 22 | 543 | 53 |
| Navegador de página | 584 | 21 | 718 | 67 |
| Filtro Categoria (páginas 1, 2 e 4) | 1495 | 12 | 247 | 72 |
| Filtro Ano | 1743 | 12 | 138 | 73 |
| Título da página | 40 | 97 | 1840 | 92 |
| Quatro cartões | 40, 506, 972 e 1438 | 203 | 442 | 148 |
| Gráficos e tabelas | conforme a página | 362 | conforme a página | até 687 |
| Rodapé com as fontes | 1610 | 1056 | 272 | 24 |

#### Fontes e cores

A fonte é Cambria em todos os visuais. `#1F3A5F` é o azul padrão dos textos de destaque, inclusive no nome do relatório (28 pt, negrito).

| Elemento | Tamanho | Cor |
| --- | --- | --- |
| Título da página | 24 pt, negrito | `#1F3A5F` |
| Subtítulo da página | 15 pt | padrão |
| Nome do cartão | 20 pt | `#1F3A5F` |
| Valor do cartão | 25 pt, negrito | `#1F3A5F`, ou medida de cor |
| Legenda do cartão | 16 pt | padrão |
| Título do gráfico | 20 pt | `#1F3A5F` |
| Eixos e rótulos | 13 pt; 11 pt se faltar espaço | padrão |
| Filtros | nome 15 pt, itens 14 pt | `#0E1A77` e `#132E53` |
| Rodapé | 12 pt | `#1F3A5F` |
| Fundo da página | – | `#F3F5F8` |
| Borda dos painéis | 1 px, cantos de 8 px, sem sombra | `#DDE3E9` |

#### Filtros e título

1. O filtro Ano usa seleção única e está sincronizado nas quatro páginas. Categoria aceita várias opções e está sincronizado nas páginas 1, 2 e 4 (Exibir › Sincronizar segmentações).
2. O título é um cartão com a medida `Titulo Pagina` da página e, em Rótulos de referência, a medida `Subtitulo Pagina`. O rótulo do valor, o fundo e a borda ficam desligados.
3. Nos cartões de indicador, a legenda também é um rótulo de referência, com o título dele desligado.

#### Cores pelo sinal

A janela de Regras do Power BI pede um intervalo com dois limites, então “menor que 0” não entra sozinho. A cor vem de uma medida: fx › Estilo de formato: **Valor do campo** › medida. Negativo fica verde, positivo fica laranja e zero fica cinza.

| Medida | Onde usar |
| --- | --- |
| `Cor Inflacao` | Página 1, barras de inflação |
| `Cor Diferenca IPCA` | Página 1, cartão Diferença para o IPCA |
| `Cor Efeito Preco` | Página 2, cartão do efeito total e barras |
| `Cor Variacao` | Página 2, cartão e coluna Variação |
| `Cor Desvio Ultimo Mes` | Página 3, cartão do último mês |
| `Cor PMP vs Media` | Página 3, coluna “vs. média” |

#### Texto das barras

Se os nomes e rótulos não crescerem com o tamanho da fonte, engrosse as barras: aumente a altura do gráfico ou reduza o espaço entre categorias. Nas barras de inflação, esse espaço ficou em 30%.

### Página 1: Visão geral

A página funciona em qualquer ano. Por isso, os títulos dos gráficos são neutros e a conclusão fica no título da página.

#### Cartões

| Nome | Valor | Legenda | Cor do valor |
| --- | --- | --- | --- |
| Inflação da cesta (média do ano) | `Inflacao Acumulada` | `Leg Inflacao Cesta` | `#1F3A5F` |
| IPCA (média do ano) | `IPCA Acumulado` | `Leg IPCA` | `#1F3A5F` |
| Diferença para o IPCA | `Inflacao Cesta vs IPCA (p.p.)` | `Leg Diferenca IPCA` | fx › `Cor Diferenca IPCA` |
| Valor homologado | `Valor Comprado`, em milhões, 1 casa | `Leg Valor Comprado` | `#1F3A5F` |

O título da página usa a média do ano, como os cartões. O trimestre oscila demais para sustentar a conclusão: conforme a regra de limpeza, o índice do 4º trimestre de 2026 vai de 103 a 123, com o IPCA em 121. “Valor homologado” não é gasto efetivo, porque 71% dele vem de registro de preços, em que a quantidade é estimada.

#### Gráfico de linhas

Posição: X 40, Y 362, largura 1200, altura 687.

1. **Eixo X:** `Ano` e `Trimestre`, com a hierarquia expandida e **Concatenar rótulos** desligado.
2. **Eixo Y:** mínimo e máximo automáticos. Com um filtro de categoria, o índice trimestral vai de 61 (Manutenção) a 149 (Escritório), e uma escala fixa esconderia a linha.
3. **Linhas:** interpolação Reta. `Indice de Preco` em `#1F3A5F` com 4 px; `IPCA Indice` em `#7C8894` com 2 px. Sem legenda e sem marcadores.
4. **Rótulo na ponta:** Rótulos de dados › Valor › Campo, com `Rotulo Ponta Cesta` e `Rotulo Ponta IPCA`.
5. **Linha do 100:** painel Análise › Linha constante › 100, tracejada, `#8E99A4`.
6. **Filtro de ano:** Editar interações › Nenhum, do filtro Ano para este gráfico.
7. Título: “Índice de preços por trimestre”. Subtítulo: “Média de 2022 = 100 · o filtro de ano não altera este gráfico”.

#### Barras de valor

Posição: X 1263, Y 362, largura 617, altura 336.

1. Cor › fx › Valor do campo › `Cor Destaque Categoria`. A maior fica azul e as outras, cinza.
2. Rótulos em milhões, com 1 casa. Eixo X desligado.
3. Título: “Valor homologado por categoria”. Subtítulo: “Valor homologado no ano”.

#### Barras de inflação

Posição: X 1263, Y 712, largura 617, altura 337.

1. Valor: `Inflacao Acumulada`, do maior para o menor.
2. Cor › fx › Valor do campo › `Cor Inflacao`.
3. Rótulos ligados e eixo X desligado.
4. Título: “Inflação por categoria”. Subtítulo: “Inflação acumulada, vs. média de 2022”.

Em 2022, as barras ficam zeradas, porque é o ano-base.

#### Como os textos reagem aos filtros

| Filtro | O que aparece |
| --- | --- |
| Uma categoria | O título começa com o nome dela: “Copa: preços de compra subiram...” |
| Preço abaixo da média de 2022 | “caíram desde 2022, enquanto o IPCA subiu” |
| Variação menor que 1% | “ficaram praticamente estáveis”, nos títulos das páginas 1 e 2 |
| Ano incompleto | O valor homologado é comparado com os mesmos meses do ano anterior |

### Página 2: Efeito preço

No cartão do título, use `Titulo Pagina 2` e `Subtitulo Pagina 2`.

#### Cartões

| Título | Valor | Rótulo de referência | Cor do valor |
| --- | --- | --- | --- |
| Efeito preço total | `Efeito Preco`, em milhares, sem casas | `Leg Efeito Preco` | fx › `Cor Efeito Preco` |
| Variação de preço | `Variacao de Preco vs Ano Anterior` | `Leg Variacao de Preco` | fx › `Cor Variacao` |
| Produtos que encareceram | `Efeito Altas`, em milhões, 1 casa | `Leg Produtos em Alta` | `#C2501E` |
| Produtos que baratearam | `Efeito Quedas`, em milhões, 1 casa | `Leg Produtos em Queda` | `#0B7A75` |

#### Barras dos 10 produtos

Posição: X 40, Y 361, largura 880, altura 687.

1. Eixo Y: `Produto Curto`. Eixo X: `Efeito Preco`.
2. **Dez maiores:** no painel Filtros, em `Produto Curto`, escolha N Superior, 10 itens, por valor `Efeito Preco Abs`, e aplique. Em 2026 saem 5 altas e 5 quedas.
3. Barras › Cor › fx › Valor do campo › `Cor Efeito Preco`.
4. Classifique por `Efeito Preco`, decrescente.
5. Eixo Y › Valores › Largura máxima: 45%, para o nome caber. Desligue o eixo X e as linhas de grade.
6. Rótulos de dados e nomes dos produtos em 13 pt. As unidades ficam automáticas (milhões).
7. Título: “Os 10 produtos que mais influenciaram no gasto”. Subtítulo: “Laranja: Encareceu. Verde: Barateou”.

#### Tabela

Posição: X 944, Y 362, largura 936, altura 687.

1. Campos, nesta ordem: `Produto Curto`, `PMP Ano Anterior`, `PMP`, `Variacao de Preco vs Ano Anterior`, `Quantidade`, `Efeito Preco`.
2. Aplique o mesmo filtro dos 10 maiores.
3. Renomeie com duplo clique em cada campo, no visual: Produto, PMP anterior, PMP atual, Variação, Qtd., Efeito (R$).
4. Formatação condicional › Cor da fonte em Variação › Valor do campo › `Cor Variacao`.
5. Desligue os totais, porque a soma de 10 produtos não bate com o cartão do total.
6. Estilo: Mínimo. Valores em 13 pt e cabeçalhos em 15 pt, `#1F3A5F`. Preenchimento de linha: 17.
7. Clique no cabeçalho Efeito para classificar do maior para o menor.

### Página 3: Detalhe do produto

No cartão do título, use `Titulo Pagina 3` e `Subtitulo Pagina 3`. O nome do produto aparece no início do título.

#### Filtro de produto

1. Ocupa o lugar do filtro Categoria, com o campo `Produto Curto`: X 1345, Y 12, largura 398, altura 72.
2. Estilo: Lista suspensa, com Seleção única.
3. Deixe “Água mineral galão 20 L” selecionado ao salvar: é o produto com maior efeito em 2026 e tem compras em todos os anos.

#### Cartões

| Título | Valor | Rótulo de referência | Cor do valor |
| --- | --- | --- | --- |
| Preço médio (PMP) | `PMP` | `Leg PMP` | `#1F3A5F` |
| Preço médio no ano-base | `PMP Base` | `Leg PMP Base` | `#1F3A5F` |
| Último mês vs. média 12M | `Desvio Ultimo Mes` | `Leg Desvio Ultimo Mes` | fx › `Cor Desvio Ultimo Mes` |
| Volume | `Quantidade`, unidades de exibição em Nenhum | `Leg Volume` | `#1F3A5F` |

Com Nenhum, produtos de pouco volume aparecem com o valor exato: 1.660, e não “2 Mil”.

#### Gráfico de linhas

Posição: X 40, Y 362, largura 1084, altura 687.

1. Eixo X: `Inicio Mes`, tipo Contínuo. Se o Power BI criar uma hierarquia de datas, escolha o próprio campo no menu dele.
2. Eixo Y: `PMP` e `PMP 12M`. Deixe o mínimo e o máximo automáticos, porque cada produto tem um preço.
3. `PMP` em `#A3AEB9` com 2 px; `PMP 12M` em `#1F3A5F` com 4 px. Interpolação Reta, sem legenda e sem marcadores.
4. **Filtro deste visual:** `PMP` não está em branco. Sem ele, a média de 12 meses avança até dezembro de 2026, mês sem compras.
5. Rótulos de dados por série, em Valor › Campo: `Rotulo Ponta PMP` e `Rotulo Ponta PMP 12M`. Deve aparecer “Mês 10,19” e “12M 9,50”.
6. Editar interações: o filtro Ano fica em Nenhum neste gráfico.
7. Título: “Preço médio mensal e média móvel de 12 meses”. Subtítulo: “Cinza: Preço do mês. Azul: Média de 12 meses”.

#### Tabela de fornecedores

Posição: X 1148, Y 362, largura 732, altura 687. Valores em 11 pt e cabeçalhos em 13 pt.

1. Campos: `fornecedor`, `Compras (registros)`, `Quantidade`, `PMP`, `PMP vs Media do Produto`.
2. Sem filtro de N Superior: a coluna “vs. média” compara com todos os fornecedores, e mostrar só alguns daria uma leitura parcial.
3. Renomeie: Fornecedor, Compras, Qtd., PMP, vs. média. Classifique por Qtd., decrescente.
4. Cor da fonte em “vs. média” › Valor do campo › `Cor PMP vs Media`. Desligue os totais.
5. Título: “Fornecedores por quantidade”. Subtítulo: fx › `Subtitulo Fornecedores`.

### Página 4: Média x Mediana

A página responde a uma pergunta: o resultado muda se o preço médio for trocado pela mediana? A mediana é o preço do meio, e um contrato muito caro quase não a altera. No cartão do título, use `Titulo Pagina 4` e `Subtitulo Pagina 4`.

#### Cartões

| Nome | Valor | Legenda | Cor do valor |
| --- | --- | --- | --- |
| Inflação pela média | `Inflacao Acumulada` | `Leg Inflacao Cesta` | `#1F3A5F` |
| Inflação pela mediana | `Inflacao Mediana` | `Leg Mediana` | `#1F3A5F` |
| IPCA (média do ano) | `IPCA Acumulado` | `Leg IPCA` | `#1F3A5F` |
| Mediana menos média | `Mediana vs Media (p.p.)` | `Leg Mediana vs Media` | `#1F3A5F` |

O último cartão não usa cor pelo sinal, porque a mediana ficar acima ou abaixo da média não é bom nem ruim.

#### Gráfico de linhas

Posição: X 40, Y 362, largura 880, altura 687.

1. **Eixo X:** só `Ano`, tipo Categórico. Por trimestre há menos compras de cada produto, e a mediana oscila mais.
2. **Eixo Y:** `Indice de Preco`, `Indice Mediana` e `IPCA Indice`, com mínimo e máximo automáticos.
3. **Linhas:** interpolação Reta. Média em `#1F3A5F` com 4 px, mediana em `#8A4FA8` com 4 px e IPCA em `#7C8894` com 2 px. Sem legenda e sem marcadores.
4. **Rótulo na ponta:** Rótulos de dados › Valor › Campo, com `Rotulo Ponta Media`, `Rotulo Ponta Mediana` e `Rotulo Ponta IPCA`.
5. **Linha do 100:** a mesma da página 1.
6. **Filtro de ano:** Editar interações › Nenhum, do filtro Ano para este gráfico.
7. Título: “Índice de preços pela média e pela mediana”. Subtítulo: “2022 = 100 · o filtro de ano não altera este gráfico”.

A mediana é roxa porque laranja e verde já significam alta e queda no relatório.

#### Barras por grupo de produto

Posição: X 944, Y 362, largura 936, altura 687.

1. Visual: gráfico de barras clusterizado. Eixo Y: `grupo_produto`. Eixo X: `Inflacao Acumulada` e `Inflacao Mediana`.
2. No visual, renomeie os campos para Média e Mediana, com duplo clique em cada um.
3. Cores fixas: Média em `#1F3A5F` e Mediana em `#8A4FA8`. Legenda ligada, no topo, em Cambria, 12 pt.
4. Classifique por Média, decrescente. São 16 grupos.
5. Rótulos de dados ligados, 11 pt, com 20% de espaço entre categorias, para os dois rótulos caberem. Desligue o eixo X e as linhas de grade.
6. Título: “Inflação por grupo de produto”. Subtítulo: “Vs. 2022 · preços muito fora da curva saem antes das duas contas”.

Em 2022, as barras ficam zeradas, porque é o ano-base.

#### Como o título reage

| Situação | O que o título diz |
| --- | --- |
| Média e mediana do mesmo lado do IPCA | “Pela média e pela mediana, os preços ficaram abaixo do IPCA” |
| Uma acima e a outra abaixo | “Copa: só pela mediana os preços ficaram acima do IPCA” |
| Ano-base | “2022 é o ano-base da comparação” |

Em 2026, na categoria Copa, a média dá +16,8% e a mediana, +21,1%, com o IPCA em +19,4%. Nesse caso, a conclusão depende da conta usada.

---

## Parte 3: Conferir os números

Compare o relatório com os arquivos de `dados/tratados/gabarito/`. Os valores da mediana estão em `media_mediana_anual.csv`. Exemplos:

| Contexto do visual | Medida | Valor esperado |
|---|---|---|
| Ano = 2023 | Indice de Preco | 98,5 |
| Ano = 2025 | Indice de Preco | 106,7 |
| Ano = 2026 | Indice de Preco | 108,5 |
| Ano = 2026 | Variacao de Preco vs Ano Anterior | 0,6% |
| Ano = 2025 | Efeito Preco | R$ 4.325.591 |
| Ano Trimestre = 2026 T4 | Indice de Preco | 116,5 |
| Ano Trimestre = 2026 T4 | IPCA Indice | 121,0 |
| Ano = 2025 | Indice Mediana | 109,4 |
| Ano = 2026 | Indice Mediana | 111,3 |

Com Ano = 2026, todas as categorias e o galão de 20 L na página 3, os cartões devem mostrar:

| Página | Valores |
|---|---|
| Visão geral | +8,5% · +19,4% · -10,8 p.p. · R$ 115,7 Mi |
| Efeito preço | R$ 662 Mil · +0,6% · R$ 4,9 Mi (30 produtos) · -R$ 4,3 Mi (22 produtos) |
| Detalhes do produto | R$ 9,31 · R$ 7,82 · +7,3% · 4.151.126 |
| Média x Mediana | +8,5% · +11,3% · +19,4% · +2,7 p.p. |

Se algum número não bater, os suspeitos mais comuns são: tipo de coluna errado (ex.: `sku` como número), relacionamento faltando ou Calendário não marcado como tabela de datas.

---

## Parte 4: Salvar para o GitHub

1. **Arquivo → Opções → Recursos de visualização prévia** → ative **Salvar como projeto do Power BI (.pbip)**. Reinicie o Power BI se ele pedir.
2. **Arquivo → Salvar como** → tipo **.pbip** → pasta `powerbi/`, nome `indice_inflacao_compras`.
3. O formato PBIP salva o modelo e o relatório como arquivos de texto, que o Git consegue versionar e comparar.
4. Depois de mudar o relatório, refaça os prints em `docs/img/`: `dashboard.png`, `efeito_preco.png`, `detalhe_produto.png` e `media_mediana.png`.
