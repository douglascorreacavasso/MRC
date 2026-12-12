# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\real

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 155.4 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.92 × calculos.csv › desvio de 0 linha(s) antes · z = 50.7
- calculos.csv › baixas_1a30 ≈ -0.86 × calculos.csv › soma de 0 linha(s) antes · z = 47.3
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.68 × calculos.csv › desvio de 0 linha(s) antes · z = 37.6
- calculos.csv › consecutivos ≈ -0.66 × calculos.csv › menor_salto de 0 linha(s) antes · z = 36.4
- calculos.csv › maior_salto ≈ +0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.6
- calculos.csv › ultima_dezena ≈ +0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.6
- calculos.csv › primeira_dezena ≈ -0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.6
- calculos.csv › ultima_dezena ≈ +0.62 × calculos.csv › soma de 0 linha(s) antes · z = 34.4
- calculos.csv › soma_digitos ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.5
- calculos.csv › primeira_dezena ≈ +0.60 × calculos.csv › soma de 0 linha(s) antes · z = 33.2

## Fórmulas (treino → prova)
- calculos.csv › primeira_dezena = -25.079 +0.440·[calculos.csv › amplitude] +0.300·[calculos.csv › soma] -0.005·[calculos.csv › soma × calculos.csv › amplitude] -0.029·[calculos.csv › fibonacci × calculos.csv › amplitude] +0.204·[calculos.csv › fibonacci × calculos.csv › moldura] · R² na prova 0.859
- calculos.csv › amplitude = +9.192 +2.173·[calculos.csv › desvio] -0.078·[(calculos.csv › desvio − média)²] +0.038·[calculos.csv › maior_salto × calculos.csv › menor_salto] · R² na prova 0.883
- calculos.csv › desvio = +1.883 +0.290·[calculos.csv › amplitude] +0.023·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.885
- calculos.csv › ultima_dezena = -25.079 -0.005·[calculos.csv › soma × calculos.csv › amplitude] +0.300·[calculos.csv › soma] +1.440·[calculos.csv › amplitude] -0.029·[calculos.csv › fibonacci × calculos.csv › amplitude] +0.204·[calculos.csv › fibonacci × calculos.csv › moldura] · R² na prova 0.877
- calculos.csv › soma = +30.709 +4.414·[calculos.csv › baixas_1a30] +0.002·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.617·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] +0.473·[calculos.csv › soma_digitos] -0.572·[calculos.csv › ultima_dezena × calculos.csv › baixas_1a30] +3.581·[calculos.csv › ultima_dezena] · R² na prova 0.902
- calculos.csv › premio_4 = -12.556 +1.607·[calculos.csv › soma] +5.707·[calculos.csv › pares × calculos.csv › moldura] · R² na prova 0.133
- calculos.csv › premio_5 = -5610.471 +138.225·[calculos.csv › soma] +401.871·[calculos.csv › pares × calculos.csv › moldura] -6.631·[calculos.csv › soma × calculos.csv › menor_salto] · R² na prova 0.147
- calculos.csv › baixas_1a30 = +7.660 -0.043·[calculos.csv › soma] -0.000·[calculos.csv › primeira_dezena × calculos.csv › ultima_dezena] -0.000·[calculos.csv › soma × calculos.csv › primeira_dezena] +0.000·[calculos.csv › soma × calculos.csv › ultima_dezena] +0.002·[(calculos.csv › ultima_dezena − média)²] +0.139·[calculos.csv › primeira_dezena] · R² na prova 0.799

## Variáveis fantasma (hipóteses)
- calculos.csv › premio_4: regime escondido (-552.48; 74 blocos de ~41 linhas)
- calculos.csv › premio_5: regime escondido (-25025.16; 92 blocos de ~33 linhas)

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › ultima_dezena muda -17.91 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (189 linhas, z -32.9; cada uma sozinha z ≤ 8.9)
- calculos.csv › primeira_dezena muda +18.35 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (170 linhas, z 32.4; cada uma sozinha z ≤ 9.3)
- calculos.csv › primeira_dezena muda +18.02 quando calculos.csv › soma alto (t-0) E calculos.csv › desvio baixo (t-0) (174 linhas, z 32.1; cada uma sozinha z ≤ 9.3)
- calculos.csv › ultima_dezena muda -17.60 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (180 linhas, z -31.7; cada uma sozinha z ≤ 10.1)
- calculos.csv › premio_6 muda +38595226.93 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › ganhadores_4 alto (t-0) (252 linhas, z 31.1; cada uma sozinha z ≤ 11.0)

## Sorteios