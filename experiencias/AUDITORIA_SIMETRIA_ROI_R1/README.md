# MRC — simetria de ROI R1 (REPROVADO, experiência independente)

Novo domínio de medidas geométricas autorais, separado de sensores R1–R5 e MRCF. Fonte nativa MRC pinada em `ce4fd341542bab6da64bd7d338c7ef4d452856bb`. Não foi reexecutado nenhum experimento anterior. Teste da reflexão esquerda-direita em matrizes numéricas próprias (não fotografias, identificação ou imagens externas): a verdade de construção é verificada por reflexão exata da máscara local antes da aquisição; não é entregue aos seletores.

**Pré-registro congelado** antes da execução única: lock SHA256 `0d5a6a2b2249671fff5851f51a426d67a9c0d0b7b42acca11f520e94006ec4eb`. 7 seeds de calibração disjuntas, não contam resultado. 24 ID retangulares, 32 OOD curvos/degraus/gradiente/contraste baixo, 12 ambiguidades recorte/duplo/sem sinal. A chama correlação nativa `geometria_imagem.simetrias_espectro` no quadro; limiares de diagnóstico desta rodada, não classificador MRC anterior. B é controle forte: compensação de plano de fundo robusta, limiar adaptativo, maior componente e guardas de qualidade, IoU de reflexão do recorte. C combina a mesma informação com três limiares, estabilidade ROI e concordância da correlação nativa com IoU; conflitos/recortes abstêm. Relatórios separados de erro e cobertura. Sem adaptação de pesos.

| Grupo | A nativo bruto corretos/errados | B forte corretos/errados | C consenso corretos/errados |
|---|---:|---:|---:|
| ID 24 | 13/9 | 24/0 | 24/0 |
| OOD curvos 8 | 5/2 | 8/0 | 8/0 |
| OOD degraus 8 | 3/4 | 8/0 | 8/0 |
| OOD gradiente 8 | 4/2 | 7/1 | 6/0 |
| OOD contraste baixo 8 | 3/4 | 2/2 | 1/0 |
| Total válido 56 | 28/21 | 49/3 | 47/0 |
| Ambiguidades aceitas (12; menor é melhor) | 12 | 0 | 0 |

C reduz 3 erros de B a 0 e perde 5/56 aceitações (8,93 pontos percentuais); mas **23/32 OOD corretos <24 exigidos**, portanto não promove. B/C abstiveram em todas as ambiguidades. Nas válidas C teve 9 abstenções, B 4, A 7. Dois casos de gradiente recusados por ROI instável, sete de baixo contraste por validade divergente nos limiares. Não reajustar esses casos; eventual segunda hipótese precisará novos seeds.

O `proof.json` contém contagens por grupo e gate. Foram 226 chamadas MRC nativas (68 A +158 C), 0,616 s em execução única CPU1, NumPy2.3.5; cv2, GPU, modelos, dados reais não usados. Bytes de entrada inalterados. O grafo portátil foi **construído como recibo segregado** no schema `mimicry-experience-graph/1` e consultado pela API nativa **somente leitura** `consultar_grafo_mimetismo.load/query`: 1 lição reprovada e 68 evidências, treinamento falso. Não inserção em DB/grafo instalado.

## Transferência sem reexecutar

O checkpoint privado local contém 11 arquivos exatos (código pinado, prereg/lock, agregados, índice por seed e grafo), ZIP 33736 bytes SHA256 `115c611d0a8d5d4ef2eaec7fc305f3f6a071d7d8f6b7765141f73f979e57d3f0`, sem matrizes/pixels/mídia. `experience-index.json` SHA `91120799f5e8a3ecc3c86b4a9d9080df140b549d3d858144e11948c74c72aeb0`; `experience-graph.json` SHA `16ed7c4f47e883744d664b869a20a0fd6c022946047fbe4fa86de1b1e7391209`. Ler/verificar o arquivo para transferir a experiência; **não executar evaluate.py para transferir**. Publicação somente código e prova agregada, sem ZIP ou matrizes.

Caso seja necessário reproduzir voluntariamente em ambiente separado (não transferência), copie fontes EXATAS do commit pinado `programa/ferramentas/geometria_imagem.py` e `experiencias/consultar_grafo_mimetismo.py` para pasta `native/`; lock contém SHA; em pasta de QA nova `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B evaluate.py`. O holdout original não deve ser usado para calibrar nova variante. Sem modelo, treino, classificação geral, promoção ou instalação.
