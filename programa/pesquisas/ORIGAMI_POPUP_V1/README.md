# ORIGAMI Pop-up: triagem de cola no MRC

O extrator lê os modelos de js/popup180.js do ORIGAMI em c6d26d7. O estudo executa padroes_auto._regras1 do MRC 545dfece usando o resultado de soltas() como rótulo, sem passar o rótulo como atributo. Inclui 66 modelos de catálogo e 264 experiências de ancoragem sobre 33 peças filhas em 23 modelos. Cada peça inclui a posição original e sete variantes de deslocamento proporcional à altura do pai. Não trate variantes próximas como observações independentes.

O treino escolhe a regra, e sete IDs inteiros ficam separados para a reserva. Resultado na reserva: 72/96 contra 60/96 da classe majoritária, acurácia balanceada 80% contra 50%; 36 VP, 36 VN, 0 FP e 24 FN. A regra é uma triagem, não substitui a verificação geométrica; nenhum peso neural foi atualizado. Os dois modelos originais com cola insuficiente, x_dois_v e x_torre, caíram no treino. Portanto, não se mediu a capacidade de reconhecer defeitos originais em modelos inéditos na reserva, e a confirmação é limitada às variantes geradas.

A varredura de cruzamentos 15°, 45°, 90°, 135° e 165° é discreta. Não prova ausência de cruzamentos entre posições, contato com espessura nem validação física.

## Repetir a partir das raízes locais

Confira o checkout do ORIGAMI no commit c6d26d7df8c22c0488c831f4afeea99caf8f5c5a. Execute na raiz do MRC (Node.js, Python com NumPy e SciPy):

    node programa/pesquisas/ORIGAMI_POPUP_V1/extrair.cjs ../ORIGAMI > /tmp/origami-experiencias.json
    python programa/pesquisas/ORIGAMI_POPUP_V1/estudo.py programa/ferramentas/padroes_auto.py < /tmp/origami-experiencias.json

A primeira etapa foi executada com o módulo original fixado e a segunda com o código MRC sem mudanças. Os JSONs registram os dados e resultados, não dados pessoais. O estudo não altera a instalação, a pesquisa Mega nem o grafo de produção.
