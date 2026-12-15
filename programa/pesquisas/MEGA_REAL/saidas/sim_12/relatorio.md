# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_12

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 138.8 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.93 × calculos.csv › desvio de 0 linha(s) antes · z = 51.0
- calculos.csv › baixas_1a30 ≈ -0.87 × calculos.csv › soma de 0 linha(s) antes · z = 48.1
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.68 × calculos.csv › desvio de 0 linha(s) antes · z = 37.7
- calculos.csv › ultima_dezena ≈ +0.66 × calculos.csv › amplitude de 0 linha(s) antes · z = 36.2
- calculos.csv › consecutivos ≈ -0.64 × calculos.csv › menor_salto de 0 linha(s) antes · z = 35.5
- calculos.csv › maior_salto ≈ +0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.4
- calculos.csv › ultima_dezena ≈ +0.64 × calculos.csv › soma de 0 linha(s) antes · z = 35.3
- calculos.csv › primeira_dezena ≈ -0.62 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.2
- calculos.csv › ultima_dezena ≈ +0.61 × calculos.csv › desvio de 0 linha(s) antes · z = 33.7
- calculos.csv › primeira_dezena ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.5

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +8.983 +2.183·[calculos.csv › desvio] -0.069·[(calculos.csv › desvio − média)²] +0.038·[calculos.csv › maior_salto × calculos.csv › menor_salto] · R² na prova 0.888
- calculos.csv › desvio = +1.917 +0.287·[calculos.csv › amplitude] +0.025·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.890
- calculos.csv › primeira_dezena = -19.444 +0.291·[calculos.csv › amplitude] +0.273·[calculos.csv › soma] -0.004·[calculos.csv › soma × calculos.csv › amplitude] -0.003·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.866
- calculos.csv › ultima_dezena = -19.444 -0.004·[calculos.csv › soma × calculos.csv › amplitude] +0.273·[calculos.csv › soma] +1.291·[calculos.csv › amplitude] -0.003·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.873
- calculos.csv › soma = +211.955 -13.137·[calculos.csv › baixas_1a30] +0.054·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.010·[calculos.csv › primeira_dezena × calculos.csv › ultima_dezena] -2.194·[calculos.csv › soma_digitos] +0.422·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -0.201·[calculos.csv › ultima_dezena × calculos.csv › baixas_1a30] · R² na prova 0.906
- calculos.csv › maior_salto = -0.738 +0.958·[calculos.csv › desvio] -1.309·[calculos.csv › menor_salto] +0.000·[(calculos.csv › soma − média)²] +0.166·[calculos.csv › amplitude] · R² na prova 0.577
- calculos.csv › baixas_1a30 = +6.356 -0.028·[calculos.csv › soma] +0.002·[calculos.csv › primeira_dezena × calculos.csv › ultima_dezena] -0.000·[calculos.csv › soma × calculos.csv › primeira_dezena] +0.002·[(calculos.csv › ultima_dezena − média)²] +0.028·[calculos.csv › ultima_dezena] -0.076·[calculos.csv › fibonacci] · R² na prova 0.815
- calculos.csv › moldura = +1.178 +0.004·[calculos.csv › desvio × calculos.csv › amplitude] +0.000·[(calculos.csv › soma − média)²] -0.002·[calculos.csv › amplitude × calculos.csv › soma_digitos] +0.000·[calculos.csv › soma × calculos.csv › desvio] · R² na prova 0.578

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › ultima_dezena muda -19.12 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (198 linhas, z -34.3; cada uma sozinha z ≤ 8.4)
- calculos.csv › ultima_dezena muda -18.82 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (204 linhas, z -34.2; cada uma sozinha z ≤ 8.2)
- calculos.csv › primeira_dezena muda +18.88 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (173 linhas, z 32.9; cada uma sozinha z ≤ 8.2)
- calculos.csv › ultima_dezena muda -17.69 quando calculos.csv › desvio baixo (t-0) E calculos.csv › baixas_1a30 alto (t-0) (212 linhas, z -32.5; cada uma sozinha z ≤ 7.3)
- calculos.csv › ultima_dezena muda -18.35 quando calculos.csv › amplitude baixo (t-0) E calculos.csv › baixas_1a30 alto (t-0) (195 linhas, z -32.5; cada uma sozinha z ≤ 7.7)

## Sorteios