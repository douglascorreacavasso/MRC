
## Conferência do cruzamento suspeito: ganhadores da sena × longitude de Marte (01/12)
Na varredura (resíduos de AR(2)) deu r = −0,18, z ≈ 9,9 em ganhadores_6(t) × mar_lon(t+1). Conferido com `conferir_marte.py`:
- Com Spearman (que não liga para cauda pesada), a correlação nos atrasos 0 a 12 fica entre −0,001 e +0,024; em Pearson, entre −0,02 e +0,04. Cortando ganhadores_6 no percentil 99 (3 ganhadores), +0,02. Nada perto de −0,18.
- Sem a parte lenta (média móvel de 101 concursos): −0,005. Deslocando Marte em círculo 2.000 vezes: p = 0,24.
- Houve ganhador da sena (0/1) contra seno e cosseno de Marte: −0,002 e −0,016.
- Conclusão: **artefato.** ganhadores_6 tem cauda pesada (máximo 52, 78% dos concursos com 0) e a longitude de Marte pula de 360 para 0; o resíduo de AR(2) amplificou isso. O mesmo vale para os outros pares "ganhadores × longitude" da lista com atraso; eles saem da lista de pistas.
