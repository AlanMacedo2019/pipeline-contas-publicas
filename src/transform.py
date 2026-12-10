"""Silver e Gold em DuckDB, com testes de qualidade e exportação."""
import sys
from pathlib import Path

import duckdb

SILVER = r"""
CREATE OR REPLACE TABLE silver_dca AS
SELECT exercicio, uf, cod_ibge, populacao, anexo, coluna, cod_conta,
       regexp_extract(cod_conta, '^P?([0-9]\.[0-9]\.[0-9]\.[0-9]\.[0-9]\.[0-9]{2}\.[0-9]{2})$', 1) AS conta_num,
       conta, valor, ingested_at
FROM read_json('__SRC__', format='newline_delimited', columns={
    exercicio:'INTEGER', uf:'VARCHAR', cod_ibge:'INTEGER', populacao:'BIGINT',
    anexo:'VARCHAR', coluna:'VARCHAR', cod_conta:'VARCHAR', conta:'VARCHAR',
    valor:'DOUBLE', ingested_at:'VARCHAR'})
"""

GOLD = """
CREATE OR REPLACE TABLE gold_indicadores AS
WITH base AS (
  SELECT exercicio, uf, max(populacao) AS populacao,
    max(valor) FILTER (conta_num='1.0.0.0.0.00.00') AS ativo,
    max(valor) FILTER (conta_num='2.0.0.0.0.00.00') AS passivo_pl,
    max(valor) FILTER (conta_num='1.1.0.0.0.00.00') AS ativo_circ,
    max(valor) FILTER (conta_num='2.1.0.0.0.00.00') AS passivo_circ,
    max(valor) FILTER (conta_num='3.0.0.0.0.00.00') AS vpd,
    max(valor) FILTER (conta_num='4.0.0.0.0.00.00') AS vpa
  FROM silver_dca GROUP BY exercicio, uf)
SELECT *, ativo - passivo_pl AS diferenca_balanco,
       ativo_circ / nullif(passivo_circ, 0) AS liquidez_corrente,
       (vpa - vpd) / nullif(populacao, 0) AS resultado_per_capita
FROM base
"""

# severidade 'erro' quebra o pipeline; 'achado' é resultado a investigar
CHECKS = {
    ("erro", "conta_duplicada"): """SELECT count(*) FROM (SELECT 1 FROM silver_dca
        WHERE conta_num <> '' GROUP BY exercicio, uf, anexo, coluna, conta_num
        HAVING count(*) > 1)""",
    ("erro", "total_ausente"): """SELECT count(*) FROM gold_indicadores
        WHERE ativo IS NULL OR passivo_pl IS NULL""",
    ("erro", "resultado_ausente"): """SELECT count(*) FROM gold_indicadores
        WHERE vpa IS NULL OR vpd IS NULL""",
    ("achado", "balanco_nao_fecha"): """SELECT count(*) FROM gold_indicadores
        WHERE abs(diferenca_balanco) > 1""",
}


def run(src="data/bronze/*.jsonl", db="data/portfolio.duckdb", out="data/gold"):
    Path(out).mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(db)
    con.execute(SILVER.replace('__SRC__', src))
    con.execute(GOLD)
    results = [(sev, name, con.execute(sql).fetchone()[0]) for (sev, name), sql in CHECKS.items()]
    con.execute("CREATE OR REPLACE TABLE quality (severidade VARCHAR, teste VARCHAR, ocorrencias BIGINT)")
    con.executemany("INSERT INTO quality VALUES (?, ?, ?)", results)
    for table in ("gold_indicadores", "quality"):
        con.execute(f"COPY {table} TO '{out}/{table}.csv' (HEADER)")
    con.close()
    return results


if __name__ == "__main__":
    results = run()
    for r in results:
        print(*r)
    sys.exit(1 if any(s == "erro" and n for s, _, n in results) else 0)