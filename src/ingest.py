"""Bronze: extrai a DCA (Siconfi/Tesouro Nacional) e grava o dado bruto em JSONL."""
import argparse
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

URL = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca"
UFS = [11, 12, 13, 14, 15, 16, 17, 21, 22, 23, 24, 25, 26, 27, 28, 29,
       31, 32, 33, 35, 41, 42, 43, 50, 51, 52, 53]
ANEXOS = ["DCA-Anexo I-AB", "DCA-Anexo I-HI"]
BRONZE = Path("data/bronze")
log = logging.getLogger("ingest")


def get_page(session, params, tries=5):
    for attempt in range(1, tries + 1):
        time.sleep(1.1)  # respeita o limite de uso da API
        try:
            r = session.get(URL, params=params, timeout=60)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as exc:
            if attempt == tries:
                raise
            log.warning("tentativa %s falhou: %s", attempt, exc)
            time.sleep(3 * attempt)


def fetch(session, year, ente, anexo):
    items, offset = [], 0
    while True:
        page = get_page(session, {"an_exercicio": year, "id_ente": ente,
                                  "no_anexo": anexo, "offset": offset})
        items += page.get("items", [])
        if not page.get("hasMore") or not page.get("items"):
            return items
        offset += len(page["items"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs="+", type=int, default=[2023, 2024, 2025])
    ap.add_argument("--ufs", nargs="+", type=int, default=UFS)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    BRONZE.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    for year in args.years:
        for ente in args.ufs:
            for anexo in ANEXOS:
                path = BRONZE / f"dca_{year}_{ente}_{anexo.split()[-1]}.jsonl"
                if path.exists() and not args.force:
                    continue  # idempotente: retoma de onde parou
                items = fetch(session, year, ente, anexo)
                if not items:
                    log.warning("sem dados: %s ente=%s %s", year, ente, anexo)
                    continue
                now = datetime.now(timezone.utc).isoformat()
                tmp = path.with_suffix(".tmp")
                with tmp.open("w", encoding="utf-8") as f:
                    for item in items:
                        f.write(json.dumps({**item, "ingested_at": now}, ensure_ascii=False) + "\n")
                tmp.replace(path)
                log.info("%s: %s linhas", path.name, len(items))


if __name__ == "__main__":
    main()