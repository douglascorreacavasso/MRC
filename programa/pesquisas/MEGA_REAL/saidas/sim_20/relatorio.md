# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_20

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 139.0 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.93 × calculos.csv › desvio de 0 linha(s) antes · z = 51.1
- calculos.csv › baixas_1a30 ≈ -0.87 × calculos.csv › soma de 0 linha(s) antes · z = 47.9
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.67 × calculos.csv › desvio de 0 linha(s) antes · z = 37.0
- calculos.csv › consecutivos ≈ -0.66 × calculos.csv › menor_salto de 0 linha(s) antes · z = 36.6
- calculos.csv › primeira_dezena ≈ -0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.7
- calculos.csv › maior_salto ≈ +0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.5
- calculos.csv › ultima_dezena ≈ +0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.3
- calculos.csv › ultima_dezena ≈ +0.62 × calculos.csv › soma de 0 linha(s) antes · z = 34.0
- calculos.csv › soma_digitos ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.8
- calculos.csv › primeira_dezena ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.4

## Fórmulas (treino → prova)
- calculos.csv › amplitude = -9.879 +3.306·[calculos.csv › desvio] -0.007·[(calculos.csv › desvio − média)²] +0.034·[calculos.csv › maior_salto × calculos.csv › menor_salto] +1.047·[calculos.csv › maior_salto] -0.063·[calculos.csv › desvio × calculos.csv › maior_salto] +0.011·[(calculos.csv › maior_salto − média)²] · R² na prova 0.900
- calculos.csv › desvio = +2.395 +0.275·[calculos.csv › amplitude] +0.026·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] -0.002·[(calculos.csv › maior_salto − média)²] +0.048·[calculos.csv › fibonacci × calculos.csv › moldura] · R² na prova 0.884
- calculos.csv › primeira_dezena = -20.892 +0.339·[calculos.csv › amplitude] +0.281·[calculos.csv › soma] -0.005·[calculos.csv › soma × calculos.csv › amplitude] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.865
- calculos.csv › ultima_dezena = -20.650 -0.004·[calculos.csv › soma × calculos.csv › amplitude] +1.313·[calculos.csv › amplitude] +0.281·[calculos.csv › soma] · R² na prova 0.855
- calculos.csv › soma = +164.766 -7.861·[calculos.csv › baixas_1a30] +0.037·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.508·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -0.394·[calculos.csv › soma_digitos × calculos.csv › baixas_1a30] -1.100·[calculos.csv › primos × calculos.csv › fibonacci] -0.019·[(calculos.csv › soma_digitos − média)²] · R² na prova 0.897
- calculos.csv › maior_salto = -1.142 +0.730·[calculos.csv › desvio] -1.346·[calculos.csv › menor_salto] +0.261·[calculos.csv › amplitude] +1.253·[(calculos.csv › consecutivos − média)²] · R² na prova 0.565
- calculos.csv › moldura = +2.337 +0.103·[calculos.csv › desvio] +0.000·[(calculos.csv › soma − média)²] -0.116·[calculos.csv › soma_digitos] +0.008·[calculos.csv › soma] +0.007·[(calculos.csv › desvio − média)²] +0.003·[calculos.csv › desvio × calculos.csv › soma_digitos] · R² na prova 0.597
- calculos.csv › fibonacci = +1.478 -0.007·[calculos.csv › soma] +0.009·[calculos.csv › desvio × calculos.csv › moldura] -0.027·[calculos.csv › pares × calculos.csv › moldura] +0.000·[(calculos.csv › soma − média)²] +0.001·[calculos.csv › desvio × calculos.csv › amplitude] · R² na prova 0.252

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › primeira_dezena muda +18.42 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (175 linhas, z 32.2; cada uma sozinha z ≤ 8.8)
- calculos.csv › ultima_dezena muda -18.80 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (165 linhas, z -32.1; cada uma sozinha z ≤ 9.8)
- calculos.csv › ultima_dezena muda -18.59 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (167 linhas, z -31.8; cada uma sozinha z ≤ 9.8)
- calculos.csv › premio_6 muda +38595226.93 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › ganhadores_4 alto (t-0) (252 linhas, z 31.1; cada uma sozinha z ≤ 11.0)
- calculos.csv › primeira_dezena muda +17.66 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (175 linhas, z 31.0; cada uma sozinha z ≤ 9.6)

## Sorteios