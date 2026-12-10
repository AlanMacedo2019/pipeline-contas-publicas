# A liquidez dos estados muda conforme a conta
Pipeline de dados contábeis públicos (DCA/Siconfi) das 27 UFs.

```mermaid
flowchart LR
  A[API Siconfi] --> B[Bronze JSONL] --> C[Silver DuckDB] --> D[Gold: indicadores] --> E[CSV e gráfico]
  C --> Q[Testes de qualidade]
  D --> Q
```

## Decisões
- DuckDB: o volume cabe em uma máquina; Spark seria custo sem benefício.
- Ingestão idempotente, com retry, paginação e limite de requisições.
- Erro estrutural quebra o pipeline; divergência contábil vira achado.

## Como rodar (Windows)
`.\run.ps1 -Amostra` (3 UFs) ou `.\run.ps1` (completo).

Para atualizar dados já baixados: `python src/ingest.py --force`.

## Limitações
Dados declarados pelos próprios entes e sujeitos a retificação. Projeto pessoal, sem vínculo institucional.
## Resultado
![Liquidez total x financeira](docs/total_x_financeira.png)

## Critério de materialidade
Uma UF entra no comparativo quando Financeiro + Permanente difere do total em até 0,1%.
O critério foi definido depois da análise dos dados de 2025: SP (diferença abaixo de 0,01%) entra
e AC (cerca de 6% do passivo circulante) fica fora. A causa das diferenças não foi apurada.
