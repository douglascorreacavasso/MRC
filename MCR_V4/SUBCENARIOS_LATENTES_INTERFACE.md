# Motor de subcenários latentes

`motor_subcenarios_latentes.py` é uma técnica genérica do MRC.

Entrada:

- matriz numérica `casos × atributos`;
- uma ou mais máscaras booleanas `casos × alvos`;
- índices separados de treino, validação e teste;
- quantidade de ciclos e semente.

Saída: fórmulas sobreviventes do treino, ordenadas pela validação e medidas uma única vez no teste.

O motor não conhece Mega-Sena. Cada projeto cria um adaptador que transforma planilha, texto, imagem, áudio ou vídeo em matriz de atributos e define seus alvos. O adaptador atual é `ferramentas/mcr_megatreino_1milhao_subcenarios.py`.
