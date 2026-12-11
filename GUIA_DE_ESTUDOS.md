# Guia de estudos: DataPet Analytics

Use o projeto para praticar o caminho **CSV → limpeza → SQL → gráfico**. Antes de mudar o código, execute o app, abra o relatório e tente explicar de onde vêm os números.

## 1. Ler e limpar o arquivo

Comece por `datapet/cleaning.py`. O leitor CSV do Python preserva o conteúdo como texto e registra o número de linha; isso permite informar qual registro está incorreto, inclusive quando os campos vêm entre aspas. A tabela passa para o Pandas, que organiza os registros e detecta IDs que ficaram associados a mais de uma data.

`limpar_csv` devolve dois DataFrames: as linhas normalizadas e um relatório com linha e motivo. Uma quantidade negativa ou data inexistente não é preenchida com zero. Isso mudaria o faturamento, então a linha fica de fora e o painel avisa. O preço vai de texto a `Decimal` e daí a centavos inteiros. Experimente reproduzir no terminal a diferença entre `0.1 + 0.2` e `10 + 20`.

## 2. Consultar o SQLite

Em `datapet/analysis.py`, o banco é criado na memória para cada análise e fechado no final. `executemany` insere várias linhas; os números, datas e categorias seguem separados do texto SQL. O código monta somente a quantidade de marcadores `?` do filtro por categoria, sem interpolar dados na consulta.

Uma forma simplificada de ler a consulta dos indicadores:

```sql
SELECT COALESCE(SUM(quantidade * preco_centavos), 0) AS faturamento_centavos,
       COUNT(DISTINCT id_venda) AS vendas
FROM vendas
WHERE data BETWEEN ? AND ?;
```

- `WHERE` limita as datas. Como o formato é `AAAA-MM-DD`, a ordenação textual segue a ordem cronológica.
- `SUM` agrega os itens válidos. `COALESCE` devolve zero em vez de nulo em um recorte vazio.
- `DISTINCT` evita contar duas vezes a mesma venda quando ela tem dois itens.
- Nas outras consultas, `GROUP BY` produz uma linha por ano-mês ou por item; `ORDER BY` controla a fila do gráfico e dos rankings.
- `WITH recorte AS (...)` nomeia temporariamente o conjunto filtrado dentro de cada consulta. Não cria outra tabela permanente.

Os scripts usam SQL para recortar as vendas e montar agregados, e Pandas calcula a média dos meses de calendário a partir dos totais mensais. Assim, cada mês-ano observado tem o mesmo peso para a sazonalidade.

## 3. Construir o dashboard

Em `app.py`, os filtros da barra lateral são passados para `analisar`. O DataFrame mensal é recebido por `px.bar`; a sazonalidade usa `px.line` e os rankings, barras horizontais. Plotly cuida de abrir os detalhes ao passar o mouse. O Streamlit reexecuta o script quando o filtro muda e usa o novo recorte para atualizar números, gráficos e CSVs. O app lê a base e refaz o banco em cada análise: isso é simples para o limite definido, mas tem custo em reexecuções de bases maiores.

## 4. Conferir números e comportamento

Execute `python -m pytest -q`. Em `tests/test_dados.py`, uma base pequena tem números que podem ser calculados à mão. Os testes cobrem uma compra com múltiplos itens, registro inválido, filtro, exportação e recorte vazio. Em `tests/test_app.py`, `AppTest` executa a interface e muda uma categoria, conferindo se os indicadores acompanham. O teste da interface não substitui a inspeção visual no navegador.

## 5. Exercícios

1. Monte um CSV de três linhas para duas vendas e compare manualmente seu ticket com o app. Mude um preço e adicione um teste de regressão.
2. Adicione ao painel um filtro por tipo (Produto ou Serviço) usando parâmetros SQL, não interpolação de texto. Confira que todos os indicadores respeitam o filtro.
3. Acrescente participação percentual de cada categoria no faturamento. Escreva um teste em que as porcentagens somem 100% em um recorte com receita.
4. Crie um indicador de vendas por dia da semana e explique o que faria com dias que não têm registros.
5. Planeje como distinguir duplicatas de verdade. Quais dados seriam necessários para usar uma chave por item sem descartar compras válidas?

## 6. Treinar a explicação de entrevista

- **Por que SQL e Pandas?** Mostre a consulta que conta vendas distintas e a agregação que calcula sazonalidade.
- **E se uma compra tiver dois itens?** Demonstre com um CSV pequeno por que o ticket não é média dos itens.
- **Por que preço em centavos?** Mostre como isso mantém as somas precisas e diga onde o valor é arredondado.
- **Como o app lida com dados incorretos?** Importe uma data impossível e explique como o relatório separa linha e motivo.
- **O que não dá para afirmar com a demonstração?** Ela não comprova resultados de negócio, lucro ou um padrão sazonal real.
- **Qual foi seu papel e qual foi o da IA?** Rodrigo trouxe o recorte de negócio e pediu o projeto; esta primeira versão foi preparada com assistência de IA. Na entrevista, mostre o código que você conseguiu explicar, os casos que reproduziu e as mudanças que praticou. Credite a assistência nas partes que não escreveu sozinho.
