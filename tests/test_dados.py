from pathlib import Path

import pytest

from datapet.analysis import analisar
from datapet.cleaning import csv_para_download, limpar_csv

CAB = "id_venda,data,tipo,categoria,item,quantidade,preco_unitario\n"

@pytest.fixture
def base():
    return (CAB + "1,2024-07-01,Produto,Alimentação,Ração,2,20.00\n"
            "1,2024-07-01,Serviço,Higiene,Banho,1,50.50\n"
            "2,2024-12-01,Produto,Alimentação,Petisco,1,9.50\n"
            "3,2025-07-01,Produto,Alimentação,Ração,1,10.00\n").encode()


def test_fluxo_completo(base):
    dados, erros = limpar_csv(base)
    assert erros.empty
    rel = analisar(dados, "2024-01-01", "2025-12-31")
    assert rel["faturamento"] == 110
    assert rel["vendas"] == 3
    assert rel["ticket_medio"] == pytest.approx(110 / 3)
    assert rel["unidades"] == 5
    assert list(rel["mensal"]["faturamento"]) == [90.5, 9.5, 10]
    assert rel["sazonal"].iloc[0].to_dict() == {
        "mes_numero": "07", "media_faturamento": 50.25, "meses_observados": 2,
    }
    assert rel["produtos"].iloc[0].to_dict() == {"item": "Ração", "unidades": 3}
    assert rel["servicos"].iloc[0].to_dict() == {"item": "Banho", "unidades": 1}


def test_recorte_usa_receita_apenas_dos_itens(base):
    dados, _ = limpar_csv(base)
    rel = analisar(dados, "2024-07-01", "2024-07-01", ["Higiene"])
    assert rel["vendas"] == 1
    assert rel["faturamento"] == rel["ticket_medio"] == 50.5
    assert rel["produtos"].empty


def test_filtro_sem_registros_e_entrada_parametrizada(base):
    dados, _ = limpar_csv(base)
    rel = analisar(dados, "2024-01-01", "2025-12-31", ["Categoria' demonstrativa"])
    assert rel["vendas"] == rel["ticket_medio"] == 0
    assert rel["detalhes"].empty


def test_linhas_invalidas_e_diferenca_de_data():
    dados, erros = limpar_csv((CAB +
        "1,2024-07-01,Produto,Alimentação,Ração,2,20\n"
        "1,2024-07-02,Produto,Alimentação,Ração,2,20\n"
        "2,2024-02-30,Serviço,Higiene,Banho,1,25\n"
        "3,2024-02-01,Serviço,Higiene,,1,25\n"
        "4,2024-02-01,Serviço,Higiene,Banho,-1,25\n"
        "5,2024-02-01,Serviço,Higiene,Banho,1,25.001\n"
        "6,2024-02-01,Serviço,Higiene,Banho,1\n"
        "7,2024-02-01,Serviço,Higiene,Banho,1,10\n").encode())
    assert dados["id_venda"].tolist() == ["7"]
    assert erros["linha"].tolist() == list(range(2, 9))
    assert "datas diferentes" in erros.iloc[0]["motivo"]


def test_csv_semicolon_bom_e_preco_localizado():
    cab = CAB.replace(",", ";")
    dados, erros = limpar_csv((cab + "X;2024-03-01;servico;teste;tosa;1;10,50\n").encode("utf-8-sig"))
    assert erros.empty
    assert dados.iloc[0]["preco_centavos"] == 1050
    assert dados.iloc[0]["tipo"] == "Serviço"


@pytest.mark.parametrize("conteudo", [b"", b"\xef\xbb\xbf", b"\xff", b"id,formato,faltando", b"x;" * (3 * 1024**2)])
def test_rejeita_arquivos_invalidos(conteudo):
    with pytest.raises(ValueError):
        limpar_csv(conteudo)


def test_export_neutraliza_formula_de_planilha():
    dados, erros = limpar_csv((CAB + "ID,2024-03-01,Produto,Teste,=X,1,4\n").encode())
    assert erros.empty
    rel = analisar(dados, "2024-01-01", "2024-12-31")
    conteudo = csv_para_download(rel["detalhes"]).decode("utf-8-sig")
    assert "'=X" in conteudo
    assert ";4,0" in conteudo


def test_exemplo_distribuicao_realmente_ficticia():
    dados, erros = limpar_csv(Path("data/vendas_simuladas.csv").read_bytes())
    assert erros.empty
    assert dados["id_venda"].str.startswith("DEMO-").all()
    rel = analisar(dados, "2024-01-01", "2025-12-31")
    assert (rel["vendas"], rel["faturamento"], len(rel["mensal"])) == (582, 78169.50, 24)
