"""Interface do DataPet Analytics. Execute com streamlit run app.py."""
from datetime import date
from pathlib import Path

import plotly.express as px
import streamlit as st

from datapet.analysis import analisar
from datapet.cleaning import csv_para_download, limpar_csv

BASE_DEMO = Path(__file__).parent / "data" / "vendas_simuladas.csv"
MESES = dict(zip((f"{m:02}" for m in range(1, 13)),
                 "Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez".split()))


def moeda(valor):
    centavos = f"{valor:,.2f}".translate(str.maketrans(",.", ".,"))
    return f"R$ {centavos}"


def formatar_grafico(figura, altura=320):
    figura.update_layout(
        template="plotly_white", height=altura, margin=dict(l=12, r=12, t=14, b=12),
        font=dict(family="sans-serif", color="#183138"),
        paper_bgcolor="#fff", plot_bgcolor="#fff",
    )
    figura.update_yaxes(gridcolor="#e7eff0")
    return figura


def ranking(tabela, titulo, cor):
    st.subheader(titulo)
    if tabela.empty:
        st.info("Sem itens neste recorte.")
        return
    figura = px.bar(tabela, x="unidades", y="item", orientation="h",
                    labels={"unidades": "Unidades", "item": ""}, color_discrete_sequence=[cor])
    figura.update_yaxes(autorange="reversed")
    st.plotly_chart(formatar_grafico(figura), width="stretch")


def main():
    st.set_page_config(page_title="DataPet Analytics", page_icon="🐾", layout="wide")
    st.title("DataPet Analytics")
    st.caption("INTELIGÊNCIA DE NEGÓCIO  /  PET SHOPS")
    st.write("Veja o que gera receita, quais itens têm mais saída e como as vendas variam ao longo do ano.")

    with st.sidebar:
        st.header("Base e filtros")
        arquivo = st.file_uploader(
            "Importar CSV", type=["csv"],
            help="UTF-8, até 5 MB. Use o cabeçalho e o padrão de datas do modelo."
        )
        st.download_button(
            "Baixar modelo CSV", BASE_DEMO.read_bytes(), file_name=BASE_DEMO.name,
            mime="text/csv",
        )
        st.caption("Use uma base fictícia ou sem dados pessoais. O processamento ocorre na instância que roda a aplicação.")

    if arquivo is None:
        st.info("Modo demonstração: todos os dados da base de exemplo são fictícios.")
        conteudo = BASE_DEMO.read_bytes()
    else:
        st.caption("Fonte: arquivo carregado nesta sessão.")
        conteudo = arquivo.getvalue()
    try:
        vendas, inconsistencias = limpar_csv(conteudo)
    except ValueError as erro:
        st.error(str(erro))
        return

    if not inconsistencias.empty:
        st.warning(f"{len(inconsistencias)} linha(s) inválida(s) ficaram fora dos indicadores.")
        with st.expander("Ver inconsistências"):
            st.dataframe(inconsistencias, hide_index=True, width="stretch")
            st.download_button("Exportar inconsistências", csv_para_download(inconsistencias),
                               "inconsistencias.csv", "text/csv")
    if vendas.empty:
        st.info("Nenhuma linha válida para analisar. Baixe o modelo e confira os campos.")
        return

    primeira_data = date.fromisoformat(vendas["data"].min())
    ultima_data = date.fromisoformat(vendas["data"].max())
    with st.sidebar:
        periodo = st.date_input("Período", value=(primeira_data, ultima_data),
                                min_value=primeira_data, max_value=ultima_data,
                                format="DD/MM/YYYY")
        categorias = st.multiselect("Categorias", sorted(vendas["categoria"].unique()),
                                     placeholder="Todas as categorias")
        st.caption("As datas inicial e final estão incluídas.")
    if len(periodo) != 2:
        st.info("Selecione as duas datas para aplicar o período.")
        return

    painel = analisar(vendas, *periodo, categorias)
    st.divider()
    st.header("Visão geral")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Faturamento", moeda(painel["faturamento"]))
    c2.metric("Vendas", f"{painel['vendas']}")
    c3.metric("Ticket médio", moeda(painel["ticket_medio"]))
    c4.metric("Unidades", f"{painel['unidades']}")
    st.caption("Ticket médio = receita dos itens selecionados ÷ número de vendas distintas com itens no recorte.")
    if not painel["vendas"]:
        st.info("Nenhuma venda para os filtros selecionados.")
        return

    geral, mix, detalhe = st.tabs(["Receita e sazonalidade", "Mix de vendas", "Relatório"])
    with geral:
        a, b = st.columns(2)
        with a:
            st.subheader("Faturamento mensal")
            mensal = painel["mensal"]
            figura = px.bar(mensal, x="mes", y="faturamento", color_discrete_sequence=["#147d78"],
                            labels={"mes": "Mês", "faturamento": "Faturamento (R$)"})
            meses = mensal["mes"].tolist()
            passo = max(1, (len(meses) + 7) // 8)
            figura.update_xaxes(type="category", tickvals=meses[::passo], tickangle=-35)
            st.plotly_chart(formatar_grafico(figura), width="stretch")
        with b:
            st.subheader("Sazonalidade")
            saz = painel["sazonal"].assign(mes=lambda t: t["mes_numero"].map(MESES))
            figura = px.line(saz, x="mes", y="media_faturamento", markers=True,
                             hover_data={"meses_observados": True}, color_discrete_sequence=["#d46b28"],
                             labels={"mes": "Mês do ano", "media_faturamento": "Média mensal (R$)",
                                     "meses_observados": "Meses com vendas"})
            st.plotly_chart(formatar_grafico(figura), width="stretch")
        st.caption("A média usa somente meses que têm vendas no recorte. Meses-ano sem registros não contam como zero; períodos incompletos e séries curtas podem distorcer a comparação.")
    with mix:
        c1, c2 = st.columns(2)
        with c1:
            ranking(painel["produtos"], "Produtos mais vendidos", "#147d78")
        with c2:
            ranking(painel["servicos"], "Serviços mais procurados", "#d46b28")
    with detalhe:
        st.subheader("Vendas no recorte")
        st.dataframe(painel["detalhes"], hide_index=True, width="stretch")
        st.download_button("Exportar vendas", csv_para_download(painel["detalhes"]),
                           "vendas_datapet.csv", "text/csv")
        st.download_button("Exportar faturamento mensal", csv_para_download(painel["mensal"]),
                           "faturamento_mensal_datapet.csv", "text/csv")


if __name__ == "__main__":
    main()
