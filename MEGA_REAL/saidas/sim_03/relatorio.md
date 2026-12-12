# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_03

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 138.8 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.92 × calculos.csv › desvio de 0 linha(s) antes · z = 50.8
- calculos.csv › baixas_1a30 ≈ -0.86 × calculos.csv › soma de 0 linha(s) antes · z = 47.6
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.68 × calculos.csv › desvio de 0 linha(s) antes · z = 37.6
- calculos.csv › consecutivos ≈ -0.65 × calculos.csv › menor_salto de 0 linha(s) antes · z = 36.0
- calculos.csv › maior_salto ≈ +0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.4
- calculos.csv › ultima_dezena ≈ +0.64 × calculos.csv › soma de 0 linha(s) antes · z = 35.0
- calculos.csv › primeira_dezena ≈ -0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.6
- calculos.csv › primeira_dezena ≈ +0.63 × calculos.csv › soma de 0 linha(s) antes · z = 34.6
- calculos.csv › ultima_dezena ≈ +0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.6
- calculos.csv › soma_digitos ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.4

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +9.131 +2.127·[calculos.csv › desvio] -0.072·[(calculos.csv › desvio − média)²] +0.035·[calculos.csv › maior_salto × calculos.csv › menor_salto] +0.000·[calculos.csv › soma × calculos.csv › maior_salto] · R² na prova 0.883
- calculos.csv › desvio = +2.717 +0.269·[calculos.csv › amplitude] +0.023·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] +0.172·[calculos.csv › fibonacci] -0.001·[(calculos.csv › amplitude − média)²] · R² na prova 0.895
- calculos.csv › primeira_dezena = -21.622 +0.281·[calculos.csv › soma] -0.005·[calculos.csv › soma × calculos.csv › amplitude] +0.352·[calculos.csv › amplitude] -0.051·[calculos.csv › desvio × calculos.csv › fibonacci] +0.340·[(calculos.csv › fibonacci − média)²] · R² na prova 0.861
- calculos.csv › ultima_dezena = -21.622 -0.005·[calculos.csv › soma × calculos.csv › amplitude] +0.281·[calculos.csv › soma] +1.352·[calculos.csv › amplitude] -0.051·[calculos.csv › desvio × calculos.csv › fibonacci] +0.340·[(calculos.csv › fibonacci − média)²] · R² na prova 0.866
- calculos.csv › soma = +166.031 -7.285·[calculos.csv › baixas_1a30] +0.036·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.541·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -0.413·[calculos.csv › soma_digitos × calculos.csv › baixas_1a30] -1.062·[calculos.csv › primos × calculos.csv › fibonacci] -0.027·[(calculos.csv › soma_digitos − média)²] · R² na prova 0.890
- calculos.csv › maior_salto = -2.561 +0.965·[calculos.csv › desvio] -1.456·[calculos.csv › menor_salto] +0.000·[(calculos.csv › soma − média)²] +0.212·[calculos.csv › amplitude] · R² na prova 0.559
- calculos.csv › fibonacci = +1.409 -0.007·[calculos.csv › soma] +0.003·[calculos.csv › moldura × calculos.csv › amplitude] -0.025·[calculos.csv › pares × calculos.csv › moldura] +0.000·[(calculos.csv › soma − média)²] +0.001·[calculos.csv › desvio × calculos.csv › amplitude] · R² na prova 0.245
- calculos.csv › moldura = +4.591 +0.003·[calculos.csv › desvio × calculos.csv › amplitude] +0.000·[(calculos.csv › soma − média)²] +0.001·[calculos.csv › amplitude × calculos.csv › soma_digitos] +0.001·[calculos.csv › soma × calculos.csv › desvio] -0.090·[calculos.csv › soma_digitos] -0.073·[calculos.csv › amplitude] · R² na prova 0.560

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › ultima_dezena muda -18.73 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (195 linhas, z -33.7; cada uma sozinha z ≤ 9.3)
- calculos.csv › primeira_dezena muda +18.94 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (186 linhas, z 33.6; cada uma sozinha z ≤ 10.2)
- calculos.csv › primeira_dezena muda +18.46 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (189 linhas, z 32.9; cada uma sozinha z ≤ 10.5)
- calculos.csv › amplitude muda -17.44 quando calculos.csv › desvio baixo (t-0) E calculos.csv › maior_salto baixo (t-0) (388 linhas, z -32.8; cada uma sozinha z ≤ 16.3)
- calculos.csv › ultima_dezena muda -18.22 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (193 linhas, z -32.6; cada uma sozinha z ≤ 10.1)

## Sorteios