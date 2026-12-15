# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_14

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 139.3 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.92 × calculos.csv › desvio de 0 linha(s) antes · z = 50.8
- calculos.csv › baixas_1a30 ≈ -0.86 × calculos.csv › soma de 0 linha(s) antes · z = 47.5
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.68 × calculos.csv › desvio de 0 linha(s) antes · z = 37.6
- calculos.csv › consecutivos ≈ -0.65 × calculos.csv › menor_salto de 0 linha(s) antes · z = 36.0
- calculos.csv › ultima_dezena ≈ +0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.5
- calculos.csv › primeira_dezena ≈ -0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.3
- calculos.csv › maior_salto ≈ +0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.9
- calculos.csv › ultima_dezena ≈ +0.63 × calculos.csv › soma de 0 linha(s) antes · z = 34.5
- calculos.csv › primeira_dezena ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.8
- calculos.csv › ultima_dezena ≈ +0.60 × calculos.csv › desvio de 0 linha(s) antes · z = 32.9

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +9.638 +2.140·[calculos.csv › desvio] -0.074·[(calculos.csv › desvio − média)²] +0.037·[calculos.csv › maior_salto × calculos.csv › menor_salto] · R² na prova 0.886
- calculos.csv › desvio = +1.990 +0.285·[calculos.csv › amplitude] +0.024·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.891
- calculos.csv › primeira_dezena = -21.404 +0.344·[calculos.csv › amplitude] +0.282·[calculos.csv › soma] -0.005·[calculos.csv › soma × calculos.csv › amplitude] -0.011·[calculos.csv › fibonacci × calculos.csv › amplitude] · R² na prova 0.868
- calculos.csv › ultima_dezena = -21.404 -0.005·[calculos.csv › soma × calculos.csv › amplitude] +0.282·[calculos.csv › soma] +1.344·[calculos.csv › amplitude] -0.011·[calculos.csv › fibonacci × calculos.csv › amplitude] · R² na prova 0.862
- calculos.csv › soma = +75.506 +0.307·[calculos.csv › baixas_1a30] +0.014·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.612·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -0.075·[calculos.csv › soma_digitos × calculos.csv › baixas_1a30] +2.620·[calculos.csv › ultima_dezena] -0.436·[calculos.csv › ultima_dezena × calculos.csv › baixas_1a30] · R² na prova 0.897
- calculos.csv › maior_salto = -1.575 +0.946·[calculos.csv › desvio] -1.362·[calculos.csv › menor_salto] +1.362·[(calculos.csv › consecutivos − média)²] +0.195·[calculos.csv › amplitude] · R² na prova 0.558
- calculos.csv › moldura = +0.210 +0.240·[calculos.csv › desvio] +0.000·[(calculos.csv › soma − média)²] -0.074·[calculos.csv › soma_digitos] +0.009·[calculos.csv › soma] +0.007·[(calculos.csv › desvio − média)²] · R² na prova 0.612
- calculos.csv › fibonacci = +1.759 -0.007·[calculos.csv › soma] +0.002·[calculos.csv › moldura × calculos.csv › amplitude] -0.099·[calculos.csv › pares] +0.000·[(calculos.csv › soma − média)²] +0.001·[calculos.csv › desvio × calculos.csv › amplitude] · R² na prova 0.296

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › primeira_dezena muda +18.01 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (189 linhas, z 33.1; cada uma sozinha z ≤ 9.1)
- calculos.csv › ultima_dezena muda -18.50 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (180 linhas, z -32.9; cada uma sozinha z ≤ 9.6)
- calculos.csv › primeira_dezena muda +17.96 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (180 linhas, z 32.3; cada uma sozinha z ≤ 10.1)
- calculos.csv › ultima_dezena muda -17.92 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (179 linhas, z -31.8; cada uma sozinha z ≤ 10.4)
- calculos.csv › premio_6 muda +38595226.93 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › ganhadores_4 alto (t-0) (252 linhas, z 31.1; cada uma sozinha z ≤ 11.0)

## Sorteios