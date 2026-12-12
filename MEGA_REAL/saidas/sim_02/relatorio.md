# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_02

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 141.1 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.93 × calculos.csv › desvio de 0 linha(s) antes · z = 51.1
- calculos.csv › baixas_1a30 ≈ -0.87 × calculos.csv › soma de 0 linha(s) antes · z = 47.6
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.68 × calculos.csv › desvio de 0 linha(s) antes · z = 37.4
- calculos.csv › primeira_dezena ≈ -0.66 × calculos.csv › amplitude de 0 linha(s) antes · z = 36.2
- calculos.csv › consecutivos ≈ -0.64 × calculos.csv › menor_salto de 0 linha(s) antes · z = 35.1
- calculos.csv › ultima_dezena ≈ +0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.0
- calculos.csv › maior_salto ≈ +0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.9
- calculos.csv › primeira_dezena ≈ +0.62 × calculos.csv › soma de 0 linha(s) antes · z = 34.1
- calculos.csv › primeira_dezena ≈ -0.62 × calculos.csv › desvio de 0 linha(s) antes · z = 33.9
- calculos.csv › ultima_dezena ≈ +0.60 × calculos.csv › soma de 0 linha(s) antes · z = 33.2

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +9.243 +2.157·[calculos.csv › desvio] -0.068·[(calculos.csv › desvio − média)²] +0.039·[calculos.csv › maior_salto × calculos.csv › menor_salto] · R² na prova 0.892
- calculos.csv › desvio = +1.790 +0.292·[calculos.csv › amplitude] +0.023·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.895
- calculos.csv › primeira_dezena = -17.741 +0.263·[calculos.csv › amplitude] +0.264·[calculos.csv › soma] -0.004·[calculos.csv › soma × calculos.csv › amplitude] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.869
- calculos.csv › ultima_dezena = -17.494 -0.004·[calculos.csv › soma × calculos.csv › amplitude] +0.264·[calculos.csv › soma] +1.237·[calculos.csv › amplitude] · R² na prova 0.855
- calculos.csv › soma = +91.660 -5.452·[calculos.csv › baixas_1a30] +0.010·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.011·[calculos.csv › primeira_dezena × calculos.csv › ultima_dezena] +2.363·[calculos.csv › ultima_dezena] +0.413·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -0.352·[calculos.csv › ultima_dezena × calculos.csv › baixas_1a30] · R² na prova 0.900
- calculos.csv › maior_salto = -2.140 +0.960·[calculos.csv › desvio] -1.447·[calculos.csv › menor_salto] +0.000·[(calculos.csv › soma − média)²] +0.206·[calculos.csv › amplitude] · R² na prova 0.560
- calculos.csv › moldura = +3.003 +0.002·[calculos.csv › desvio × calculos.csv › amplitude] +0.000·[(calculos.csv › soma − média)²] -0.001·[calculos.csv › amplitude × calculos.csv › soma_digitos] +0.000·[calculos.csv › soma × calculos.csv › desvio] -0.074·[calculos.csv › soma_digitos] +0.003·[calculos.csv › desvio × calculos.csv › soma_digitos] · R² na prova 0.609
- calculos.csv › soma_digitos = +33.973 -0.008·[calculos.csv › soma] -0.364·[calculos.csv › pares × calculos.csv › moldura] +0.002·[calculos.csv › soma × calculos.csv › ultima_dezena] -2.053·[calculos.csv › moldura] +0.001·[(calculos.csv › soma − média)²] -0.003·[calculos.csv › primeira_dezena × calculos.csv › ultima_dezena] · R² na prova 0.518

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › primeira_dezena muda +19.36 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (183 linhas, z 33.9; cada uma sozinha z ≤ 9.0)
- calculos.csv › primeira_dezena muda +18.86 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (180 linhas, z 32.8; cada uma sozinha z ≤ 9.9)
- calculos.csv › primeira_dezena muda +18.17 quando calculos.csv › amplitude baixo (t-0) E calculos.csv › baixas_1a30 baixo (t-0) (180 linhas, z 31.8; cada uma sozinha z ≤ 9.6)
- calculos.csv › ultima_dezena muda -18.16 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (172 linhas, z -31.7; cada uma sozinha z ≤ 8.7)
- calculos.csv › ultima_dezena muda -17.87 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (176 linhas, z -31.4; cada uma sozinha z ≤ 8.7)

## Sorteios