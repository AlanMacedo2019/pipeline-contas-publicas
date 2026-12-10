"""Gera o gráfico para o post (1080x1350)."""
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

con = duckdb.connect("data/portfolio.duckdb", read_only=True)
year = con.execute("SELECT max(exercicio) FROM gold_indicadores").fetchone()[0]
rows = con.execute("""SELECT uf, liquidez_corrente FROM gold_indicadores
    WHERE exercicio = ? AND liquidez_corrente IS NOT NULL ORDER BY 2""", [year]).fetchall()
ufs, values = zip(*rows)
fig, ax = plt.subplots(figsize=(7.2, 9), dpi=150)
ax.barh(ufs, values, color=["#d1495b" if v < 1 else "#2e6f95" for v in values])
ax.axvline(1, color="#555", linestyle="--", linewidth=1)
ax.set_title(f"Liquidez corrente por UF ({year})\nFonte: Siconfi / Tesouro Nacional", loc="left")
ax.spines[["top", "right"]].set_visible(False)
Path("docs").mkdir(exist_ok=True)
fig.tight_layout()
fig.savefig("docs/liquidez.png")
print("docs/liquidez.png")