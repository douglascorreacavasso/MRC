# MCR — inventário, ampliação e fábrica de 100 mil receitas

## Resultado

- Passo 1: **2708** itens existentes inventariados diretamente do código e das tabelas.
- Passo 2: **401** métodos adicionais acrescentados ao catálogo.
- Passo 3: **100.000** receitas causais únicas materializadas.
- Espaço combinatório disponível: **74.880.000.000**.

## Contrato

Cada receita usa dados até t−1. Nenhuma é declarada vencedora por ter sido criada. A promoção exige linha de base, teste cego temporal, correção por múltiplos testes e três resultados prospectivos.

## Arquivos

- `PASSO_1_CATALOGO_EXISTENTE.csv`: lista auditável do que já existia.
- `PASSO_2_CATALOGO_AMPLIADO.csv`: lista anterior + métodos acrescentados.
- `RECEITAS_100MIL.jsonl`: uma receita completa por linha.
- `receitas_100mil.sqlite`: consulta paginada, índices e execução futura.
- `RESUMO.json`: contagens e prova de unicidade.
