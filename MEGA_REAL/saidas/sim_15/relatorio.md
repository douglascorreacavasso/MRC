# MCR v5 — E:\PROJETOS NERAEL\15 - padro de dados massivos\MEGA_REAL\entradas\sim_15

2 arquivos · 29 colunas · 3033 linhas · sorteios: 3033 · 138.4 s

Varredura (reta e curva. com atraso): 102.602 testes; só aceito z > 5.8 e confirmado nas diferenças.

## Ondas compartilhadas (não são causa)
- calculos.csv › ganhadores_6 e calculos.csv › premio_6: 5 atrasos (z até 15.4)
- calculos.csv › premio_6 e calculos.csv › ganhadores_5: 5 atrasos (z até 13.1)
- calculos.csv › premio_6 e calculos.csv › ganhadores_4: 5 atrasos (z até 20.5)
- calculos.csv › premio_6 e calculos.csv › acumulou: 5 atrasos (z até 33.8)
- calculos.csv › ganhadores_5 e calculos.csv › ganhadores_4: 5 atrasos (z até 33.8)

## Relações acima do acaso
- calculos.csv › amplitude ≈ +0.93 × calculos.csv › desvio de 0 linha(s) antes · z = 51.1
- calculos.csv › baixas_1a30 ≈ -0.86 × calculos.csv › soma de 0 linha(s) antes · z = 47.5
- calculos.csv › premio_4 ≈ +0.83 × calculos.csv › premio_5 de 0 linha(s) antes · z = 45.6
- calculos.csv › ganhadores_6 ≈ +0.77 × (calculos.csv › ganhadores_4)² de 0 linha(s) antes · z = 42.4
- calculos.csv › maior_salto ≈ +0.69 × calculos.csv › desvio de 0 linha(s) antes · z = 38.2
- calculos.csv › consecutivos ≈ -0.66 × calculos.csv › menor_salto de 0 linha(s) antes · z = 36.2
- calculos.csv › maior_salto ≈ +0.65 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.6
- calculos.csv › ultima_dezena ≈ +0.64 × calculos.csv › soma de 0 linha(s) antes · z = 35.3
- calculos.csv › ultima_dezena ≈ +0.64 × calculos.csv › amplitude de 0 linha(s) antes · z = 35.2
- calculos.csv › primeira_dezena ≈ -0.63 × calculos.csv › amplitude de 0 linha(s) antes · z = 34.5
- calculos.csv › primeira_dezena ≈ +0.61 × calculos.csv › soma de 0 linha(s) antes · z = 33.5
- calculos.csv › ultima_dezena ≈ +0.59 × calculos.csv › desvio de 0 linha(s) antes · z = 32.7

## Fórmulas (treino → prova)
- calculos.csv › amplitude = +9.042 +2.141·[calculos.csv › desvio] -0.069·[(calculos.csv › desvio − média)²] +0.040·[calculos.csv › maior_salto × calculos.csv › menor_salto] +0.002·[calculos.csv › soma × calculos.csv › fibonacci] · R² na prova 0.887
- calculos.csv › desvio = +1.878 +0.289·[calculos.csv › amplitude] +0.024·[calculos.csv › moldura × calculos.csv › maior_salto] -0.000·[(calculos.csv › soma − média)²] · R² na prova 0.891
- calculos.csv › primeira_dezena = -21.624 +0.364·[calculos.csv › amplitude] +0.283·[calculos.csv › soma] -0.005·[calculos.csv › soma × calculos.csv › amplitude] -0.030·[calculos.csv › fibonacci × calculos.csv › amplitude] +0.228·[calculos.csv › fibonacci × calculos.csv › moldura] · R² na prova 0.855
- calculos.csv › ultima_dezena = -20.267 -0.004·[calculos.csv › soma × calculos.csv › amplitude] +0.280·[calculos.csv › soma] +1.296·[calculos.csv › amplitude] · R² na prova 0.853
- calculos.csv › soma = +167.643 -8.711·[calculos.csv › baixas_1a30] +0.036·[calculos.csv › soma_digitos × calculos.csv › ultima_dezena] +0.554·[calculos.csv › primeira_dezena × calculos.csv › baixas_1a30] -0.386·[calculos.csv › soma_digitos × calculos.csv › baixas_1a30] -1.073·[calculos.csv › primos × calculos.csv › fibonacci] -0.024·[(calculos.csv › soma_digitos − média)²] · R² na prova 0.893
- calculos.csv › maior_salto = -2.363 +1.027·[calculos.csv › desvio] -1.342·[calculos.csv › menor_salto] +0.000·[(calculos.csv › soma − média)²] +0.184·[calculos.csv › amplitude] · R² na prova 0.564
- calculos.csv › moldura = +2.191 +0.002·[calculos.csv › desvio × calculos.csv › amplitude] +0.000·[(calculos.csv › soma − média)²] -0.001·[calculos.csv › amplitude × calculos.csv › soma_digitos] +0.001·[calculos.csv › soma × calculos.csv › desvio] -0.041·[calculos.csv › soma_digitos] · R² na prova 0.584
- calculos.csv › fibonacci = +1.568 -0.007·[calculos.csv › soma] +0.003·[calculos.csv › moldura × calculos.csv › amplitude] -0.034·[calculos.csv › pares × calculos.csv › moldura] +0.000·[(calculos.csv › soma − média)²] +0.001·[calculos.csv › desvio × calculos.csv › amplitude] · R² na prova 0.249

## Gatilhos combinados (as duas condições juntas)
- calculos.csv › acumulou muda -0.94 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › premio_6 alto (t-0) (503 linhas, z -42.7; cada uma sozinha z ≤ 17.4)
- calculos.csv › ultima_dezena muda -18.97 quando calculos.csv › soma baixo (t-0) E calculos.csv › amplitude baixo (t-0) (197 linhas, z -34.3; cada uma sozinha z ≤ 9.9)
- calculos.csv › ultima_dezena muda -18.42 quando calculos.csv › soma baixo (t-0) E calculos.csv › desvio baixo (t-0) (197 linhas, z -33.2; cada uma sozinha z ≤ 10.7)
- calculos.csv › primeira_dezena muda +17.94 quando calculos.csv › soma alto (t-0) E calculos.csv › amplitude baixo (t-0) (177 linhas, z 31.6; cada uma sozinha z ≤ 9.9)
- calculos.csv › premio_6 muda +38595226.93 quando calculos.csv › ganhadores_6 alto (t-0) E calculos.csv › ganhadores_4 alto (t-0) (252 linhas, z 31.1; cada uma sozinha z ≤ 11.0)
- calculos.csv › premio_6 muda +39238370.48 quando calculos.csv › acumulou baixo (t-0) E calculos.csv › ganhadores_4 alto (t-0) (239 linhas, z 31.0; cada uma sozinha z ≤ 11.3)

## Sorteios