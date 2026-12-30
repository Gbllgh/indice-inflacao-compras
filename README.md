# Índice de Inflação de Compras

Quanto os preços pagos pelos materiais de consumo realmente subiram? A inflação oficial (IPCA) mede o custo de vida das famílias, não o que uma organização compra. Este projeto calcula um **índice de inflação de compras** próprio, mede o **efeito preço** (quanto a mais se pagou só porque os preços mudaram) e sinaliza **compras acima da média recente**.

O projeto reproduz, com **dados públicos**, um tipo de análise que desenvolvi profissionalmente em Power BI sobre dados de compras de um ERP (TOTVS Protheus). Os dados da empresa são confidenciais; aqui a fonte são as compras públicas registradas no Compras.gov.br por órgãos federais, estaduais e municipais.

**Período dos dados:** compras de jan/2022 a nov/2026 e IPCA até out/2026. Dados baixados em 10/12/2026.

**Ferramentas:** Python · SQL (DuckDB) · Power BI · DAX · Git

---

## Principais resultados

> Base: 42.306 compras de 52 produtos, feitas por 4.818 unidades compradoras a 9.767 fornecedores, de jan/2022 a nov/2026. São 49% de órgãos federais, 26% estaduais e 25% municipais.

- Na média de 2026, os preços da cesta estavam **8,5%** acima da média de 2022, contra **19,4%** do IPCA. Os preços de compra ficaram abaixo da inflação oficial em todos os anos, de 2023 a 2026.
- O comportamento muda muito entre categorias. O preço médio do **açúcar** caiu entre 7% e 16% de 2025 para 2026, conforme o item, enquanto a **água mineral em galão de 20 L** (o item com maior gasto da cesta) subiu 5,8%.
- De 2025 para 2026, os preços ficaram **praticamente estáveis** (+0,6%): as altas da água e de alguns itens de limpeza foram compensadas pela queda do açúcar e do papel toalha.
- A conclusão se mantém com outra conta: usando a **mediana** no lugar do preço médio, a cesta subiu **11,3%**, ainda abaixo do IPCA.

## O relatório

**Visão geral:** o índice da cesta contra o IPCA, por ano e por trimestre.

![Página Visão geral: índice da cesta de compras comparado ao IPCA desde 2022](docs/img/dashboard.png)

**Efeito preço:** quais produtos mais pesaram na mudança de um ano para o outro.

![Página Efeito preço: os 10 produtos com maior efeito preço em 2026](docs/img/efeito_preco.png)

**Detalhes do produto:** a evolução do preço de um item e os fornecedores acima ou abaixo da média.

![Página Detalhes do produto: água mineral em galão de 20 L](docs/img/detalhe_produto.png)

**Média x Mediana:** o resultado muda se o preço médio for trocado pela mediana?

![Página Média x Mediana: índice da cesta calculado pelas duas medidas, comparado ao IPCA](docs/img/media_mediana.png)

---

## Arquitetura

```mermaid
flowchart LR
    A[API Compras.gov.br<br/>preços praticados] --> C[01_baixar_dados.py]
    B[API SIDRA/IBGE<br/>IPCA] --> C
    C --> D[(dados/brutos)]
    D --> E[02_transformar.py<br/>executa sql/*.sql no DuckDB]
    E --> F[(dados/tratados<br/>modelo estrela em CSV)]
    E --> G[(dados/tratados/gabarito<br/>números de controle)]
    F --> H[Power BI<br/>medidas DAX]
    G -.valida.-> H
```

### Etapas de tratamento (SQL)

| Script | O que faz |
|---|---|
| `sql/01_staging.sql` | Carrega os dados brutos e remove itens duplicados, mantendo a versão mais recente de cada um |
| `sql/02_conversao_unidades.sql` | Padroniza as unidades de fornecimento (ex.: "FR 1 L", "GRF 1 L" e "FR 1000 ML" viram 1 L) |
| `sql/03_limpeza.sql` | Define os produtos comparáveis e remove preços e quantidades atípicas |
| `sql/04_modelo.sql` | Monta o modelo estrela: `fato_compras`, `dim_produto`, `dim_fornecedor`, `dim_orgao`, `dim_ipca` |
| `sql/05_indice_referencia.sql` | Recalcula os indicadores em SQL, como gabarito para validar o DAX |

Cada exclusão fica registrada no log da limpeza (`dados/tratados/gabarito/log_limpeza.csv`):

| Etapa | Registros |
|---|---:|
| Registros brutos da API | 222.565 |
| Após remover duplicados | 221.093 |
| Após remover unidades ambíguas e valores inválidos | 190.045 |
| Após restringir aos produtos comparáveis | 47.167 |
| Após remover preços fora da curva | 42.760 |
| Após remover quantidades atípicas (base final) | 42.306 |

---

## Metodologia

**Produto (SKU) = item do catálogo (CATMAT) + embalagem.** Assim como em um ERP, "café 500 g" e "café 1 kg" são produtos diferentes. Comparar o preço de embalagens diferentes distorceria o índice. A cesta tem 16 grupos de produto em 4 categorias (Copa, Limpeza e higiene, Escritório, Manutenção), com os 2 itens mais comprados de cada grupo nas 2 embalagens mais comuns.

**PMP (preço médio ponderado)** = Σ valor / Σ quantidade, por produto e período.

**Índice de preços (Laspeyres de base fixa, 2022 = 100):**

$$\text{Índice}_t = 100 \times \frac{\sum_i w_i \cdot \frac{PMP_{i,t}}{PMP_{i,2022}}}{\sum_i w_i}$$

O peso $w_i$ é o gasto com o produto em 2022. Só entram produtos comprados no período e no ano-base.

**Efeito preço** = Σ (PMP atual − PMP do ano anterior) × quantidade atual. É quanto a mais (ou a menos) se pagou só pela mudança de preço, mantendo as quantidades compradas.

**Desvio vs média de 12 meses** = PMP do período / PMP dos últimos 12 meses − 1. Funciona como alerta de compra acima do preço recente.

### Decisões técnicas

- **Base fixa em vez de índice encadeado.** Testei primeiro um índice encadeado mês a mês, ponderado pelo gasto. Como as quantidades de compras públicas variam muito de um mês para outro, o índice sofreu *chain drift*: chegou a 46 pontos enquanto o IPCA subia 26%. Com base fixa, cada período é comparado diretamente com 2022 e o problema desaparece.
- **Conversão de unidades.** O mesmo produto aparece com codificações diferentes. Uma tabela de conversão leva tudo para uma unidade base (kg, litro ou unidade). Combinações ambíguas, como "caixa com 24 unidades" de detergente sem o volume do frasco, são descartadas, não adivinhadas.
- **Preços e quantidades atípicas.** Preços fora da faixa de 40% a 250% da mediana anual do produto costumam ser erros de digitação ou de unidade. Também removi o 1% de maior quantidade de cada produto: atas de registro de preço trazem volumes gigantes (ex.: 19 milhões de litros de água) que dominariam o preço médio ponderado.
- **Validação cruzada.** Os indicadores foram calculados de forma independente em SQL e em Python, e os resultados conferem. As medidas DAX são validadas contra o mesmo gabarito.

### Teste de robustez

`scripts/03_teste_robustez.py` refaz os indicadores com outras regras de limpeza e estima a margem de incerteza com 500 reamostras das unidades compradoras (2022 = 100):

| Indicador | Resultado | Entre as regras de limpeza | Intervalo de 95% | IPCA |
|---|---:|---:|---:|---:|
| Índice de 2026 (média do ano) | 108,5 | 96,1 a 115,9 | 103,8 a 114,6 | 119,4 |
| Índice do 4º trimestre de 2026 | 116,5 | 102,6 a 123,0 | 102,2 a 137,9 | 121,0 |
| Variação de preço 2026 vs. 2025 | +0,6% | -25,8% a +3,8% | -3,5% a +4,9% | – |

A conclusão sobre a média de 2026 resiste aos dois testes. A do trimestre e o sinal do efeito preço, não.

### Média ou mediana?

O PMP é uma média, e um contrato muito caro pode puxá-la para cima. A mediana é o preço do meio e quase não muda nesse caso. `scripts/05_media_mediana.py` refaz o índice com a mediana, mantendo os mesmos produtos e pesos:

| Variação, 2022 a 2026 | Média (PMP) | Mediana |
|---|---:|---:|
| Cesta | +8,5% | +11,3% |
| Café | +65,4% | +81,0% |
| Água mineral | +17,2% | +23,9% |
| Açúcar | -14,7% | -21,4% |
| IPCA | +19,4% | +19,4% |

A cesta fica abaixo do IPCA pelas duas contas, em todos os anos. A alta do café não vem de contratos fora da curva: pela mediana, ela é ainda maior. Já na categoria Copa as duas medidas discordam em 2026: +16,8% pela média e +21,1% pela mediana, uma abaixo e a outra acima do IPCA.

As duas contas usam a base já sem os preços atípicos. A mediana dá o mesmo peso a cada compra, grande ou pequena, enquanto o PMP pesa pela quantidade. Por isso o relatório usa o PMP como medida principal.

### Comparação entre estados

`scripts/04_comparacao_estados.py` responde a três perguntas que não estão nas páginas do relatório. O intervalo de 95% usa 1.000 reamostras das unidades compradoras.

**O resultado muda se eu comparar só compras do mesmo estado?** Muda o tamanho, não a direção:

| Comparação, 2022 a 2026 | Variação | Intervalo de 95% | IPCA |
|---|---:|---:|---:|
| Todas as compras (relatório) | +8,5% | 4,1% a 14,9% | +19,4% |
| Só compras do mesmo estado | +14,0% | 10,4% a 19,9% | +19,4% |

Parte da diferença para o IPCA vem, portanto, de mudanças nos estados que compraram. No segundo caso, o limite superior do intervalo encosta no IPCA.

**Que produtos mais mudaram de preço?** O café subiu 65% (intervalo de 41% a 96%), a água mineral subiu 17% (8% a 29%) e o açúcar caiu 15% (-20% a -6%). Dos 51 produtos comparáveis, 29 estavam mais baratos em 2026 do que em 2022.

**Quanto o preço varia entre estados?** Em 2026, o preço mediano do galão de água de 20 L foi de R$ 7,50 em Pernambuco (68 compras) a R$ 16,70 em Santa Catarina (51 compras), entre os estados com pelo menos 15 compras. A diferença inclui frete, quantidade e condições de cada contrato.

### Limitações

- Preços de compras públicas incluem frete e condições regionais. Não são preços de varejo.
- O valor é homologado, não gasto efetivo: 71% dele vem de registro de preços, em que a quantidade é uma estimativa da ata, não o volume entregue.
- O índice trimestral oscila muito. Conforme a regra de limpeza, o do 4º trimestre de 2026 varia de 103 a 123 (IPCA: 121). Por isso as conclusões usam a média do ano; a de 2026 ficou abaixo do IPCA em todas as regras testadas.
- O sinal do efeito preço de 2026 também depende da limpeza. O resultado deve ser lido como estabilidade, não como alta.
- Os dados foram baixados em 10/12/2026. Compras recentes ainda estavam sendo registradas, então nov/2026 está incompleto. O IPCA de novembro ainda não estava disponível: com ele, a alta do IPCA iria de 19,4% para 19,6%, sem mudar a conclusão.
- Parte dos fornecedores é pessoa física ou MEI. O CPF deles está mascarado nos dados tratados.
- A cesta é uma amostra de materiais de consumo, não representa todo o gasto público.

---

## Como reproduzir

Requisitos: Python 3.10+ e Power BI Desktop.

```bash
pip install -r requirements.txt
python scripts/01_baixar_dados.py   # ~5 min: baixa os dados das APIs públicas
python scripts/02_transformar.py    # executa o SQL e gera dados/tratados
python scripts/03_teste_robustez.py # opcional: testa se as conclusões resistem a outras regras
python scripts/04_comparacao_estados.py # opcional: compara estados e grupos de produto
python scripts/05_media_mediana.py  # opcional: refaz o índice com a mediana
```

O botão Atualizar do Power BI só relê os CSVs. Para incluir meses novos, mude a data final em `scripts/01_baixar_dados.py` (`DATA_FIM`) e em `sql/03_limpeza.sql`, e rode os dois scripts antes. A tabela Calendário vai até dez/2026.

Os dados brutos não estão no repositório; o primeiro script os baixa de novo. Os resultados podem mudar um pouco, porque o Compras.gov.br continua recebendo registros. Para ver o relatório com os números deste README, use os CSVs de `dados/tratados`, que já estão aqui.

Para abrir o relatório, use `powerbi/indice_inflacao_compras.pbip` e aponte o parâmetro `PastaDados` para a pasta `dados/tratados` do seu computador (**Transformar dados → Editar parâmetros**). Também dá para seguir `docs/roteiro_power_bi.md` para montar o modelo do zero.

## Estrutura do projeto

```
├── dados/
│   ├── brutos/          dados como vieram das APIs (gerados pelo script)
│   ├── referencia/      cesta de produtos e nomes amigáveis
│   └── tratados/        modelo estrela (CSV) + gabarito de validação
├── sql/                 transformações (DuckDB)
├── scripts/             download, orquestração e análises complementares (Python)
├── dax/medidas.dax      tabela Calendário e medidas DAX
├── docs/                roteiro do Power BI e imagens do relatório
└── powerbi/             relatório em formato PBIP
```

## Fontes

- Compras.gov.br, API de Dados Abertos, módulo Pesquisa de Preços (preços praticados): https://dadosabertos.compras.gov.br
- IBGE, SIDRA, tabela 1737 (IPCA, número-índice): https://sidra.ibge.gov.br/tabela/1737

---

**Gustavo Ballogh** · [LinkedIn](https://www.linkedin.com/in/gustavo-ballogh/) · [GitHub](https://github.com/Gbllgh)
