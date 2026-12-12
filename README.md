# DataPet Analytics 🐾

Dashboard em português para pequenos pet shops entenderem suas vendas: quanto faturaram, quais produtos e serviços tiveram mais saída e como a receita variou ao longo do tempo. Feito para estudo e portfólio; **a demonstração usa apenas dados simulados**.

## O que dá para fazer

- Abrir o dashboard com a base de demonstração ou importar um CSV UTF-8.
- Conferir quais linhas têm dados inconsistentes e baixar o relatório de erros.
- Filtrar por período e categoria e comparar faturamento, vendas, unidades e ticket médio.
- Explorar faturamento mensal, média por mês do ano e ranking de produtos e serviços.
- Exportar os itens do recorte e o faturamento mensal em CSV.

**Tecnologias:** Python, Streamlit, Pandas, SQLite/SQL, Plotly e pytest.

## Rodar localmente

Use Python 3.12. As dependências são gratuitas e o projeto não usa chaves, contas ou APIs externas.

```bash
python -m venv .venv
```

Ative com `.venv\Scripts\Activate.ps1` no PowerShell ou `source .venv/bin/activate` no Bash. No terminal aberto na pasta do projeto:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
python -m pytest -q
```

O Streamlit mostra o endereço local no terminal. Uma base fictícia é exibida ao abrir; use o botão **Baixar modelo CSV** para conferir as colunas, ou **Importar CSV** para analisar outra base.

## Dados e indicadores

Cada linha representa um item da venda. Uma mesma compra pode ter mais de uma linha com o mesmo `id_venda`. O ticket médio usa **vendas distintas**, não o número de linhas. Com filtro de categoria, entra somente a receita dos itens filtrados e o número de vendas que contêm esses itens. O faturamento é bruto e não representa lucro.

- [Dicionário de dados, validação e fórmulas](docs/DADOS_E_ANALISES.md)
- [Guia de estudos, exercícios e roteiro de entrevista](GUIA_DE_ESTUDOS.md)
- [CSV fictício de demonstração](data/vendas_simuladas.csv)

A aplicação recebe o arquivo na instância que estiver rodando o Streamlit e usa SQLite **em memória**, sem gravar o CSV no disco nem usar um serviço externo. Em uma hospedagem remota, o arquivo será enviado ao servidor dessa hospedagem; use apenas dados fictícios ou anonimizados. Este projeto não é um sistema fiscal ou ERP.

## Capturas da aplicação

As capturas abaixo foram feitas durante a execução local do Streamlit no Chromium, com dados simulados.

![Visão geral, faturamento mensal e sazonalidade com a base fictícia](docs/screenshots/dashboard.png)

[Ver rankings de produtos e serviços](docs/screenshots/mix.png) · [Ver tela em largura de celular](docs/screenshots/mobile.png)

**Validação da entrega:** testes automatizados da limpeza, do cálculo, dos filtros e da interface. A execução no navegador também foi conferida com importação de um CSV que contém uma linha inválida, download do relatório e visualização em largura de 390 px.

## Estrutura

```text
app.py                        Interface Streamlit e gráficos Plotly
datapet/cleaning.py           Leitura, validação, tratamento e exportação CSV
datapet/analysis.py           Banco SQLite em memória e consultas dos indicadores
data/gerar_demo.py            Gerador determinístico da base simulada
data/vendas_simuladas.csv      Base de exemplo sem dados pessoais
docs/DADOS_E_ANALISES.md       Dicionário de dados e metodologia
docs/screenshots/             Capturas da execução local
tests/                       Testes de limpeza, números, filtros, exportação e interface
GUIA_DE_ESTUDOS.md             Explicações e exercícios de prática
```

## Autoria e licença

Projeto de portfólio de Rodrigo Dominguez, estudante de Análise e Desenvolvimento de Sistemas. A especificação do problema e das funcionalidades foi solicitada por Rodrigo. Código, testes e documentação desta versão foram preparados com assistência de IA; os exercícios do guia servem para estudar, validar as decisões e praticar mudanças de forma autônoma. Nenhuma venda, cliente ou resultado comercial foi medido em um pet shop real.

Licença [MIT](LICENSE).
