# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_01

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 143.7 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.93 × calculos.csv › desvio de 0 linha(s) antes · z = 51.0
- calculos.csv › baixas_1a30 ≈ -0.87 × calculos.csv › soma de 0 linha(s) antes · z = 47.7
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.70 × calculos.csv › desvio de 0 linha(s) antes · z = 38.8
- calculos.csv › maior_salto ≈ +0.66 × calculos.csv › amplitude de 0 linha(s) antes · z = 36.2
- calculos.csv › consecutivos ≈ -0.65 × calculos.csv › menor_salto de 0 linha(s) antes · z = 35.9
- calculos.csv › ultima_dezena ≈ +0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.8
- calculos.csv › primeira_dezena ≈ -0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.8
- calculos.csv › ultima_dezena ≈ +0.62 × calculos.csv › soma de 0 linha(s) antes · z = 34.2
- calculos.csv › soma_digitos ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.5
- calculos.csv › primeira_dezena ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.4

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +9.308 +2.173·[calculos.csv › desvio] -0.064·[(calculos.csv › desvio − média)²] +0.038·[calculos.csv › maior_salto × calculos.csv › menor_salto] -0.197·[(calculos.csv › moldura − média)²] · R² na prova 0.891
- calculos.csv › desvio = +2.431 +0.274·[calculos.csv › amplitude] +0.026·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] -0.001·[(calculos.csv › amplitude − média)²] · R² na prova 0.902
- calculos.csv › primeira_dezena = -20.604 +0.327·[calculos.csv › amplitude] +0.281·[calculos.csv › soma] -0.004·[calculos.csv › soma × calculos.csv › amplitude] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.884
- calculos.csv › ultima_dezena = -20.519 -0.004·[calculos.csv › soma × calculos.csv › amplitude] +1.304·[calculos.csv › amplitude] +0.282·[calculos.csv › soma] · R² na prova 0.872
- calculos.csv › soma = +212.866 -24.221·[calculos.csv › baixas_1a30] +0.040·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.552·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -1.435·[calculos.csv › soma_digitos] +1.617·[(calculos.csv › baixas_1a30 − média)²] -1.053·[calculos.csv › primos × calculos.csv › fibonacci] · R² na prova 0.911
- calculos.csv › maior_salto = +0.144 +0.988·[calculos.csv › desvio] -1.467·[calculos.csv › menor_salto] +0.160·[calculos.csv › amplitude] · R² na prova 0.603
- calculos.csv › moldura = +2.024 +0.110·[calculos.csv › desvio] +0.000·[(calculos.csv › soma − média)²] -0.110·[calculos.csv › soma_digitos] +0.008·[calculos.csv › soma] +0.007·[(calculos.csv › desvio − média)²] +0.003·[calculos.csv › desvio × calculos.csv › soma_digitos] · R² na prova 0.608
- calculos.csv › fibonacci = +1.540 -0.008·[calculos.csv › soma] +0.003·[calculos.csv › moldura × calculos.csv › amplitude] -0.032·[calculos.csv › pares × calculos.csv › moldura] +0.000·[(calculos.csv › soma − média)²] +0.001·[calculos.csv › desvio × calculos.csv › amplitude] · R² na prova 0.268

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › ultima_dezena muda -18.60 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (188 linhas, z -33.2; cada uma sozinha z ≤ 9.3)
- calculos.csv › ultima_dezena muda -18.26 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (188 linhas, z -32.6; cada uma sozinha z ≤ 9.7)
- calculos.csv › primeira_dezena muda +18.77 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (174 linhas, z 32.2; cada uma sozinha z ≤ 9.5)
- calculos.csv › primeira_dezena muda +18.31 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (172 linhas, z 31.2; cada uma sozinha z ≤ 10.3)
- calculos.csv › premio_6 muda +38595226.93 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › ganhadores_4 alto (t-0) (252 linhas, z 31.1; cada uma sozinha z ≤ 11.0)

## Sorteios