# Dicionário de dados e metodologia

Formato de entrada: CSV UTF-8, com ou sem BOM, delimitado por vírgula ou ponto e vírgula. Use ponto como decimal em arquivos delimitados por vírgula, ou ponha o valor com vírgula entre aspas. Com ponto e vírgula como delimitador, ambos os separadores decimais são aceitos. O cabeçalho tem sete campos, em qualquer ordem. O limite é de 5 MB ou 50 mil linhas de dados. Datas são inclusivas.

| Coluna CSV | Tipo | Validação e significado |
| --- | --- | --- |
| `id_venda` | texto | Obrigatório, até 120 caracteres. O mesmo ID pode se repetir em vários itens, mas só em uma data. |
| `data` | data ISO | Obrigatória, formato AAAA-MM-DD, entre 1900 e 2100. É a data da venda. |
| `tipo` | texto | Produto ou Serviço; maiúsculas/minúsculas e Serviço sem acento são normalizados. |
| `categoria` | texto | Obrigatório, até 120 caracteres. Espaços e caixa são padronizados para agrupamento. |
| `item` | texto | Nome do produto ou serviço. Mesma normalização da categoria. |
| `quantidade` | inteiro | Unidades vendidas ou atendimentos lançados nesta linha, de 1 a 10.000. |
| `preco_unitario` | decimal | Preço por unidade em reais, não negativo, com até duas casas decimais e teto de R$ 1 milhão. No SQLite é convertido em `preco_centavos`, inteiro. |

Não há nome, CPF, telefone ou dados de animais. A base foi gerada por `python data/gerar_demo.py` com uma semente fixa e cobre janeiro de 2024 a dezembro de 2025. Oscilações simuladas não são evidência de mercado. As vendas com ID `DEMO-...` não existem.

## O que é rejeitado, e o que não é

- Arquivo inválido, codificação incorreta ou cabeçalho errado: a importação é interrompida e a interface mostra uma orientação.
- Linha com campo ausente, valor malformado ou fora dos limites: excluída e listada por posição no arquivo. A linha informada é a última linha física do registro CSV.
- ID de venda em mais de uma data **entre as linhas normalizadas**: todas as linhas normalizadas com aquele ID são excluídas por conflito.
- Linhas completamente vazias são ignoradas. Itens idênticos no mesmo pedido são mantidos: a planilha não possui identificador por item vendido e não é possível saber se a duplicação foi erro. Uma venda com um item inválido pode ter os itens válidos mantidos; o aviso de exclusão deve ser considerado na interpretação.

## Como ler os indicadores

| Indicador | Cálculo |
| --- | --- |
| Faturamento | Soma de quantidade × preço unitário dos itens selecionados, em reais. Não há custos, impostos, descontos ou devoluções no modelo. |
| Vendas | Contagem dos IDs distintos com ao menos um item no recorte. |
| Ticket médio | Faturamento ÷ vendas distintas. Se não houver venda, o painel exibe zero. |
| Unidades | Soma das quantidades, incluindo produtos e serviços. |
| Faturamento mensal | Faturamento agrupado por ano e mês de cada venda. Meses sem venda não aparecem. |
| Sazonalidade | Média dos totais mensais para cada mês do calendário entre os meses-ano observados. Confira quantos meses contribuíram. Filtros parciais podem deixar meses incompletos. |
| Rankings | Até dez itens por tipo, ordenados por unidades vendidas, com o nome como critério de desempate. |

**Exemplo:** venda A com duas rações de R$ 20 e um banho de R$ 50, e venda B com um petisco de R$ 10. Faturamento = R$ 100; duas vendas; ticket médio = R$ 50. Com filtro de produtos, faturamento = R$ 50; duas vendas; ticket médio = R$ 25. O banho não entra na receita filtrada.

SQLite armazena os valores em centavos e soma inteiros. A conversão para reais acontece na saída; ticket médio é arredondado somente na visualização. Os CSVs de saída são separados por ponto e vírgula, em UTF-8 com BOM e decimal com vírgula. São relatórios, não um arquivo preparado para reimportação.
