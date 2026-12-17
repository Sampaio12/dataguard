# Matriz de Testes — DataGuard 1.0.0

Ambiente: Python 3.12.3, Linux, somente biblioteca padrão.
Comando: `python3 -m unittest discover -s tests` → **39 testes, 39 PASSOU, 0 FALHOU/PENDENTE/BLOQUEADO**.
Evidência: saída do unittest nesta execução (Ran 39 tests — OK) e demonstrações de CLI abaixo.

| ID | Descrição | Esperado | Procedimento | Obtido | Status |
|----|-----------|----------|--------------|--------|--------|
| T-01 | Tipo int válido | aceita "42" | check_type unitário | aceito | PASSOU |
| T-02 | int rejeita float | rejeita "4.2" | check_type unitário | rejeitado | PASSOU |
| T-03 | Tipo float | aceita "4.2" | check_type unitário | aceito | PASSOU |
| T-04 | bool yes/no/maybe | yes=True, no=False, maybe inválido | check_type unitário | conforme | PASSOU |
| T-05 | Data válida/inválida | 2026-01-31 ok; mês 13 falha | check_type unitário | conforme | PASSOU |
| T-06 | E-mail válido/inválido | a@b.co ok; "nope" falha | check_type unitário | conforme | PASSOU |
| T-07 | URL https ok; ftp/sem esquema falha | conforme regra | check_type unitário | conforme | PASSOU |
| T-08 | Dataset bom passa | passed=True, score 100 | validate_rows | passed, 100 | PASSOU |
| T-09 | Duplicado em coluna unique | código duplicate_value | validate_rows | detectado | PASSOU |
| T-10 | Nulo em coluna não-nullable | código null_value | validate_rows | detectado | PASSOU |
| T-11 | Erro de tipo | código type_error | validate_rows | detectado | PASSOU |
| T-12 | Acima do máximo | código above_max | validate_rows (age=999) | detectado | PASSOU |
| T-13 | Valor fora da lista allowed | código not_allowed | validate_rows | detectado | PASSOU |
| T-14 | Coluna obrigatória ausente | código missing_column | validate_rows | detectado | PASSOU |
| T-15 | Coluna extra | warning extra_column, dataset ainda passa | validate_rows | warning, passed | PASSOU |
| T-16 | Linha duplicada inteira | warning duplicate_row | validate_rows | detectado | PASSOU |
| T-17 | unique_together duplicado | código duplicate_key | validate_rows | detectado | PASSOU |
| T-18 | min_rows não atingido | código too_few_rows | validate_rows | detectado | PASSOU |
| T-19 | Regex + min_length | pattern_mismatch e too_short | validate_rows | ambos | PASSOU |
| T-20 | Estatísticas numéricas | min=30, mean=35 em age | validate_rows | conforme | PASSOU |
| T-21 | Carga CSV/JSONL/JSON array | colunas e linhas corretas | load_dataset em tmp | conforme | PASSOU |
| T-22 | Arquivo inexistente | LoadError | load_dataset | LoadError | PASSOU |
| T-23 | JSON malformado | LoadError | load_dataset | LoadError | PASSOU |
| T-24 | Schema inválido (tipo, vazio, min>max, coluna duplicada) | ValueError | Schema/ColumnRule | ValueError em todos | PASSOU |
| T-25 | Inferência de schema | int/float/email inferidos | infer_schema | conforme | PASSOU |
| T-26 | Escape XSS no HTML | `<script>` vira `&lt;script&gt;` | to_html | escapado | PASSOU |
| T-27 | Relatório JSON válido | passed e rows_checked corretos | to_json + json.loads | conforme | PASSOU |
| T-28 | CLI validate exit codes | bom=0, ruim=1, arquivo ausente=2 | main() | 0/1/2 | PASSOU |
| T-29 | CLI inspect/sample-schema/--version/sem comando | inspect grava schema; sample=0; version=0; vazio=2 | main() | conforme | PASSOU |
| T-30 | Arquivos de exemplo de ponta a ponta | customers.csv passa; customers-bad.csv falha com 5 erros | validate_dataset | conforme | PASSOU |

## Evidências de CLI (execução real, 17/12/2026)

- `validate customers.csv` → Score 100.0/100, PASS, exit 0.
- `validate customers-bad.csv` → 5 erros (duplicate_value, null_value, type_error, above_max, not_allowed), Score 90.0/100, FAIL, exit 1 — imagem em `docs/demo-output.png`.
- `examples/demo.py` executa os dois cenários sem erro.
- Defeito encontrado e corrigido nesta entrega: primeira linha do relatório de texto não interpolava `rows_checked`/`columns_checked` (string sem prefixo f) — corrigido e retestado (T-08/T-30 cobrem a saída).

## Auditoria independente (17/12/2026) — FAIL inicial → corrigido e retestado

Auditor externo reprovou a primeira versão com 2 defeitos High e 3 Medium, todos corrigidos com testes de regressão novos (T-31 a T-39, classe TestAuditRegressions):
- HIGH-1 regex inválida no schema derrubava a CLI com traceback → agora ValueError limpo, exit 2 (verificado na CLI).
- HIGH-2 tipos numéricos do schema não eram validados (`min:"x"`, `min_rows:"5"`) → validação de tipos/rangos em Schema/ColumnRule.
- MEDIUM-3 chaves top-level desconhecidas, `unique_together` malformado e flags não-booleanas → rejeitados; dataset vazio gera warning `empty_dataset`.
- MEDIUM-4 `NaN`/`inf` aceitos como float e JSON inválido no relatório → floats não-finitos rejeitados, estatísticas ignoram não-finitos, JSON emitido com `allow_nan=False`; `1_000` rejeitado como int.
- MEDIUM-5 `allowed` quebrado para bool vindo de CSV → comparação normalizada pelo valor convertido.
- MEDIUM-6 CSV com campos a mais/a menos ou cabeçalho duplicado perdia dados em silêncio → LoadError explícito.
- LOW-7/8 documentados/corrigidos: `pattern` usa busca regex (ancore com `^...$` para match completo); `inspect` não infere mais `unique` a partir da amostra.
