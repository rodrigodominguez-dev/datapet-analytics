"""Validação do CSV e normalização para o modelo armazenado no SQLite."""
import csv
from datetime import date
from decimal import Decimal, InvalidOperation
from io import StringIO

import pandas as pd

COLUNAS = ["id_venda", "data", "tipo", "categoria", "item", "quantidade", "preco_unitario"]
NORMALIZADAS = COLUNAS[:-1] + ["preco_centavos"]
MAX_BYTES = 5 * 1024 * 1024
MAX_LINHAS = 50_000
MAX_QUANTIDADE = 10_000
MAX_PRECO = Decimal("1000000")


def _ler_tabela(conteudo: bytes) -> pd.DataFrame:
    if not conteudo or len(conteudo) > MAX_BYTES:
        raise ValueError("Envie um CSV não vazio de até 5 MB.")
    try:
        texto = conteudo.decode("utf-8-sig")
    except UnicodeDecodeError as erro:
        raise ValueError("Salve o CSV na codificação UTF-8 e tente novamente.") from erro
    delimitador = ";" if ";" in texto.partition("\n")[0] else ","
    try:
        leitor = csv.reader(StringIO(texto), delimiter=delimitador, strict=True)
        cabecalho = [coluna.strip() for coluna in next(leitor, [])]
        if sorted(cabecalho) != sorted(COLUNAS):
            raise ValueError("Cabeçalho inválido. Use exatamente: " + ", ".join(COLUNAS))
        registros = []
        for campos in leitor:
            if not campos or all(not valor.strip() for valor in campos):
                continue
            registros.append(
                [leitor.line_num, *campos] if len(campos) == len(cabecalho)
                else [leitor.line_num, *[""] * len(cabecalho)]
            )
            if len(registros) > MAX_LINHAS:
                raise ValueError(f"O CSV deve ter até {MAX_LINHAS:,} linhas de dados.")
    except csv.Error as erro:
        raise ValueError("Estrutura do CSV inválida. Confira delimitadores e aspas.") from erro
    return pd.DataFrame(registros, columns=["linha", *cabecalho])


def _normalizar(registro: dict) -> dict:
    dados = {campo: str(registro[campo]).strip() for campo in COLUNAS}
    if not all(dados.values()):
        raise ValueError("Campo obrigatório vazio ou número incorreto de colunas.")
    if any(len(dados[campo]) > 120 or any(ord(c) < 32 for c in dados[campo])
           for campo in ("id_venda", "categoria", "item")):
        raise ValueError("Identificador, categoria e item devem ter texto simples de até 120 caracteres.")
    try:
        dia = date.fromisoformat(dados["data"])
        if dados["data"] != dia.isoformat() or not 1900 <= dia.year <= 2100:
            raise ValueError()
    except ValueError as erro:
        raise ValueError("Data inválida. Use AAAA-MM-DD entre 1900 e 2100.") from erro
    tipo = {"produto": "Produto", "servico": "Serviço", "serviço": "Serviço"}.get(
        dados["tipo"].casefold()
    )
    if not tipo:
        raise ValueError("Tipo inválido. Use Produto ou Serviço.")
    quantidade = dados["quantidade"]
    if not quantidade.isascii() or not quantidade.isdecimal() or len(quantidade) > 5:
        raise ValueError("Quantidade deve ser um número inteiro positivo de até 10.000.")
    quantidade = int(quantidade)
    if not 1 <= quantidade <= MAX_QUANTIDADE:
        raise ValueError("Quantidade deve ser um número inteiro positivo de até 10.000.")
    preco = dados["preco_unitario"].replace(",", ".")
    partes = preco.split(".")
    if (len(partes) > 2 or len(preco) > 10 or any(
        not p.isascii() or not p.isdecimal() for p in partes
    ) or (len(partes) == 2 and len(partes[1]) > 2)):
        raise ValueError("Preço deve ser um decimal não negativo, com até duas casas.")
    try:
        valor = Decimal(preco)
        if not 0 <= valor <= MAX_PRECO:
            raise ValueError()
    except (InvalidOperation, ValueError) as erro:
        raise ValueError("Preço acima do limite de R$ 1.000.000 por unidade.") from erro
    return {
        "id_venda": dados["id_venda"], "data": dia.isoformat(), "tipo": tipo,
        "categoria": " ".join(dados["categoria"].split()).title(),
        "item": " ".join(dados["item"].split()), "quantidade": quantidade,
        "preco_centavos": int(valor * 100),
    }


def limpar_csv(conteudo: bytes) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Devolve linhas válidas e relatório (linha do arquivo + motivo).

    Linhas idênticas são preservadas: sem identificador de linha, duas compras
    idênticas no mesmo pedido podem ser intencionais. Uma venda em várias datas
    é descartada por inteiro entre as linhas normalizadas.
    """
    tabela = _ler_tabela(conteudo)
    validas, problemas = [], []
    for registro in tabela.to_dict("records"):
        try:
            validas.append({"linha": registro["linha"], **_normalizar(registro)})
        except ValueError as erro:
            problemas.append({"linha": registro["linha"], "motivo": str(erro)})
    if validas:
        validade = pd.DataFrame(validas)
        datas_por_venda = validade.groupby("id_venda")["data"].transform("nunique")
        for linha in validade.loc[datas_por_venda.gt(1), "linha"]:
            problemas.append({"linha": int(linha), "motivo": "ID de venda aparece em datas diferentes."})
        vendas = validade.loc[datas_por_venda.eq(1), NORMALIZADAS].reset_index(drop=True)
    else:
        vendas = pd.DataFrame(columns=NORMALIZADAS)
    erros = pd.DataFrame(sorted(problemas, key=lambda r: r["linha"]), columns=["linha", "motivo"])
    return vendas, erros


def csv_para_download(tabela: pd.DataFrame) -> bytes:
    """Neutraliza prefixos que planilhas podem interpretar como fórmulas."""
    def texto_seguro(valor):
        if isinstance(valor, str) and valor.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + valor
        return valor
    copia = tabela.copy()
    for coluna in copia.select_dtypes(include=["object", "string"]).columns:
        copia[coluna] = copia[coluna].map(texto_seguro)
    return copia.to_csv(index=False, sep=";", decimal=",", lineterminator="\n").encode("utf-8-sig")
