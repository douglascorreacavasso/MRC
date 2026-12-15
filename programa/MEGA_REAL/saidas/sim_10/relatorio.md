# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_10

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 138.6 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.93 × calculos.csv › desvio de 0 linha(s) antes · z = 51.0
- calculos.csv › baixas_1a30 ≈ -0.87 × calculos.csv › soma de 0 linha(s) antes · z = 47.8
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.69 × calculos.csv › desvio de 0 linha(s) antes · z = 38.2
- calculos.csv › ultima_dezena ≈ +0.66 × calculos.csv › amplitude de 0 linha(s) antes · z = 36.4
- calculos.csv › consecutivos ≈ -0.66 × calculos.csv › menor_salto de 0 linha(s) antes · z = 36.4
- calculos.csv › maior_salto ≈ +0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.5
- calculos.csv › ultima_dezena ≈ +0.63 × calculos.csv › soma de 0 linha(s) antes · z = 34.9
- calculos.csv › primeira_dezena ≈ -0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.7
- calculos.csv › soma_digitos ≈ +0.60 × calculos.csv › soma de 0 linha(s) antes · z = 33.3
- calculos.csv › ultima_dezena ≈ +0.60 × calculos.csv › desvio de 0 linha(s) antes · z = 33.3

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +9.232 +2.165·[calculos.csv › desvio] -0.075·[(calculos.csv › desvio − média)²] +0.039·[calculos.csv › maior_salto × calculos.csv › menor_salto] · R² na prova 0.887
- calculos.csv › desvio = +2.124 +0.279·[calculos.csv › amplitude] +0.027·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.886
- calculos.csv › primeira_dezena = -20.004 +0.326·[calculos.csv › amplitude] +0.275·[calculos.csv › soma] -0.004·[calculos.csv › soma × calculos.csv › amplitude] -0.040·[calculos.csv › desvio × calculos.csv › fibonacci] · R² na prova 0.858
- calculos.csv › ultima_dezena = -20.004 -0.004·[calculos.csv › soma × calculos.csv › amplitude] +0.275·[calculos.csv › soma] +1.326·[calculos.csv › amplitude] -0.040·[calculos.csv › desvio × calculos.csv › fibonacci] · R² na prova 0.866
- calculos.csv › maior_salto = -2.137 +1.144·[calculos.csv › desvio] -1.349·[calculos.csv › menor_salto] +0.000·[(calculos.csv › soma − média)²] +0.136·[calculos.csv › amplitude] · R² na prova 0.565
- calculos.csv › soma = +212.269 -12.066·[calculos.csv › baixas_1a30] +0.056·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.008·[calculos.csv › primeira_dezena × calculos.csv › ultima_dezena] +0.456·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -2.272·[calculos.csv › soma_digitos] -0.233·[calculos.csv › ultima_dezena × calculos.csv › baixas_1a30] · R² na prova 0.902
- calculos.csv › moldura = +0.563 +0.230·[calculos.csv › desvio] +0.000·[(calculos.csv › soma − média)²] -0.070·[calculos.csv › soma_digitos] +0.006·[calculos.csv › soma] +0.008·[(calculos.csv › desvio − média)²] · R² na prova 0.572
- calculos.csv › fibonacci = +1.572 -0.008·[calculos.csv › soma] +0.003·[calculos.csv › moldura × calculos.csv › amplitude] -0.031·[calculos.csv › pares × calculos.csv › moldura] +0.000·[(calculos.csv › soma − média)²] +0.001·[calculos.csv › desvio × calculos.csv › amplitude] · R² na prova 0.255

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › ultima_dezena muda -18.84 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (189 linhas, z -33.3; cada uma sozinha z ≤ 8.9)
- calculos.csv › ultima_dezena muda -18.46 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (190 linhas, z -32.6; cada uma sozinha z ≤ 9.3)
- calculos.csv › amplitude muda -17.20 quando calculos.csv › desvio baixo (t-0) E calculos.csv › maior_salto baixo (t-0) (404 linhas, z -32.5; cada uma sozinha z ≤ 15.9)
- calculos.csv › primeira_dezena muda +18.65 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (165 linhas, z 32.0; cada uma sozinha z ≤ 8.6)
- calculos.csv › ultima_dezena muda -18.22 quando calculos.csv › amplitude baixo (t-0) E calculos.csv › baixas_1a30 alto (t-0) (181 linhas, z -31.5; cada uma sozinha z ≤ 8.8)

## Sorteios