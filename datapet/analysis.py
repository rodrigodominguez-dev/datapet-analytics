"""Consultas analíticas SQLite: o mesmo recorte alimenta toda a interface."""
from contextlib import closing
import sqlite3

import pandas as pd

from .cleaning import NORMALIZADAS

CREATE_TABLE = """
CREATE TABLE vendas (
    id_venda TEXT NOT NULL, data TEXT NOT NULL,
    tipo TEXT NOT NULL CHECK (tipo IN ('Produto','Serviço')),
    categoria TEXT NOT NULL, item TEXT NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    preco_centavos INTEGER NOT NULL CHECK (preco_centavos >= 0)
)
"""


def _filtro(de, ate, categorias):
    categorias = tuple(categorias)
    parametros = [str(de), str(ate)]
    if categorias:
        marcadores = ",".join("?" for _ in categorias)
        return f"data BETWEEN ? AND ? AND categoria IN ({marcadores})", parametros + list(categorias)
    return "data BETWEEN ? AND ?", parametros


def analisar(vendas: pd.DataFrame, de, ate, categorias=()) -> dict:
    """SQLite local em memória: nenhum upload é enviado ou salvo pelo app."""
    clausula, parametros = _filtro(de, ate, categorias)
    recorte = f"WITH recorte AS (SELECT * FROM vendas WHERE {clausula}) "
    with closing(sqlite3.connect(":memory:")) as banco:
        banco.execute(CREATE_TABLE)
        banco.executemany(
            "INSERT INTO vendas VALUES (?, ?, ?, ?, ?, ?, ?)",
            vendas[NORMALIZADAS].itertuples(index=False, name=None),
        )

        def consultar(sql, extra=()):
            return pd.read_sql_query(recorte + sql, banco, params=[*parametros, *extra])

        totais = consultar("""
            SELECT COALESCE(SUM(quantidade * preco_centavos), 0) AS faturamento_centavos,
                   COUNT(DISTINCT id_venda) AS vendas,
                   COALESCE(SUM(quantidade), 0) AS unidades
            FROM recorte
        """).iloc[0].to_dict()
        valor = int(totais["faturamento_centavos"])
        total_vendas = int(totais["vendas"])
        mensal = consultar("""
            SELECT substr(data, 1, 7) AS mes,
                   SUM(quantidade * preco_centavos) AS faturamento_centavos
            FROM recorte GROUP BY mes ORDER BY mes
        """)
        def ranking(tipo):
            return consultar("""
                SELECT item, SUM(quantidade) AS unidades
                FROM recorte WHERE tipo = ?
                GROUP BY item ORDER BY unidades DESC, item ASC LIMIT 10
            """, (tipo,))

        produtos, servicos = ranking("Produto"), ranking("Serviço")
        detalhes = consultar("""
            SELECT id_venda, data, tipo, categoria, item, quantidade,
                   preco_centavos, quantidade * preco_centavos AS subtotal_centavos
            FROM recorte ORDER BY data DESC, id_venda, item
        """)
    mensal["faturamento"] = mensal.pop("faturamento_centavos") / 100
    sazonal = mensal.assign(mes_numero=mensal["mes"].str[-2:]).groupby(
        "mes_numero", as_index=False
    ).agg(media_faturamento=("faturamento", "mean"), meses_observados=("faturamento", "size"))
    detalhes["preco_unitario"] = detalhes.pop("preco_centavos") / 100
    detalhes["subtotal"] = detalhes.pop("subtotal_centavos") / 100
    return {
        "faturamento": valor / 100,
        "vendas": total_vendas,
        "unidades": int(totais["unidades"]),
        "ticket_medio": valor / (100 * total_vendas) if total_vendas else 0.0,
        "mensal": mensal,
        "sazonal": sazonal,
        "produtos": produtos,
        "servicos": servicos,
        "detalhes": detalhes,
    }
