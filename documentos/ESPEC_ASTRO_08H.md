# MRC 0.1.20 — Especificação astronômica das 08:00 (status de implementação)

Objetivo: prever o sorteio futuro (6 dezenas ou grupo ≤ 20) cruzando histórico, períodos/microperíodos, céu, financeiro
e acumulado; toda medida comparada com o acaso. Código: `programa/ferramentas/astro_mapas.py` (etapa
`astro8_mapas_08h` do ciclo automático). Saídas: `legado/astro8_por_concurso.csv`, `legado/astro8_chutes.csv`,
`legado/astro8_proximo.json`, `automatico/astro8_resumo.json`.

Legenda: ✅ implementado · 🟡 parcial/já existia no MRC · ⬜ pendente.

## Regras gerais
- ✅ R1 nada vale sem vencer o acaso (FDR + reserva 30% + futuro em `padroes_auto`/`descobertas`; resumo E1/E2/E3/E7).
- ✅ R2 só dados anteriores: colunas `pre_astro8_*` dependem só da data; `pos_astro8_*` só após o sorteio.
- 🟡 R3 contador global de tentativas: FDR por bateria em `padroes_auto`; contador global único ⬜.
- 🟡 R4 pré-registro: previsão congelada do próximo concurso já existe (`previsao_mega`); pré-registro de fórmulas ⬜.

## Parte B — método do Doug
| item | status | como |
|---|---|---|
| B1 mapas 08:00 (natal = concurso 1, dia, alvo, signos) | ✅ | efeméride própria (astronomy-engine, erro < 0,01° contra a tabela astral), UTC−3 fixo, Brasília |
| B2 cruzamentos natal×dia corpo a corpo | ✅ | seno/cosseno da diferença e orbe ao aspecto exato por corpo; contagem/força de aspectos 11×11 |
| B3 espelho (−θ) e oposto (θ+180) | ✅ | e quantos espelhados batem (orbe 2°) com corpos do dia e do natal |
| B4 antes/depois | ✅ | −24 h, −2 h, +2 h, +24 h |
| B5 engenharia reversa | ✅ | dezena n ↔ ângulo (n−0,5)·6°; distância média das 6 dezenas a cada mapa candidato |
| B6 classe IGUAL/OPOSTO/ESPELHO/VIZINHO/PROPRIO/NATAL/NENHUM | ✅ | melhor percentil contra 500 céus falsos da mesma forma; NENHUM se pior que 20% |
| B7 ponto de melhor reflexão | ✅ | ponto médio natal×dia que recebe mais aspectos exatos (orbe 1,5°) |
| B8 probabilidade | 🟡 | séries ASTRO8 entram no ensemble/analogia/placar de `previsao_mega`; bayesiano próprio ⬜ |
| B9 linha histórica + períodos | ✅/🟡 | classe e distâncias por concurso na base única; alinhamento com períodos via cruzamentos automáticos |
| B10 valores congelados | ✅ | palpites walk-forward; previsão congelada do próximo |
| B11 acumulado/"quântico" | ✅ | log e relativo do acumulado anterior, regime acumulado, quântico = acumulado relativo × fase lunar |

## Parte C — complementares
✅ C1 seno/cosseno · ✅ C2 harmônicos 2,3,4,5,7,9,12 · ✅ C3 aspectos exatos · ✅ C4 pontos médios (no B7) ·
✅ C5 velocidade/retrogradação · ✅ C6 fases sinódicas · ✅ C7 declinação · ✅ C8 ascendente/MC (Brasília; 2º local ⬜) ·
✅ C9 eclipses · ✅ C10 família de espelhos · ✅ C11 espelho no eixo do natal · ⬜ C12 espelho nas dezenas ·
⬜ C13 espelho no tempo · ✅ C14 melhor deslocamento · ✅ C15 retorno ao natal (orbe por corpo) · ✅ C16 progressão ·
🟡 C17 reverso (distância mínima; mínimos quadrados ⬜) · 🟡 C18 ranking (todas as distâncias gravadas) ·
✅ C19 Markov das classes (série ASTRO8_MARKOV) · ✅ C20 reflexão por fórmula · ✅ C21 distância ao natal ·
🟡 C22–C25 períodos (via cruzamentos automáticos; Rayleigh e grupos de 20 por classe ⬜) ·
✅ C26 acumulado normalizado · ✅ C27 regime · 🟡 C28 viés humano (rateio já na base) · 🟡 C29 financeiro (já na base, sem espelho) ·
⬜ C30 bayesiano · 🟡 C31 ensemble (já existe) · ⬜ C32 calibração · ✅ C33 fila automática · 🟡 C34 ficha (base única) · 🟡 C35 hipótese automática (descobertas).

## Parte D — previsão futura
🟡 D1 placar existe; log-loss/Brier ⬜ · ✅ D2 acerto × 0,6 (hipergeométrica) no resumo · ⬜ D3 conformal · ⬜ D4 SPRT ·
🟡 D5 nulo como competidor (no resumo) · 🟡 D6 regime (padroes_auto) · ⬜ D7 conjunto de bolas · 🟡 D8 local do sorteio (base) ·
⬜ D9 fechamentos otimizados · ⬜ D10 valor esperado · ⬜ D11 impopulares · ⬜ D12 séries temporais · 🟡 D13 informação mútua (padroes_auto) ·
🟡 D14 previsão congelada · ⬜ D15 universos simulados.

## Parte E — controles
✅ E1 datas embaralhadas entre sorteios (teste das classes, contingência) · ✅ E2 céus falsos (percentis) · ✅ E3 natais falsos ·
🟡 E4 pré-registro · 🟡 E5 FDR por bateria · 🟡 E6 prospectivo (placar) · ✅ E7 frequência das classes real × acaso.

## Primeiro resultado (base do repositório, 3.096 concursos)
- Classes real × datas embaralhadas: qui-quadrado 6,8, **p = 0,34** (sem diferença do acaso).
- Séries ASTRO8 (IGUAL, OPOSTO, ESPELHO, VIZINHO, PROPRIO, NATAL, MARKOV): acerto médio 0,586–0,606 por palpite × 0,600 do acaso (|z| ≤ 1,1).
- Natal real × natais falsos: o natal da Mega não fica mais perto dos resultados que outros "nascimentos".
Leitura honesta: nesta base, a astronomia das 08:00 não mostrou sinal. O módulo segue rodando a cada concurso novo e
registra qualquer mudança nas descobertas (reserva e futuro).

## A confirmar com o Doug
08:00 vs 20:00 · critério do mapa de cada signo · planetas/ângulos · janelas · fórmula da reflexão · tolerâncias.
