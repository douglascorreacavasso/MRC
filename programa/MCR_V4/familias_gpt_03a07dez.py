# -*- coding: utf-8 -*-
"""Famílias MCR que faltavam da conversa do GPT/Codex de 03/12 a 07/12 (Claude, 07/12/2026, pedido do doug:
"atualize os dados do MCR com base na conversa GPT... todos têm que ser considerados e colocados no programa").

Autoria: os cálculos foram feitos pelo GPT/Codex (ferramentas/mcr_*.py, resultados em RODADA_CONTINUA_03DEZ,
FABRICA_100MIL_04DEZ e SIGNO_SORTE_HOLDOUT10_06DEZ). Este arquivo só LÊ os resultados guardados e registra cada um
no caderno do MCR com o estado da política de pistas (CONFIG/politica_pistas_fantasmas_v1.json):
nova, promissora, fantasma_pendente, confirmada, contradita_sem_apagar. Nenhuma pista é apagada.
Regra de promoção (do próprio GPT): só vira regra depois de vencer a linha do acaso em 3 testes futuros congelados.
"""
import json, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIG = os.path.join(BASE, "SIGNO_SORTE_HOLDOUT10_06DEZ")


def _ler(*partes):
    p = os.path.join(BASE, *partes)
    if not os.path.isfile(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _estado(real, base, piorou_e_contradiz=True):
    """Estado pela política: melhor que a linha de base = promissora; igual = nova; pior = contradita (sem apagar)."""
    if real is None or base is None:
        return "nova"
    if real > base + 1e-9:
        return "promissora"
    if real < base - 1e-9 and piorou_e_contradiz:
        return "contradita_sem_apagar"
    return "nova"


def _anotar(cad, h):
    h.setdefault("passou", False)
    h.setdefault("autoria", "cálculo GPT/Codex; registro no MCR pelo Claude 07/12")
    if not cad.ja(h["id"]):
        cad.anotar(h)
    return [h]


def rodar_10mil(d, cad, corte):
    r = _ler("RODADA_CONTINUA_03DEZ", "RESULTADO_ATUAL.json")
    if not r:
        return []
    f = r.get("desempenho_regra_final", {})
    h = dict(id="gpt_10mil_ataques:03dez", familia="gpt_10mil_ataques",
             o_que="10 mil ataques matemáticos (fantasma da soma, primos, quentes/frios, ecos, resíduos, operações complexas) com treino/validação/teste",
             treino_top6=f.get("treino_top6"), validacao_top6=f.get("validacao_top6"), teste_top6=f.get("teste_top6"), teste_top20=f.get("teste_top20"),
             linha_acaso=dict(top6=0.6, top20=2.0), estado=_estado(f.get("teste_top6"), 0.6),
             nota="validação bonita (0,82) não generalizou no teste (0,60 = acaso).")
    return _anotar(cad, h)


def rodar_fabrica_100mil(d, cad, corte):
    r = _ler("FABRICA_100MIL_04DEZ", "RESUMO.json")
    if not r:
        return []
    rc = r.get("receitas", {})
    h = dict(id="gpt_fabrica_100mil:04dez", familia="gpt_fabrica_100mil",
             o_que="catálogo 2.708 itens existentes + 401 métodos novos (probabilidade, séries, bolsa, ML, grafos) + 100 mil receitas causais (DSL)",
             receitas=rc.get("gravadas"), espaco=rc.get("espaco_combinatorio"), estado="nova",
             nota="receitas criadas e consultáveis; não executadas uma a uma (estado candidata_nao_comprovada).")
    return _anotar(cad, h)


def rodar_500mil(d, cad, corte):
    r = _ler("FABRICA_100MIL_04DEZ", "PASSO4_5_500MIL", "RESULTADO_RESUMIDO.json")
    if not r:
        return []
    h = dict(id="gpt_500mil_graus2a4:04dez", familia="gpt_500mil_graus2a4",
             o_que="500 mil fórmulas de 2º, 3º e 4º grau (calendário, massas, centro, inércia, entropia) sobre 3.093 concursos",
             formulas=r.get("formulas"), passaram_funil=r.get("passaram_funil"),
             por_grau=[dict(grau=g.get("grau"), funil=g.get("passaram_funil")) for g in r.get("por_grau", [])],
             estado="promissora",
             nota="padrão estável = regressão à média da soma/amplitude/inércia (prevê a direção da soma, não as 6 dezenas); 4º grau sumiu fora da amostra.")
    return _anotar(cad, h)


def rodar_signos_holdout10(d, cad, corte):
    r = _ler("SIGNO_SORTE_HOLDOUT10_06DEZ", "RESULTADO.json")
    if not r:
        return []
    m = r.get("modelos_holdout10", {})
    s = r.get("significancia_holdout", {})
    a = m.get("astral_signo", {})
    h = dict(id="gpt_signo_sorte_holdout10:06dez", familia="gpt_signo_sorte_holdout10",
             o_que="signo de maior sorte por concurso (mapa do sorteio × 12 signos), períodos e microperíodos, holdout dos 10 últimos",
             astral_top6=a.get("teste_top6"), astral_top20=a.get("teste_top20"),
             numerico_top6=m.get("numerico", {}).get("teste_top6"), combinado_top6=m.get("combinado", {}).get("teste_top6"),
             p_9_ou_mais=s.get("p_9_ou_mais_por_acaso"), p_24_ou_mais=s.get("p_24_ou_mais_por_acaso"),
             estado=_estado(a.get("teste_top6"), 0.6),
             nota="pista principal ativa (9 acertos em 10 jogos contra 6 esperados); juntar com o numérico piorou.")
    return _anotar(cad, h)


def rodar_cascata(d, cad, corte):
    r = _ler("SIGNO_SORTE_HOLDOUT10_06DEZ", "FANTASMAS_CASCATA", "RESULTADO_FANTASMAS.json")
    if not r:
        return []
    h = dict(id="gpt_fantasmas_cascata:06dez", familia="gpt_fantasmas_cascata",
             o_que="Sol/Lua/MC/ASC/Júpiter/Vênus/Fortuna/Nodo e opostos, pares, soma/diferença/ponto médio, cascata, peso 1,75 no mais forte",
             holdout_acertos=r.get("holdout_acertos_total"), base_acertos=9, estado="contradita_sem_apagar",
             nota="sozinha caiu de 9 para 5; fica como corretor residual, nunca como substituta.")
    return _anotar(cad, h)


def rodar_corretor_profundo(d, cad, corte):
    r = _ler("SIGNO_SORTE_HOLDOUT10_06DEZ", "FANTASMAS_CORRETOR_PROFUNDO", "RESULTADO.json")
    if not r:
        return []
    ho = r.get("holdout", {})
    h = dict(id="gpt_corretor_residual:06dez", familia="gpt_corretor_residual",
             o_que="corretor residual (20% de influência fantasma) por cima da receita astral; interação mais persistente: ponto médio Lua+Nodo oposto",
             principal=ho.get("principal_total"), corrigido=ho.get("corrigido_total"),
             estado=_estado(ho.get("corrigido_total"), ho.get("principal_total")),
             nota="não piorou e não recuperou faltantes; alvo: quando ativar Lua+Nodo oposto.")
    return _anotar(cad, h)


def rodar_piramides(d, cad, corte):
    """Pirâmide de Três (positivo → oposto → origem exata), V1 a V4 e cobertura multiversões."""
    saida = []
    p1 = _ler("SIGNO_SORTE_HOLDOUT10_06DEZ", "PIRAMIDE_TRES", "RESULTADO.json")
    if p1:
        saida += _anotar(cad, dict(id="gpt_piramide_tres:v1", familia="gpt_piramide_tres",
                                   o_que="positivo → oposto → origem exata (grau, soma, diferença, ponto médio de 8 pontos)",
                                   faltantes=52, com_origem=48, origens_por_faltante=2.02, holdout_top6="9→8", estado="fantasma_pendente",
                                   nota="rastreia a origem de 48/52 faltantes; problema agora é escolher antes qual das ~2 origens está ativa."))
    p2 = _ler("SIGNO_SORTE_HOLDOUT10_06DEZ", "PIRAMIDE_TRES_V2", "RESULTADO.json")
    if p2:
        saida += _anotar(cad, dict(id="gpt_piramide_tres:v2", familia="gpt_piramide_tres", o_que="V2: fantasma 0,35, Bayes 0,05, 3 trocas",
                                   holdout_top6="9→9", holdout_top20="24→26", estado="promissora",
                                   nota="trocou um correto por outro correto; demais trocas erro por erro."))
    p3 = _ler("SIGNO_SORTE_HOLDOUT10_06DEZ", "PIRAMIDE_TRES_V3_ESTAVEL", "RESULTADO.json")
    if p3:
        ho = p3.get("holdout", {})
        saida += _anotar(cad, dict(id="gpt_piramide_tres:v3", familia="gpt_piramide_tres", o_que="V3 estável: 4 blocos + penalidade de oscilação",
                                   holdout_top6=f'{ho.get("principal6")}→{ho.get("v3_6")}', holdout_top20=f'{ho.get("principal20")}→{ho.get("v3_20")}',
                                   estado=_estado(ho.get("v3_20"), ho.get("principal20"))))
    p4 = _ler("SIGNO_SORTE_HOLDOUT10_06DEZ", "PIRAMIDE_V4_HISTORICO_COMPLETO", "RESULTADO.json")
    if p4:
        ho = p4.get("holdout", {})
        saida += _anotar(cad, dict(id="gpt_piramide_tres:v4", familia="gpt_piramide_tres", o_que="V4: histórico completo 1–3095, 8 blocos",
                                   holdout_top6=f'{ho.get("principal6")}→{ho.get("v4_6")}', holdout_top20=f'{ho.get("principal20")}→{ho.get("v4_20")}',
                                   estado=_estado(ho.get("v4_6"), ho.get("principal6"))))
    pc = _ler("SIGNO_SORTE_HOLDOUT10_06DEZ", "PIRAMIDE_COBERTURA_MULTIVERSOES", "RESULTADO.json")
    if pc:
        ho = pc.get("holdout_3085_3094", {})
        melhor = max(ho.items(), key=lambda kv: kv[1].get("media", 0)) if ho else (None, {})
        saida += _anotar(cad, dict(id="gpt_piramide_cobertura:multiversoes", familia="gpt_piramide_tres",
                                   o_que="18 versões de cobertura (20 e 36: comitê, consenso, diversidade, recente, seletores, regime astral)",
                                   melhor_versao=melhor[0], melhor_media=melhor[1].get("media"), fechamentos6=melhor[1].get("fechamentos6"),
                                   linha_acaso=dict(g20=2.0, g36=3.6), estado="promissora" if melhor[1].get("media", 0) > 3.6 else "nova",
                                   nota="36_diversidade e 36_seletor_global: média 4,1 e um 6/6 em 10 concursos (amostra pequena)."))
    return saida


def rodar_fusao_preservadora(d, cad, corte):
    r = _ler("SIGNO_SORTE_HOLDOUT10_06DEZ", "FUSAO_PRESERVADORA", "RESULTADO.json")
    if not r:
        return []
    ho = r.get("holdout", {})
    g20 = ho.get("20", {}); g36 = ho.get("36", {})
    h = dict(id="gpt_fusao_preservadora:07dez", familia="gpt_fusao_preservadora",
             o_que="fusão que preserva os números de cada grupo forte antes de cortar para 20 e 36",
             media20=g20.get("media"), media36=g36.get("media"), fecha36=g36.get("fecha6"),
             estado=_estado(g20.get("media"), 2.0), nota="registrada para comparação com a fusão histórica e a prospectiva.")
    return _anotar(cad, h)
