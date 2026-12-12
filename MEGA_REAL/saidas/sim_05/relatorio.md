# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_05

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 138.2 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.93 × calculos.csv › desvio de 0 linha(s) antes · z = 51.1
- calculos.csv › baixas_1a30 ≈ -0.87 × calculos.csv › soma de 0 linha(s) antes · z = 47.7
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.69 × calculos.csv › desvio de 0 linha(s) antes · z = 37.9
- calculos.csv › primeira_dezena ≈ -0.68 × calculos.csv › amplitude de 0 linha(s) antes · z = 37.2
- calculos.csv › consecutivos ≈ -0.66 × calculos.csv › menor_salto de 0 linha(s) antes · z = 36.3
- calculos.csv › maior_salto ≈ +0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.7
- calculos.csv › ultima_dezena ≈ +0.62 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.2
- calculos.csv › primeira_dezena ≈ +0.62 × calculos.csv › soma de 0 linha(s) antes · z = 34.1
- calculos.csv › primeira_dezena ≈ -0.62 × calculos.csv › desvio de 0 linha(s) antes · z = 34.0
- calculos.csv › soma_digitos ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.3

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +9.423 +2.162·[calculos.csv › desvio] -0.080·[(calculos.csv › desvio − média)²] +0.030·[calculos.csv › maior_salto × calculos.csv › menor_salto] +0.019·[calculos.csv › fibonacci × calculos.csv › maior_salto] · R² na prova 0.883
- calculos.csv › primeira_dezena = -20.327 +0.322·[calculos.csv › amplitude] +0.277·[calculos.csv › soma] -0.004·[calculos.csv › soma × calculos.csv › amplitude] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.880
- calculos.csv › desvio = +2.028 +0.285·[calculos.csv › amplitude] +0.024·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.885
- calculos.csv › ultima_dezena = -20.243 -0.004·[calculos.csv › soma × calculos.csv › amplitude] +0.277·[calculos.csv › soma] +1.301·[calculos.csv › amplitude] · R² na prova 0.851
- calculos.csv › soma = +167.894 -8.929·[calculos.csv › baixas_1a30] +0.036·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.562·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -0.388·[calculos.csv › soma_digitos × calculos.csv › baixas_1a30] -0.954·[calculos.csv › primos × calculos.csv › fibonacci] -0.023·[(calculos.csv › soma_digitos − média)²] · R² na prova 0.898
- calculos.csv › maior_salto = +1.015 -0.184·[calculos.csv › desvio] -1.384·[calculos.csv › menor_salto] +0.523·[calculos.csv › amplitude] +0.343·[calculos.csv › desvio × calculos.csv › moldura] -0.114·[calculos.csv › moldura × calculos.csv › amplitude] · R² na prova 0.562
- calculos.csv › moldura = -0.038 +0.239·[calculos.csv › desvio] +0.000·[(calculos.csv › soma − média)²] -0.068·[calculos.csv › soma_digitos] +0.008·[calculos.csv › soma] +0.008·[(calculos.csv › desvio − média)²] · R² na prova 0.570
- calculos.csv › soma_digitos = +36.187 -0.061·[calculos.csv › soma] +0.212·[calculos.csv › pares × calculos.csv › moldura] +0.003·[calculos.csv › soma × calculos.csv › ultima_dezena] -0.054·[calculos.csv › moldura × calculos.csv › ultima_dezena] -0.031·[calculos.csv › pares × calculos.csv › ultima_dezena] -0.036·[calculos.csv › moldura × calculos.csv › primeira_dezena] · R² na prova 0.506

## Variáveis fantasma (hipóteses)
- calculos.csv › desvio: soma +0.19 quando linha % 4 ∈ {0}

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › primeira_dezena muda +18.89 quando calculos.csv › amplitude baixo (t-0) E calculos.csv › soma alto (t-0) (195 linhas, z 33.6; cada uma sozinha z ≤ 8.5)
- calculos.csv › amplitude muda -17.58 quando calculos.csv › desvio baixo (t-0) E calculos.csv › maior_salto baixo (t-0) (405 linhas, z -33.3; cada uma sozinha z ≤ 15.9)
- calculos.csv › ultima_dezena muda -18.62 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (163 linhas, z -32.7; cada uma sozinha z ≤ 9.8)
- calculos.csv › primeira_dezena muda +18.69 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (182 linhas, z 32.2; cada uma sozinha z ≤ 9.1)
- calculos.csv › desvio muda -6.58 quando calculos.csv › amplitude baixo (t-0) E calculos.csv › maior_salto baixo (t-0) (401 linhas, z -32.0; cada uma sozinha z ≤ 15.5)

## Sorteios