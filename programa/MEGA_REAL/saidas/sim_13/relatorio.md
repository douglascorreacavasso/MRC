# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_13

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 139.4 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.93 × calculos.csv › desvio de 0 linha(s) antes · z = 51.0
- calculos.csv › baixas_1a30 ≈ -0.86 × calculos.csv › soma de 0 linha(s) antes · z = 47.6
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.69 × calculos.csv › desvio de 0 linha(s) antes · z = 37.8
- calculos.csv › consecutivos ≈ -0.65 × calculos.csv › menor_salto de 0 linha(s) antes · z = 35.9
- calculos.csv › ultima_dezena ≈ +0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.8
- calculos.csv › maior_salto ≈ +0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.7
- calculos.csv › primeira_dezena ≈ -0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.1
- calculos.csv › ultima_dezena ≈ +0.62 × calculos.csv › soma de 0 linha(s) antes · z = 33.9
- calculos.csv › primeira_dezena ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.8
- calculos.csv › ultima_dezena ≈ +0.60 × calculos.csv › desvio de 0 linha(s) antes · z = 33.3

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +9.059 +2.163·[calculos.csv › desvio] -0.072·[(calculos.csv › desvio − média)²] +0.036·[calculos.csv › maior_salto × calculos.csv › menor_salto] +0.003·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.887
- calculos.csv › desvio = +1.930 +0.288·[calculos.csv › amplitude] +0.023·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.889
- calculos.csv › primeira_dezena = -22.086 +0.367·[calculos.csv › amplitude] +0.283·[calculos.csv › soma] -0.005·[calculos.csv › soma × calculos.csv › amplitude] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.876
- calculos.csv › ultima_dezena = -22.086 -0.005·[calculos.csv › soma × calculos.csv › amplitude] +1.367·[calculos.csv › amplitude] +0.283·[calculos.csv › soma] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.879
- calculos.csv › maior_salto = -1.784 +1.018·[calculos.csv › desvio] -1.428·[calculos.csv › menor_salto] +0.000·[(calculos.csv › soma − média)²] +0.175·[calculos.csv › amplitude] · R² na prova 0.596
- calculos.csv › soma = +58.988 -0.515·[calculos.csv › baixas_1a30] +0.006·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.614·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] +0.327·[calculos.csv › soma_digitos] -0.484·[calculos.csv › ultima_dezena × calculos.csv › baixas_1a30] +3.041·[calculos.csv › ultima_dezena] · R² na prova 0.912
- calculos.csv › moldura = +2.925 +0.002·[calculos.csv › desvio × calculos.csv › amplitude] +0.000·[(calculos.csv › soma − média)²] -0.001·[calculos.csv › amplitude × calculos.csv › soma_digitos] +0.001·[calculos.csv › soma × calculos.csv › desvio] -0.071·[calculos.csv › soma_digitos] +0.002·[calculos.csv › desvio × calculos.csv › soma_digitos] · R² na prova 0.600
- calculos.csv › fibonacci = +1.565 -0.007·[calculos.csv › soma] +0.004·[calculos.csv › moldura × calculos.csv › amplitude] -0.035·[calculos.csv › pares × calculos.csv › moldura] +0.000·[(calculos.csv › soma − média)²] +0.001·[calculos.csv › desvio × calculos.csv › amplitude] · R² na prova 0.255

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › ultima_dezena muda -18.93 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (180 linhas, z -33.3; cada uma sozinha z ≤ 8.7)
- calculos.csv › primeira_dezena muda +18.66 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (174 linhas, z 32.8; cada uma sozinha z ≤ 8.2)
- calculos.csv › ultima_dezena muda -18.55 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (176 linhas, z -32.2; cada uma sozinha z ≤ 9.6)
- calculos.csv › primeira_dezena muda +18.37 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (166 linhas, z 31.6; cada uma sozinha z ≤ 9.4)
- calculos.csv › premio_6 muda +38595226.93 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › ganhadores_4 alto (t-0) (252 linhas, z 31.1; cada uma sozinha z ≤ 11.0)

## Sorteios
- 'soma ≥ 218 E 1 ímpares' em t (52 casos) → 36 em t+7: 35% contra 9% (z 6.2)