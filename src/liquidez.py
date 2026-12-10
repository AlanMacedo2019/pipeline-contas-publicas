"""Liquidez corrente total x financeira, com conferencia F + P = total."""
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

SQL = """
CREATE OR REPLACE TABLE gold_liquidez AS
WITH b AS (
  SELECT exercicio, uf,
    max(valor) FILTER (cod_conta='P1.1.0.0.0.00.00') AS a,
    max(valor) FILTER (cod_conta='P1.1.0.0.0.00.00F') AS af,
    max(valor) FILTER (cod_conta='P1.1.0.0.0.00.00P') AS ap,
    max(valor) FILTER (cod_conta='P2.1.0.0.0.00.00') AS p,
    max(valor) FILTER (cod_conta='P2.1.0.0.0.00.00F') AS pf,
    max(valor) FILTER (cod_conta='P2.1.0.0.0.00.00P') AS pp
  FROM silver_dca GROUP BY exercicio, uf)
SELECT exercicio, uf, a / nullif(p, 0) AS liquidez_total,
  af / nullif(pf, 0) AS liquidez_financeira,
  abs(coalesce(af,0) + coalesce(ap,0) - a) <= 0.001 * abs(a)
    AND abs(coalesce(pf,0) + coalesce(pp,0) - p) <= 0.001 * abs(p) AS detalhe_confere
FROM b
"""


def main(db="data/portfolio.duckdb", png="docs/total_x_financeira.png",
         csv="data/gold/gold_liquidez.csv"):
    con = duckdb.connect(db)
    con.execute(SQL)
    con.execute(f"COPY gold_liquidez TO '{csv}' (HEADER)")
    year = con.execute("SELECT max(exercicio) FROM gold_liquidez").fetchone()[0]
    rows = con.execute("""SELECT uf, liquidez_total, liquidez_financeira FROM gold_liquidez
        WHERE exercicio = ? AND detalhe_confere AND liquidez_total > 0
          AND liquidez_financeira > 0 ORDER BY 3""", [year]).fetchall()
    total = con.execute("SELECT count(*) FROM gold_liquidez WHERE exercicio = ?", [year]).fetchone()[0]
    con.close()
    print(f"{year}: {len(rows)} de {total} UFs no grafico")
    ufs, tot, fin = zip(*rows)
    fig, ax = plt.subplots(figsize=(7.2, 9), dpi=150)
    ax.hlines(ufs, tot, fin, color="#bbb")
    ax.scatter(tot, ufs, color="#2e6f95", label="Total", zorder=3)
    ax.scatter(fin, ufs, color="#e07a1f", label="Financeira", zorder=3)
    ax.set_xscale("log")
    ax.axvline(1, color="#555", linestyle="--", linewidth=1)
    ax.set_title(f"Liquidez corrente: total x financeira ({year}, escala log)\n"
                 f"{len(rows)} de {total} UFs. Fonte: Siconfi / Tesouro Nacional",
                 loc="left", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend()
    Path(png).parent.mkdir(exist_ok=True)
    fig.tight_layout()
    fig.savefig(png)
    print(png)


if __name__ == "__main__":
    main()
