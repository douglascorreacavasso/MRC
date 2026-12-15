# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_09

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 138.6 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.92 × calculos.csv › desvio de 0 linha(s) antes · z = 50.7
- calculos.csv › baixas_1a30 ≈ -0.87 × calculos.csv › soma de 0 linha(s) antes · z = 47.7
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.70 × calculos.csv › desvio de 0 linha(s) antes · z = 38.5
- calculos.csv › primeira_dezena ≈ -0.66 × calculos.csv › amplitude de 0 linha(s) antes · z = 36.6
- calculos.csv › maior_salto ≈ +0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.9
- calculos.csv › consecutivos ≈ -0.65 × calculos.csv › menor_salto de 0 linha(s) antes · z = 35.6
- calculos.csv › ultima_dezena ≈ +0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.6
- calculos.csv › primeira_dezena ≈ +0.63 × calculos.csv › soma de 0 linha(s) antes · z = 34.4
- calculos.csv › primeira_dezena ≈ -0.61 × calculos.csv › desvio de 0 linha(s) antes · z = 33.7
- calculos.csv › ultima_dezena ≈ +0.60 × calculos.csv › soma de 0 linha(s) antes · z = 32.8

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +10.033 +2.103·[calculos.csv › desvio] -0.072·[(calculos.csv › desvio − média)²] +0.033·[calculos.csv › maior_salto × calculos.csv › menor_salto] +0.020·[calculos.csv › fibonacci × calculos.csv › maior_salto] · R² na prova 0.883
- calculos.csv › primeira_dezena = -17.764 +0.266·[calculos.csv › amplitude] +0.262·[calculos.csv › soma] -0.004·[calculos.csv › soma × calculos.csv › amplitude] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.863
- calculos.csv › desvio = +2.123 +0.284·[calculos.csv › amplitude] +0.024·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.883
- calculos.csv › ultima_dezena = -17.510 -0.004·[calculos.csv › soma × calculos.csv › amplitude] +1.243·[calculos.csv › amplitude] +0.262·[calculos.csv › soma] · R² na prova 0.847
- calculos.csv › soma = +81.452 -3.443·[calculos.csv › baixas_1a30] +0.009·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.011·[calculos.csv › primeira_dezena × calculos.csv › ultima_dezena] +2.616·[calculos.csv › ultima_dezena] +0.450·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -0.399·[calculos.csv › ultima_dezena × calculos.csv › baixas_1a30] · R² na prova 0.905
- calculos.csv › maior_salto = +1.372 +0.744·[calculos.csv › desvio] -1.370·[calculos.csv › menor_salto] +0.180·[calculos.csv › amplitude] +0.031·[calculos.csv › desvio × calculos.csv › moldura] · R² na prova 0.596
- calculos.csv › moldura = +4.253 +0.003·[calculos.csv › desvio × calculos.csv › amplitude] +0.000·[(calculos.csv › soma − média)²] +0.000·[calculos.csv › amplitude × calculos.csv › soma_digitos] +0.001·[calculos.csv › soma × calculos.csv › desvio] -0.082·[calculos.csv › soma_digitos] -0.057·[calculos.csv › amplitude] · R² na prova 0.582
- calculos.csv › fibonacci = +1.632 -0.006·[calculos.csv › soma] +0.015·[calculos.csv › desvio × calculos.csv › moldura] -0.041·[calculos.csv › pares × calculos.csv › moldura] +0.000·[(calculos.csv › soma − média)²] · R² na prova 0.205

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › primeira_dezena muda +18.13 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (196 linhas, z 33.4; cada uma sozinha z ≤ 8.0)
- calculos.csv › primeira_dezena muda +17.61 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (197 linhas, z 32.4; cada uma sozinha z ≤ 8.7)
- calculos.csv › ultima_dezena muda -17.91 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (169 linhas, z -32.2; cada uma sozinha z ≤ 8.7)
- calculos.csv › premio_6 muda +38595226.93 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › ganhadores_4 alto (t-0) (252 linhas, z 31.1; cada uma sozinha z ≤ 11.0)
- calculos.csv › premio_6 muda +39238370.48 quando calculos.csv › acumulou baixo (t-0) E calculos.csv › ganhadores_4 alto (t-0) (239 linhas, z 31.0; cada uma sozinha z ≤ 11.3)

## Sorteios