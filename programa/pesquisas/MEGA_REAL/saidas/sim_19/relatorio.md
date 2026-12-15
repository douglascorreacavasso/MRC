# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_19

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 137.1 s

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
- calculos.csv › maior_salto ≈ +0.69 × calculos.csv › desvio de 0 linha(s) antes · z = 37.8
- calculos.csv › consecutivos ≈ -0.67 × calculos.csv › menor_salto de 0 linha(s) antes · z = 36.9
- calculos.csv › maior_salto ≈ +0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.8
- calculos.csv › primeira_dezena ≈ -0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.6
- calculos.csv › ultima_dezena ≈ +0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.8
- calculos.csv › primeira_dezena ≈ +0.63 × calculos.csv › soma de 0 linha(s) antes · z = 34.5
- calculos.csv › soma_digitos ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.7
- calculos.csv › ultima_dezena ≈ +0.60 × calculos.csv › soma de 0 linha(s) antes · z = 33.2

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +9.746 +2.109·[calculos.csv › desvio] -0.076·[(calculos.csv › desvio − média)²] +0.039·[calculos.csv › maior_salto × calculos.csv › menor_salto] +0.022·[calculos.csv › fibonacci × calculos.csv › maior_salto] · R² na prova 0.888
- calculos.csv › desvio = +2.431 +0.274·[calculos.csv › amplitude] +0.027·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] -0.002·[(calculos.csv › maior_salto − média)²] · R² na prova 0.890
- calculos.csv › primeira_dezena = -23.317 +0.377·[calculos.csv › amplitude] +0.292·[calculos.csv › soma] -0.005·[calculos.csv › soma × calculos.csv › amplitude] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] +0.268·[(calculos.csv › fibonacci − média)²] · R² na prova 0.875
- calculos.csv › ultima_dezena = -23.075 -0.004·[calculos.csv › soma × calculos.csv › amplitude] +1.368·[calculos.csv › amplitude] +0.290·[calculos.csv › soma] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] +0.270·[(calculos.csv › fibonacci − média)²] -0.000·[calculos.csv › soma × calculos.csv › maior_salto] · R² na prova 0.862
- calculos.csv › soma = +163.572 -8.692·[calculos.csv › baixas_1a30] +0.036·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.595·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -0.377·[calculos.csv › soma_digitos × calculos.csv › baixas_1a30] -1.800·[(calculos.csv › fibonacci − média)²] -0.021·[(calculos.csv › soma_digitos − média)²] · R² na prova 0.898
- calculos.csv › maior_salto = -1.881 +0.792·[calculos.csv › desvio] -0.088·[calculos.csv › desvio × calculos.csv › menor_salto] +0.237·[calculos.csv › amplitude] +0.034·[calculos.csv › desvio × calculos.csv › moldura] · R² na prova 0.557
- calculos.csv › fibonacci = +1.885 -0.008·[calculos.csv › soma] +0.015·[calculos.csv › desvio × calculos.csv › moldura] -0.036·[calculos.csv › pares × calculos.csv › moldura] +0.000·[(calculos.csv › soma − média)²] · R² na prova 0.285
- calculos.csv › moldura = +2.210 +0.109·[calculos.csv › desvio] +0.000·[(calculos.csv › soma − média)²] -0.118·[calculos.csv › soma_digitos] +0.008·[calculos.csv › soma] +0.008·[(calculos.csv › desvio − média)²] +0.003·[calculos.csv › desvio × calculos.csv › soma_digitos] · R² na prova 0.597

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › primeira_dezena muda +17.81 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (197 linhas, z 33.0; cada uma sozinha z ≤ 9.2)
- calculos.csv › primeira_dezena muda +17.60 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (199 linhas, z 32.8; cada uma sozinha z ≤ 9.3)
- calculos.csv › ultima_dezena muda -18.66 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (168 linhas, z -32.7; cada uma sozinha z ≤ 9.4)
- calculos.csv › ultima_dezena muda -18.24 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (161 linhas, z -31.5; cada uma sozinha z ≤ 10.5)
- calculos.csv › premio_6 muda +38595226.93 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › ganhadores_4 alto (t-0) (252 linhas, z 31.1; cada uma sozinha z ≤ 11.0)

## Sorteios