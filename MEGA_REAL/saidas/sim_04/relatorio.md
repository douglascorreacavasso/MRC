# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_04

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 138.4 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.92 × calculos.csv › desvio de 0 linha(s) antes · z = 50.9
- calculos.csv › baixas_1a30 ≈ -0.87 × calculos.csv › soma de 0 linha(s) antes · z = 48.0
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.68 × calculos.csv › desvio de 0 linha(s) antes · z = 37.5
- calculos.csv › primeira_dezena ≈ -0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.5
- calculos.csv › consecutivos ≈ -0.64 × calculos.csv › menor_salto de 0 linha(s) antes · z = 35.1
- calculos.csv › ultima_dezena ≈ +0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.8
- calculos.csv › maior_salto ≈ +0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.7
- calculos.csv › primeira_dezena ≈ +0.63 × calculos.csv › soma de 0 linha(s) antes · z = 34.6
- calculos.csv › soma_digitos ≈ +0.62 × calculos.csv › soma de 0 linha(s) antes · z = 34.0
- calculos.csv › ultima_dezena ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.4

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +9.762 +2.147·[calculos.csv › desvio] -0.080·[(calculos.csv › desvio − média)²] +0.038·[calculos.csv › maior_salto × calculos.csv › menor_salto] · R² na prova 0.879
- calculos.csv › desvio = +1.743 +0.291·[calculos.csv › amplitude] +0.023·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.889
- calculos.csv › primeira_dezena = -22.500 +0.374·[calculos.csv › amplitude] +0.287·[calculos.csv › soma] -0.005·[calculos.csv › soma × calculos.csv › amplitude] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.870
- calculos.csv › ultima_dezena = -22.242 -0.005·[calculos.csv › soma × calculos.csv › amplitude] +0.286·[calculos.csv › soma] +1.347·[calculos.csv › amplitude] · R² na prova 0.858
- calculos.csv › soma = +175.519 -12.843·[calculos.csv › baixas_1a30] +0.029·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.396·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -0.246·[calculos.csv › soma_digitos × calculos.csv › baixas_1a30] -1.116·[calculos.csv › primos × calculos.csv › fibonacci] +0.008·[calculos.csv › primeira_dezena × calculos.csv › ultima_dezena] · R² na prova 0.892
- calculos.csv › maior_salto = -4.624 +1.059·[calculos.csv › desvio] -0.083·[calculos.csv › desvio × calculos.csv › menor_salto] +0.000·[(calculos.csv › soma − média)²] +0.219·[calculos.csv › amplitude] +0.257·[(calculos.csv › moldura − média)²] · R² na prova 0.596
- calculos.csv › moldura = +1.773 +0.121·[calculos.csv › desvio] +0.000·[(calculos.csv › soma − média)²] -0.107·[calculos.csv › soma_digitos] +0.008·[calculos.csv › soma] +0.008·[(calculos.csv › desvio − média)²] +0.003·[calculos.csv › desvio × calculos.csv › soma_digitos] · R² na prova 0.574
- calculos.csv › baixas_1a30 = +7.802 -0.043·[calculos.csv › soma] +0.000·[calculos.csv › soma × calculos.csv › ultima_dezena] +0.116·[calculos.csv › primeira_dezena] -0.001·[(calculos.csv › primeira_dezena − média)²] +0.002·[(calculos.csv › ultima_dezena − média)²] -0.000·[calculos.csv › soma × calculos.csv › primeira_dezena] · R² na prova 0.798

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › primeira_dezena muda +19.04 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (204 linhas, z 35.0; cada uma sozinha z ≤ 8.1)
- calculos.csv › ultima_dezena muda -19.32 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (177 linhas, z -33.9; cada uma sozinha z ≤ 8.2)
- calculos.csv › primeira_dezena muda +19.07 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (190 linhas, z 33.8; cada uma sozinha z ≤ 9.7)
- calculos.csv › ultima_dezena muda -18.80 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (182 linhas, z -33.5; cada uma sozinha z ≤ 8.3)
- calculos.csv › primeira_dezena muda +18.40 quando calculos.csv › amplitude baixo (t-0) E calculos.csv › baixas_1a30 baixo (t-0) (180 linhas, z 32.0; cada uma sozinha z ≤ 9.6)

## Sorteios