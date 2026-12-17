# DataGuard (Português)

**Detecte dados ruins antes que eles quebrem seus relatórios, importações e pipelines.**

O DataGuard é uma ferramenta Python sem nenhuma dependência que valida conjuntos de dados
**CSV, JSON e JSON Lines** contra um schema JSON simples e diz exatamente o que está errado —
qual linha, qual coluna, qual regra — com nota de qualidade, estatísticas por coluna e
relatórios em texto, JSON ou HTML. Roda offline em qualquer Python 3.10+ e os códigos de
saída (`0` = passou, `1` = problemas nos dados, `2` = erro de uso/IO) encaixam direto no CI.

## Uso rápido

```bash
python3 -m dataguard inspect examples/customers.csv          # infere um schema dos dados
python3 -m dataguard validate examples/customers.csv --schema examples/schema.json
python3 -m dataguard validate examples/customers-bad.csv --schema examples/schema.json  # 5 erros, exit 1
python3 -m dataguard sample-schema                            # schema de exemplo
python3 examples/demo.py                                      # demonstração completa
python3 -m unittest discover -s tests                         # 39 testes
```

Verificações: colunas obrigatórias/ extras, nulos, tipos (int, float, bool, data, e-mail, URL),
faixas numéricas, tamanhos, regex, valores permitidos, duplicados (coluna única, linha inteira e
combinações `unique_together`) e estatísticas por coluna. Relatórios HTML escapam todo valor
vindo dos dados (proteção contra XSS). Detalhes completos no [README.md](README.md) e na
matriz de testes em [TESTES.md](TESTES.md).

Licença MIT — © 2026 Marcelo Sampaio.
