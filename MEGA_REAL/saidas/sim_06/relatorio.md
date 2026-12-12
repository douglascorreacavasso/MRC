# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_06

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 137.8 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.92 × calculos.csv › desvio de 0 linha(s) antes · z = 50.6
- calculos.csv › baixas_1a30 ≈ -0.86 × calculos.csv › soma de 0 linha(s) antes · z = 47.5
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.68 × calculos.csv › desvio de 0 linha(s) antes · z = 37.3
- calculos.csv › consecutivos ≈ -0.66 × calculos.csv › menor_salto de 0 linha(s) antes · z = 36.1
- calculos.csv › primeira_dezena ≈ -0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.5
- calculos.csv › ultima_dezena ≈ +0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.4
- calculos.csv › maior_salto ≈ +0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.1
- calculos.csv › primeira_dezena ≈ +0.62 × calculos.csv › soma de 0 linha(s) antes · z = 34.1
- calculos.csv › ultima_dezena ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.8
- calculos.csv › soma_digitos ≈ +0.60 × calculos.csv › soma de 0 linha(s) antes · z = 32.9

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +8.949 +2.179·[calculos.csv › desvio] -0.077·[(calculos.csv › desvio − média)²] +0.043·[calculos.csv › maior_salto × calculos.csv › menor_salto] · R² na prova 0.874
- calculos.csv › desvio = +2.520 +0.273·[calculos.csv › amplitude] +0.023·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] +0.049·[calculos.csv › fibonacci × calculos.csv › moldura] · R² na prova 0.880
- calculos.csv › primeira_dezena = -18.997 +0.291·[calculos.csv › amplitude] +0.270·[calculos.csv › soma] -0.004·[calculos.csv › soma × calculos.csv › amplitude] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.854
- calculos.csv › ultima_dezena = -18.997 -0.004·[calculos.csv › soma × calculos.csv › amplitude] +0.270·[calculos.csv › soma] +1.291·[calculos.csv › amplitude] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.871
- calculos.csv › soma = +159.560 -13.316·[calculos.csv › baixas_1a30] +0.027·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.555·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -0.271·[calculos.csv › soma_digitos × calculos.csv › baixas_1a30] -1.270·[calculos.csv › primos × calculos.csv › fibonacci] +0.505·[calculos.csv › ultima_dezena] · R² na prova 0.886
- calculos.csv › maior_salto = +0.450 +0.801·[calculos.csv › desvio] -1.436·[calculos.csv › menor_salto] +0.216·[calculos.csv › amplitude] · R² na prova 0.571
- calculos.csv › moldura = +4.036 +0.003·[calculos.csv › desvio × calculos.csv › amplitude] +0.000·[(calculos.csv › soma − média)²] +0.000·[calculos.csv › amplitude × calculos.csv › soma_digitos] +0.000·[calculos.csv › soma × calculos.csv › desvio] -0.074·[calculos.csv › soma_digitos] -0.057·[calculos.csv › amplitude] · R² na prova 0.588
- calculos.csv › fibonacci = +2.047 -0.007·[calculos.csv › soma] +0.010·[calculos.csv › desvio × calculos.csv › moldura] -0.109·[calculos.csv › pares] · R² na prova 0.222

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › ultima_dezena muda -18.75 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (179 linhas, z -33.8; cada uma sozinha z ≤ 8.1)
- calculos.csv › primeira_dezena muda +18.29 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (187 linhas, z 33.5; cada uma sozinha z ≤ 7.8)
- calculos.csv › amplitude muda -17.03 quando calculos.csv › desvio baixo (t-0) E calculos.csv › maior_salto baixo (t-0) (409 linhas, z -33.3; cada uma sozinha z ≤ 15.8)
- calculos.csv › primeira_dezena muda +18.05 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (187 linhas, z 33.0; cada uma sozinha z ≤ 8.1)
- calculos.csv › desvio muda -6.39 quando calculos.csv › amplitude baixo (t-0) E calculos.csv › maior_salto baixo (t-0) (395 linhas, z -32.3; cada uma sozinha z ≤ 14.8)

## Sorteios