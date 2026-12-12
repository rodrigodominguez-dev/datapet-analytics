"""Regenera o CSV de exemplo com dados 100% fictícios e semente fixa."""
import csv
import random
from pathlib import Path

itens = [("Produto", "Alimentação", "Ração Cães 3 Kg", "68.90"),
         ("Produto", "Alimentação", "Petisco Biscoito", "16.90"),
         ("Produto", "Alimentação", "Sachê Gatos", "6.50"),
         ("Produto", "Acessórios", "Brinquedo Mordedor", "23.00"),
         ("Produto", "Acessórios", "Coleira Ajustável", "32.50"),
         ("Produto", "Higiene", "Tapete Higiênico", "42.90"),
         ("Serviço", "Banho E Tosa", "Banho Pequeno Porte", "55.00"),
         ("Serviço", "Banho E Tosa", "Tosa Completa", "76.00"),
         ("Serviço", "Banho E Tosa", "Corte De Unhas", "20.00")]

def main():
    sorteio = random.Random(27)
    destino = Path(__file__).with_name("vendas_simuladas.csv")
    identificador = 0
    with destino.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["id_venda", "data", "tipo", "categoria", "item", "quantidade", "preco_unitario"])
        for ano in (2024, 2025):
            for mes in range(1, 13):
                num_vendas = 18 + sorteio.randint(0, 8) + (12 if mes in (7, 12) else 0)
                for index in range(num_vendas):
                    identificador += 1
                    dia = f"{ano}-{mes:02d}-{1 + 27 * index // (num_vendas - 1):02d}"
                    for tipo, categoria, item, preco in sorteio.sample(itens, sorteio.randint(1, 3)):
                        unidades = sorteio.randint(1, 4) if tipo == "Produto" else 1
                        escritor.writerow([f"DEMO-{identificador:05d}", dia, tipo, categoria, item, unidades, preco])

if __name__ == "__main__":
    main()
