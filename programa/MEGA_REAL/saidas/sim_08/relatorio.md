# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_08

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
- calculos.csv › baixas_1a30 ≈ -0.87 × calculos.csv › soma de 0 linha(s) antes · z = 47.7
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.68 × calculos.csv › desvio de 0 linha(s) antes · z = 37.5
- calculos.csv › primeira_dezena ≈ -0.66 × calculos.csv › amplitude de 0 linha(s) antes · z = 36.3
- calculos.csv › consecutivos ≈ -0.64 × calculos.csv › menor_salto de 0 linha(s) antes · z = 35.5
- calculos.csv › ultima_dezena ≈ +0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.4
- calculos.csv › maior_salto ≈ +0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.1
- calculos.csv › primeira_dezena ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.6
- calculos.csv › soma_digitos ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.5
- calculos.csv › ultima_dezena ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.5

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +8.989 +2.182·[calculos.csv › desvio] -0.069·[(calculos.csv › desvio − média)²] +0.038·[calculos.csv › maior_salto × calculos.csv › menor_salto] · R² na prova 0.883
- calculos.csv › desvio = +1.738 +0.293·[calculos.csv › amplitude] +0.022·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.892
- calculos.csv › primeira_dezena = -19.540 +0.302·[calculos.csv › amplitude] +0.272·[calculos.csv › soma] -0.004·[calculos.csv › soma × calculos.csv › amplitude] -0.004·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.877
- calculos.csv › ultima_dezena = -19.638 -0.004·[calculos.csv › soma × calculos.csv › amplitude] +0.274·[calculos.csv › soma] +1.287·[calculos.csv › amplitude] · R² na prova 0.864
- calculos.csv › soma = +166.394 -8.221·[calculos.csv › baixas_1a30] +0.036·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.573·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -0.397·[calculos.csv › soma_digitos × calculos.csv › baixas_1a30] -0.028·[(calculos.csv › soma_digitos − média)²] -0.979·[calculos.csv › primos × calculos.csv › fibonacci] · R² na prova 0.899
- calculos.csv › maior_salto = +0.950 +0.825·[calculos.csv › desvio] -1.403·[calculos.csv › menor_salto] +0.195·[calculos.csv › amplitude] · R² na prova 0.574
- calculos.csv › moldura = +0.399 +0.227·[calculos.csv › desvio] +0.000·[(calculos.csv › soma − média)²] -0.074·[calculos.csv › soma_digitos] +0.009·[calculos.csv › soma] +0.006·[(calculos.csv › desvio − média)²] · R² na prova 0.594
- calculos.csv › soma_digitos = +39.863 -0.050·[calculos.csv › soma] +0.207·[calculos.csv › pares × calculos.csv › moldura] +0.003·[calculos.csv › soma × calculos.csv › ultima_dezena] -3.351·[calculos.csv › moldura] -0.031·[calculos.csv › pares × calculos.csv › ultima_dezena] · R² na prova 0.515

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › ultima_dezena muda -18.81 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (174 linhas, z -33.1; cada uma sozinha z ≤ 8.8)
- calculos.csv › primeira_dezena muda +18.08 quando calculos.csv › amplitude baixo (t-0) E calculos.csv › soma alto (t-0) (199 linhas, z 33.0; cada uma sozinha z ≤ 8.7)
- calculos.csv › ultima_dezena muda -18.85 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (161 linhas, z -32.1; cada uma sozinha z ≤ 10.1)
- calculos.csv › primeira_dezena muda +17.74 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (189 linhas, z 31.7; cada uma sozinha z ≤ 8.9)
- calculos.csv › premio_6 muda +38595226.93 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › ganhadores_4 alto (t-0) (252 linhas, z 31.1; cada uma sozinha z ≤ 11.0)

## Sorteios