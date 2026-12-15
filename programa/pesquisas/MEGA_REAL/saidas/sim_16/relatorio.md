# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_16

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 138.0 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.92 × calculos.csv › desvio de 0 linha(s) antes · z = 50.9
- calculos.csv › baixas_1a30 ≈ -0.87 × calculos.csv › soma de 0 linha(s) antes · z = 47.7
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.68 × calculos.csv › desvio de 0 linha(s) antes · z = 37.5
- calculos.csv › primeira_dezena ≈ -0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 36.0
- calculos.csv › ultima_dezena ≈ +0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 36.0
- calculos.csv › consecutivos ≈ -0.65 × calculos.csv › menor_salto de 0 linha(s) antes · z = 35.8
- calculos.csv › maior_salto ≈ +0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.9
- calculos.csv › ultima_dezena ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.6
- calculos.csv › ultima_dezena ≈ +0.61 × calculos.csv › desvio de 0 linha(s) antes · z = 33.4
- calculos.csv › soma_digitos ≈ +0.60 × calculos.csv › soma de 0 linha(s) antes · z = 33.1

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +10.033 +2.107·[calculos.csv › desvio] -0.085·[(calculos.csv › desvio − média)²] +0.040·[calculos.csv › maior_salto × calculos.csv › menor_salto] +0.003·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.883
- calculos.csv › desvio = +1.803 +0.290·[calculos.csv › amplitude] +0.023·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.890
- calculos.csv › primeira_dezena = -21.174 +0.349·[calculos.csv › amplitude] +0.282·[calculos.csv › soma] -0.005·[calculos.csv › soma × calculos.csv › amplitude] -0.005·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.869
- calculos.csv › ultima_dezena = -21.081 -0.005·[calculos.csv › soma × calculos.csv › amplitude] +1.327·[calculos.csv › amplitude] +0.283·[calculos.csv › soma] · R² na prova 0.874
- calculos.csv › soma = +92.910 -1.776·[calculos.csv › baixas_1a30] +0.019·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.545·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -0.393·[calculos.csv › soma_digitos] -0.453·[calculos.csv › ultima_dezena × calculos.csv › baixas_1a30] +2.418·[calculos.csv › ultima_dezena] · R² na prova 0.902
- calculos.csv › maior_salto = +1.541 -0.588·[calculos.csv › desvio] -1.326·[calculos.csv › menor_salto] +0.644·[calculos.csv › amplitude] +0.422·[calculos.csv › desvio × calculos.csv › moldura] -0.139·[calculos.csv › moldura × calculos.csv › amplitude] · R² na prova 0.585
- calculos.csv › moldura = +1.959 +0.117·[calculos.csv › desvio] +0.000·[(calculos.csv › soma − média)²] -0.115·[calculos.csv › soma_digitos] +0.009·[calculos.csv › soma] +0.007·[(calculos.csv › desvio − média)²] +0.003·[calculos.csv › desvio × calculos.csv › soma_digitos] · R² na prova 0.579
- calculos.csv › fibonacci = +1.345 -0.006·[calculos.csv › soma] +0.003·[calculos.csv › moldura × calculos.csv › amplitude] -0.031·[calculos.csv › pares × calculos.csv › moldura] +0.000·[(calculos.csv › soma − média)²] +0.001·[calculos.csv › desvio × calculos.csv › amplitude] · R² na prova 0.265

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › primeira_dezena muda +18.80 quando calculos.csv › amplitude baixo (t-0) E calculos.csv › soma alto (t-0) (185 linhas, z 33.7; cada uma sozinha z ≤ 7.7)
- calculos.csv › ultima_dezena muda -18.98 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (174 linhas, z -33.1; cada uma sozinha z ≤ 8.8)
- calculos.csv › primeira_dezena muda +18.31 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (189 linhas, z 33.0; cada uma sozinha z ≤ 7.5)
- calculos.csv › ultima_dezena muda -18.59 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (173 linhas, z -32.3; cada uma sozinha z ≤ 9.3)
- calculos.csv › primeira_dezena muda +18.40 quando calculos.csv › amplitude baixo (t-0) E calculos.csv › baixas_1a30 baixo (t-0) (169 linhas, z 31.8; cada uma sozinha z ≤ 9.7)

## Sorteios