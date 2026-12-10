import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from transform import run


def row(conta, valor):
    return {"exercicio": 2025, "uf": "DF", "cod_ibge": 53, "populacao": 100,
            "anexo": "x", "coluna": "31/12/2025", "cod_conta": "P" + conta,
            "conta": conta, "valor": valor, "ingested_at": "t"}


def test_detecta_balanco_que_nao_fecha(tmp_path):
    src = tmp_path / "a.jsonl"
    rows = [row("1.0.0.0.0.00.00", 100), row("2.0.0.0.0.00.00", 90)]
    src.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    result = run(src.as_posix(), str(tmp_path / "t.duckdb"), (tmp_path / "out").as_posix())
    assert ("achado", "balanco_nao_fecha", 1) in result
    assert ("erro", "total_ausente", 0) in result

def test_ignora_detalhe_financeiro_e_permanente(tmp_path):
    total = "1.1.0.0.0.00.00"
    rows = [row(total, 30),
            {**row(total, 20), "cod_conta": "P" + total + "F"},
            {**row(total, 10), "cod_conta": "P" + total + "P"}]
    src = tmp_path / "a.jsonl"
    src.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    result = run(src.as_posix(), str(tmp_path / "t.duckdb"), (tmp_path / "out").as_posix())
    assert ("erro", "conta_duplicada", 0) in result
