<!-- PLANO-MELHORIAS-2026-12-21 -->
# STATUS — MRC — procurador de padrões (generalista, volume grande)

**Status oficial:** ATIVO
**Atualizado em:** 21/12/2026 (plano de melhorias consolidado)

**Prioridade no plano:** Etapa 1 (backup) e etapa 4 (saída padronizada)

## Checklist (lista fechada — sem feature nova no meio)

- [ ] Snapshot: subir a versão local 0.1.20 em branch/tag `snapshot-2026-12` (sem refatorar antes)
- [ ] NÃO fundir com o MRCF — os dois são complementares
- [ ] Padronizar o formato de saída igual ao MRCF: `tipo_entrada`, `tamanho_amostra`, `confianca`, `padroes_achados`, `origem`, `data`
- [ ] Gerar um relatório comparativo MRC × MRCF sobre a mesma base, registrando divergências (evidência, não opinião)
- [ ] Documentar no README quando chamar o MRC (volume grande) e quando chamar o MRCF (pouco dado)

## Por quê

Complementaridade só funciona se o Nerael souber quando confiar no generalista e quando confiar no especialista em pouco dado. Código só no PC é o único risco que apaga meses de trabalho de uma vez.

<!-- EXECUCAO-2026-12-21 -->
## Execução 21/12/2026

- FEITO 21/12 (noite): descobertas no contrato `padroes-v1` — `descobertas.saida_padrao()`, `/api/descobertas?formato=padroes-v1` (sem o parâmetro, a resposta é igual à de antes) e botão "Baixar descobertas (padrão MRC/MRCF)" na tela Cálculos. Testado isolado. Os seus arquivos pendentes (cobertura_mega, patch_0121_*) não entram no commit.

---
Plano mestre: `DOCUMENTA-O-BASE/PLANO-MELHORIAS-2026-12.md`

## Atualização 0.1.34 — 27/12/2026
Formalização adaptativa, rede de ordenação e fila serial com etapas puladas explicitamente. Testes 17/17 motor e 7/7 interface candidata, ver [documentação](documentos/FORMALIZACAO-ADAPTATIVA-0.1.34.md). A homologação do instalador e a atualização local são registradas separadamente.
