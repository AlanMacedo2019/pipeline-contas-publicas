import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from liquidez import SQL


def test_liquidez_financeira_e_conferencia():
    con = duckdb.connect()
    con.execute("CREATE TABLE silver_dca (exercicio INT, uf VARCHAR, cod_conta VARCHAR, valor DOUBLE)")
    for conta, valor in [("1.1", 30), ("1.1F", 20), ("1.1P", 10), ("2.1", 10), ("2.1F", 5), ("2.1P", 5)]:
        cod = "P" + conta[:3] + ".0.0.0.00.00" + conta[3:]
        con.execute("INSERT INTO silver_dca VALUES (2025, 'DF', ?, ?)", [cod, valor])
    con.execute(SQL)
    assert con.execute("SELECT liquidez_total, liquidez_financeira, detalhe_confere "
                       "FROM gold_liquidez").fetchone() == (3.0, 4.0, True)
