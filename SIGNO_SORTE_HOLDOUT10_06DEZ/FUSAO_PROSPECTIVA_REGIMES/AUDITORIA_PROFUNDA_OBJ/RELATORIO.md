# Auditoria profunda do OBJ — 07/12/2026

## Descoberta principal

A versão do motor contínuo foi sobrescrita entre 11:17 e 11:24 de 07/12. Por isso, o relatório anterior do holdout não é integralmente reproduzível com o arquivo atual: ele dizia 6/6 no concurso 3093; a reconstrução com a versão usada para prever 3096 produz 5/6. A previsão congelada do 3096 não mudou e seu hash continua `06AE8F755A35EA28AD0EBDAA48509380A98EC535FDAA47D88DFCAB0AEAC794EF`.

## Varredura de 600 concursos

Faixa comum: 2496–3095. Os 589 concursos anteriores ao holdout são auditoria retrospectiva da versão atual, não previsões walk-forward.

- Astral20: média 2,031, contra 2,000 esperados para um grupo aleatório de 20; lift +0,031; z 0,67.
- Contínuo20: média 2,141; lift +0,141; z 3,10. O valor é retrospectivo e precisa de confirmação futura.
- União: tamanho médio 33,77; média 3,479 contra 3,377 esperados pelo tamanho; lift +0,101; z 2,12.
- União: 25 fechamentos contra 15,78 esperados pelo tamanho; cauda 0,0178 antes de corrigir busca múltipla e seleção do modelo.
- Interseção: tamanho médio 6,23; média 0,693 contra 0,623; lift +0,070; z 2,39.
- Exclusivo astral: lift −0,040. Exclusivo contínuo: lift +0,071.

Nos dez concursos 3085–3094 reconstruídos com a versão atual, a união fez média 3,3 em 33,9 números, abaixo dos 3,39 esperados somente pelo tamanho. A interseção também não confirmou enriquecimento. Logo, o sinal retrospectivo não pode ser promovido.

## Estabilidade temporal

O lift da união por blocos de 100 foi aproximadamente `0,00; −0,02; +0,14; +0,02; +0,22; +0,26`. A concentração no fim pode ser regime recente, mas também é compatível com seleção retrospectiva e janela móvel. A distinção exige snapshots walk-forward.

## Correção aplicada

O ciclo contínuo agora grava em `SNAPSHOTS_IMUTAVEIS` o JSON completo de cada rodada, identificado pelo concurso previsto e SHA-256, antes de qualquer sobrescrita. O histórico passa a registrar caminho e hash. Isso preservará pesos, finalistas, base e grupos para reproduzir cada prova futura.

## Próximo critério

O concurso 3096 permanece a primeira prova congelada da fusão atual. Nenhuma regra nova desta auditoria altera seus grupos. Depois dele, repetir em pelo menos três concursos futuros de regimes diferentes e comparar sempre com conjuntos aleatórios do mesmo tamanho.
