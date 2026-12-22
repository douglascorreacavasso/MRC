# MRC · bancada neural de auditoria histórica (candidata)
Não gera dezenas, sugestões, classificações de apostas ou previsões futuras.
Não usa o grafo/DB do usuário nem a fila em execução. O CSV e o código do MRC
não são redistribuídos. Arguments exclusivamente o CSV público pinado e a
fonte padroes_auto.py cujo SHA está em research.py. Dependência NumPy.
`OPENBLAS_NUM_THREADS=1 python -B -m unittest -v`; depois
`OPENBLAS_NUM_THREADS=1 python -B research.py PUBLIC_CSV PADROES_AUTO_PY`.

Três ablações predefinidas, avaliadas em três janelas internas walk-forward
(40–50%, 50–60%, 60–70% depois do aquecimento). Reserva temporal 75–100%
retrospectiva, não inédita prospectivamente. Não há ajuste pós-hoc no teste.
O grafo JSON liga hipótese, features estritamente precedentes, recibo de teste e
controle uniforme. BH do MRC sobre p brutos é exploratório; minT simulado
com 19 retreinos corrige apenas esta família de três, não buscas anteriores.
Checkpoint e rollback são exercitados em pasta descartável para controle
sintético com dependência injetada. Sem persistência de pesos históricos.
