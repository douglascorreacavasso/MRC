# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_17

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 138.4 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.93 × calculos.csv › desvio de 0 linha(s) antes · z = 51.0
- calculos.csv › baixas_1a30 ≈ -0.87 × calculos.csv › soma de 0 linha(s) antes · z = 47.6
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.68 × calculos.csv › desvio de 0 linha(s) antes · z = 37.3
- calculos.csv › ultima_dezena ≈ +0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.8
- calculos.csv › maior_salto ≈ +0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.7
- calculos.csv › consecutivos ≈ -0.65 × calculos.csv › menor_salto de 0 linha(s) antes · z = 35.6
- calculos.csv › primeira_dezena ≈ -0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.9
- calculos.csv › ultima_dezena ≈ +0.62 × calculos.csv › soma de 0 linha(s) antes · z = 34.1
- calculos.csv › soma_digitos ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.7
- calculos.csv › primeira_dezena ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.6

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +8.702 +2.193·[calculos.csv › desvio] -0.072·[(calculos.csv › desvio − média)²] +0.043·[calculos.csv › maior_salto × calculos.csv › menor_salto] · R² na prova 0.882
- calculos.csv › desvio = +1.931 +0.287·[calculos.csv › amplitude] +0.023·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.882
- calculos.csv › primeira_dezena = -19.955 +0.316·[calculos.csv › amplitude] +0.278·[calculos.csv › soma] -0.004·[calculos.csv › soma × calculos.csv › amplitude] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.866
- calculos.csv › ultima_dezena = -19.955 -0.004·[calculos.csv › soma × calculos.csv › amplitude] +1.316·[calculos.csv › amplitude] +0.278·[calculos.csv › soma] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.868
- calculos.csv › soma = +50.146 +0.887·[calculos.csv › baixas_1a30] +0.004·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.638·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] +0.298·[calculos.csv › soma_digitos] -0.515·[calculos.csv › ultima_dezena × calculos.csv › baixas_1a30] +3.287·[calculos.csv › ultima_dezena] · R² na prova 0.906
- calculos.csv › maior_salto = -0.879 +0.677·[calculos.csv › desvio] -0.082·[calculos.csv › desvio × calculos.csv › menor_salto] +0.248·[calculos.csv › amplitude] +0.033·[calculos.csv › desvio × calculos.csv › moldura] · R² na prova 0.560
- calculos.csv › fibonacci = +1.225 -0.007·[calculos.csv › soma] +0.008·[calculos.csv › desvio × calculos.csv › moldura] -0.024·[calculos.csv › pares × calculos.csv › mult3] +0.000·[(calculos.csv › soma − média)²] +0.053·[calculos.csv › desvio] -0.023·[calculos.csv › pares × calculos.csv › moldura] · R² na prova 0.326
- calculos.csv › moldura = +2.650 +0.078·[calculos.csv › desvio] +0.000·[(calculos.csv › soma − média)²] -0.124·[calculos.csv › soma_digitos] +0.008·[calculos.csv › soma] +0.007·[(calculos.csv › desvio − média)²] +0.004·[calculos.csv › desvio × calculos.csv › soma_digitos] · R² na prova 0.576

## Variáveis fantasma (hipóteses)
- calculos.csv › maior_salto: soma +0.63 quando linha % 3 ∈ {0}

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › ultima_dezena muda -19.19 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (190 linhas, z -34.1; cada uma sozinha z ≤ 7.5)
- calculos.csv › amplitude muda -17.45 quando calculos.csv › desvio baixo (t-0) E calculos.csv › maior_salto baixo (t-0) (406 linhas, z -33.3; cada uma sozinha z ≤ 15.9)
- calculos.csv › ultima_dezena muda -18.82 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (186 linhas, z -33.3; cada uma sozinha z ≤ 8.3)
- calculos.csv › primeira_dezena muda +18.61 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (172 linhas, z 32.2; cada uma sozinha z ≤ 9.3)
- calculos.csv › desvio muda -6.55 quando calculos.csv › amplitude baixo (t-0) E calculos.csv › maior_salto baixo (t-0) (389 linhas, z -32.1; cada uma sozinha z ≤ 15.4)

## Sorteios