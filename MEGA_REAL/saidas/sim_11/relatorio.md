# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_11

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 138.5 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.93 × calculos.csv › desvio de 0 linha(s) antes · z = 51.1
- calculos.csv › baixas_1a30 ≈ -0.86 × calculos.csv › soma de 0 linha(s) antes · z = 47.6
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.71 × calculos.csv › desvio de 0 linha(s) antes · z = 38.9
- calculos.csv › primeira_dezena ≈ -0.66 × calculos.csv › amplitude de 0 linha(s) antes · z = 36.5
- calculos.csv › consecutivos ≈ -0.66 × calculos.csv › menor_salto de 0 linha(s) antes · z = 36.2
- calculos.csv › maior_salto ≈ +0.66 × calculos.csv › amplitude de 0 linha(s) antes · z = 36.2
- calculos.csv › ultima_dezena ≈ +0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.2
- calculos.csv › primeira_dezena ≈ +0.62 × calculos.csv › soma de 0 linha(s) antes · z = 34.3
- calculos.csv › primeira_dezena ≈ -0.62 × calculos.csv › desvio de 0 linha(s) antes · z = 34.2
- calculos.csv › soma_digitos ≈ +0.62 × calculos.csv › soma de 0 linha(s) antes · z = 34.0

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +8.976 +2.172·[calculos.csv › desvio] -0.068·[(calculos.csv › desvio − média)²] +0.041·[calculos.csv › maior_salto × calculos.csv › menor_salto] · R² na prova 0.900
- calculos.csv › desvio = +1.826 +0.289·[calculos.csv › amplitude] +0.025·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.907
- calculos.csv › primeira_dezena = -22.834 +0.373·[calculos.csv › amplitude] +0.289·[calculos.csv › soma] -0.005·[calculos.csv › soma × calculos.csv › amplitude] -0.003·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.874
- calculos.csv › ultima_dezena = -22.703 -0.005·[calculos.csv › soma × calculos.csv › amplitude] +0.289·[calculos.csv › soma] +1.351·[calculos.csv › amplitude] · R² na prova 0.870
- calculos.csv › maior_salto = -3.648 +1.206·[calculos.csv › desvio] -0.085·[calculos.csv › desvio × calculos.csv › menor_salto] +0.000·[(calculos.csv › soma − média)²] +0.152·[calculos.csv › amplitude] · R² na prova 0.606
- calculos.csv › soma = +166.421 -10.433·[calculos.csv › baixas_1a30] +0.031·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.367·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -0.260·[calculos.csv › soma_digitos × calculos.csv › baixas_1a30] -0.874·[calculos.csv › fibonacci × calculos.csv › baixas_1a30] +0.009·[calculos.csv › primeira_dezena × calculos.csv › ultima_dezena] · R² na prova 0.891
- calculos.csv › fibonacci = +1.371 -0.008·[calculos.csv › soma] +0.002·[calculos.csv › desvio × calculos.csv › moldura] -0.029·[calculos.csv › pares × calculos.csv › mult3] +0.000·[(calculos.csv › soma − média)²] +0.062·[calculos.csv › desvio] · R² na prova 0.305
- calculos.csv › moldura = +2.760 +0.065·[calculos.csv › desvio] +0.000·[(calculos.csv › soma − média)²] -0.129·[calculos.csv › soma_digitos] +0.009·[calculos.csv › soma] +0.006·[(calculos.csv › desvio − média)²] +0.004·[calculos.csv › desvio × calculos.csv › soma_digitos] · R² na prova 0.621

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › primeira_dezena muda +18.84 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (199 linhas, z 33.9; cada uma sozinha z ≤ 8.3)
- calculos.csv › primeira_dezena muda +19.00 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (192 linhas, z 33.8; cada uma sozinha z ≤ 8.7)
- calculos.csv › amplitude muda -17.96 quando calculos.csv › desvio baixo (t-0) E calculos.csv › maior_salto baixo (t-0) (407 linhas, z -33.6; cada uma sozinha z ≤ 15.6)
- calculos.csv › desvio muda -6.76 quando calculos.csv › amplitude baixo (t-0) E calculos.csv › maior_salto baixo (t-0) (393 linhas, z -32.1; cada uma sozinha z ≤ 14.8)
- calculos.csv › primeira_dezena muda +18.03 quando calculos.csv › desvio baixo (t-0) E calculos.csv › baixas_1a30 baixo (t-0) (194 linhas, z 32.1; cada uma sozinha z ≤ 8.6)

## Sorteios