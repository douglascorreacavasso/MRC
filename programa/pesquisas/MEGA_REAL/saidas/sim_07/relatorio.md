# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_07

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 139.1 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.92 × calculos.csv › desvio de 0 linha(s) antes · z = 50.9
- calculos.csv › baixas_1a30 ≈ -0.87 × calculos.csv › soma de 0 linha(s) antes · z = 47.6
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.69 × calculos.csv › desvio de 0 linha(s) antes · z = 37.9
- calculos.csv › consecutivos ≈ -0.66 × calculos.csv › menor_salto de 0 linha(s) antes · z = 36.4
- calculos.csv › maior_salto ≈ +0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.8
- calculos.csv › primeira_dezena ≈ -0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.5
- calculos.csv › ultima_dezena ≈ +0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.9
- calculos.csv › primeira_dezena ≈ +0.63 × calculos.csv › soma de 0 linha(s) antes · z = 34.8
- calculos.csv › primeira_dezena ≈ -0.61 × calculos.csv › desvio de 0 linha(s) antes · z = 33.4
- calculos.csv › ultima_dezena ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.4

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +9.201 +2.164·[calculos.csv › desvio] -0.069·[(calculos.csv › desvio − média)²] +0.039·[calculos.csv › maior_salto × calculos.csv › menor_salto] · R² na prova 0.882
- calculos.csv › primeira_dezena = -22.951 +0.378·[calculos.csv › amplitude] +0.287·[calculos.csv › soma] -0.005·[calculos.csv › soma × calculos.csv › amplitude] -0.031·[calculos.csv › desvio × calculos.csv › fibonacci] · R² na prova 0.873
- calculos.csv › desvio = +2.016 +0.286·[calculos.csv › amplitude] +0.024·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.886
- calculos.csv › ultima_dezena = -22.951 -0.005·[calculos.csv › soma × calculos.csv › amplitude] +1.378·[calculos.csv › amplitude] +0.287·[calculos.csv › soma] -0.031·[calculos.csv › desvio × calculos.csv › fibonacci] · R² na prova 0.867
- calculos.csv › soma = +220.298 -25.061·[calculos.csv › baixas_1a30] +0.039·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.575·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -1.490·[calculos.csv › soma_digitos] +1.898·[(calculos.csv › baixas_1a30 − média)²] -1.189·[calculos.csv › primos × calculos.csv › fibonacci] · R² na prova 0.902
- calculos.csv › fibonacci = +2.086 -0.008·[calculos.csv › soma] +0.016·[calculos.csv › desvio × calculos.csv › moldura] -0.029·[calculos.csv › pares × calculos.csv › mult3] -0.036·[calculos.csv › pares × calculos.csv › moldura] +0.000·[(calculos.csv › soma − média)²] -0.030·[calculos.csv › primos × calculos.csv › moldura] · R² na prova 0.293
- calculos.csv › maior_salto = +0.432 +0.881·[calculos.csv › desvio] -1.302·[calculos.csv › menor_salto] +0.178·[calculos.csv › amplitude] · R² na prova 0.560
- calculos.csv › moldura = +2.444 +0.002·[calculos.csv › desvio × calculos.csv › amplitude] +0.000·[(calculos.csv › soma − média)²] -0.000·[calculos.csv › amplitude × calculos.csv › soma_digitos] +0.001·[calculos.csv › soma × calculos.csv › desvio] -0.061·[calculos.csv › soma_digitos] +0.007·[(calculos.csv › desvio − média)²] · R² na prova 0.606

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › ultima_dezena muda -18.91 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (169 linhas, z -32.8; cada uma sozinha z ≤ 8.6)
- calculos.csv › amplitude muda -17.07 quando calculos.csv › desvio baixo (t-0) E calculos.csv › maior_salto baixo (t-0) (394 linhas, z -32.5; cada uma sozinha z ≤ 15.4)
- calculos.csv › primeira_dezena muda +18.75 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (172 linhas, z 32.3; cada uma sozinha z ≤ 9.4)
- calculos.csv › ultima_dezena muda -18.52 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (169 linhas, z -32.1; cada uma sozinha z ≤ 9.0)
- calculos.csv › primeira_dezena muda +18.16 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (172 linhas, z 31.4; cada uma sozinha z ≤ 9.9)

## Sorteios