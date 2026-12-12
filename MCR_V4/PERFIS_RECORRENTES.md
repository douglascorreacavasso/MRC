# Perfis recorrentes no MRC

Estratégia proposta por Douglas Corrêa Cavasso para qualquer projeto com observações ordenadas.

1. Quando uma regra global não explica a série, separe observações por perfis reconhecíveis com os dados disponíveis naquele momento. Registre períodos, microperíodos e eventos, e use episódios contíguos para separar ocorrências.
2. Use um primeiro acerto para registrar a hipótese fórmula × perfil. Na próxima ocorrência independente do perfil, compare a mesma fórmula com uma referência. Registre ganhos e perdas, inclusive as recorrências em que a fórmula falha.
3. Quando surgir um perfil misto, estime sua distância aos perfis conhecidos antes do alvo. Compare o resultado da mistura ponderada com cada componente e com a referência. Use casos posteriores para julgar a generalização.

`perfis_recorrentes.auditar_recorrencia` recebe perfis ordenados e dois placares binários alinhados e resume descoberta, recorrências, ganhos e perdas. `combinar_perfis` recebe notas compatíveis e distâncias. Cada projeto define como gerar perfis, notas e alvos.

A bancada Mega usa concordância entre grupos na primeira leva e distribuição de ausências na segunda. Prêmio, acúmulo, calendário, astronomia e proxies populacionais são hipóteses de atributos quando disponíveis antes do evento. Mudança no comportamento de apostas e mudança no resultado do sorteio são alvos distintos. A associação com um perfil, por si só, não estabelece causa física.

O executor local inicia a terceira leva de 5 milhões após as duas anteriores. O catálogo cruza cinco formas de pesar perfis e dez intensidades com os demais parâmetros da família de ausência. Resultados são gravados em SQLite em lotes. A primeira leva ainda depende das receitas e fontes em falta.
