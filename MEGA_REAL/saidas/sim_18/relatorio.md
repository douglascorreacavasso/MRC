# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_18

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 137.5 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.92 × calculos.csv › desvio de 0 linha(s) antes · z = 50.7
- calculos.csv › baixas_1a30 ≈ -0.86 × calculos.csv › soma de 0 linha(s) antes · z = 47.5
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.68 × calculos.csv › desvio de 0 linha(s) antes · z = 37.6
- calculos.csv › primeira_dezena ≈ -0.66 × calculos.csv › amplitude de 0 linha(s) antes · z = 36.3
- calculos.csv › consecutivos ≈ -0.64 × calculos.csv › menor_salto de 0 linha(s) antes · z = 35.5
- calculos.csv › maior_salto ≈ +0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.9
- calculos.csv › ultima_dezena ≈ +0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.8
- calculos.csv › primeira_dezena ≈ -0.61 × calculos.csv › desvio de 0 linha(s) antes · z = 33.4
- calculos.csv › soma_digitos ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.3
- calculos.csv › primeira_dezena ≈ +0.60 × calculos.csv › soma de 0 linha(s) antes · z = 33.2

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +10.000 +2.090·[calculos.csv › desvio] -0.081·[(calculos.csv › desvio − média)²] +0.042·[calculos.csv › maior_salto × calculos.csv › menor_salto] +0.021·[calculos.csv › fibonacci × calculos.csv › maior_salto] · R² na prova 0.882
- calculos.csv › desvio = +2.191 +0.282·[calculos.csv › amplitude] +0.023·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.894
- calculos.csv › primeira_dezena = -22.149 +0.365·[calculos.csv › amplitude] +0.286·[calculos.csv › soma] -0.005·[calculos.csv › soma × calculos.csv › amplitude] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.874
- calculos.csv › ultima_dezena = -21.875 -0.005·[calculos.csv › soma × calculos.csv › amplitude] +1.339·[calculos.csv › amplitude] +0.286·[calculos.csv › soma] · R² na prova 0.860
- calculos.csv › soma = +217.277 -24.661·[calculos.csv › baixas_1a30] +0.040·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.529·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -1.455·[calculos.csv › soma_digitos] +1.645·[(calculos.csv › baixas_1a30 − média)²] -1.138·[calculos.csv › primos × calculos.csv › fibonacci] · R² na prova 0.897
- calculos.csv › maior_salto = -0.782 +0.908·[calculos.csv › desvio] -1.617·[calculos.csv › menor_salto] +0.218·[calculos.csv › amplitude] · R² na prova 0.553
- calculos.csv › moldura = +2.284 +0.002·[calculos.csv › desvio × calculos.csv › amplitude] +0.000·[(calculos.csv › soma − média)²] -0.001·[calculos.csv › amplitude × calculos.csv › soma_digitos] +0.001·[calculos.csv › soma × calculos.csv › desvio] -0.044·[calculos.csv › soma_digitos] · R² na prova 0.579
- calculos.csv › fibonacci = +1.953 -0.007·[calculos.csv › soma] +0.010·[calculos.csv › desvio × calculos.csv › moldura] -0.038·[calculos.csv › pares × calculos.csv › mult3] · R² na prova 0.226

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › primeira_dezena muda +18.51 quando calculos.csv › amplitude baixo (t-0) E calculos.csv › soma alto (t-0) (190 linhas, z 33.8; cada uma sozinha z ≤ 7.0)
- calculos.csv › ultima_dezena muda -17.81 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (190 linhas, z -33.3; cada uma sozinha z ≤ 8.1)
- calculos.csv › primeira_dezena muda +18.27 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (184 linhas, z 32.9; cada uma sozinha z ≤ 7.3)
- calculos.csv › ultima_dezena muda -17.47 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (185 linhas, z -32.4; cada uma sozinha z ≤ 9.0)
- calculos.csv › primeira_dezena muda +17.68 quando calculos.csv › amplitude baixo (t-0) E calculos.csv › baixas_1a30 baixo (t-0) (174 linhas, z 31.1; cada uma sozinha z ≤ 9.5)

## Sorteios