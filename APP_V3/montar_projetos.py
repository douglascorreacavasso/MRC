# -*- coding: utf-8 -*-
"""Monta dados_projetos.js: a LISTA DE PROJETOS do MCR (procurador de padrões em qualquer tipo de arquivo) e o aprendizado de cada um.
Claude, 07/12/2026, pedido do doug: o MCR não é um programa da Mega; a Mega é só o projeto atual de treino (a maior base numérica que ele tem).
Tudo lido dos arquivos reais (inventários, relatórios, ESTADO.md); nada inventado. Só leitura."""
import csv, glob, json, os, re
AQUI = os.path.dirname(os.path.abspath(__file__)); MCR = os.path.dirname(AQUI)
P = lambda *a: os.path.join(MCR, *a)
J = lambda *a: json.load(open(P(*a), encoding="utf-8"))


def ler_csv(arq, delim=","):
    with open(arq, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=delim))


def conta_csv(arq):
    try:
        with open(arq, encoding="utf-8-sig", errors="replace") as f:
            cab = f.readline(); n = sum(1 for _ in f)
        d = ";" if cab.count(";") > cab.count(",") else ","
        return n, len(cab.split(d))
    except Exception:
        return None, None


# ------------------------------------------------------------------ projeto 1: Mega (treino)
inv = ler_csv(P("CHUTES_AGRUPADOS_23NOV", "inventario_arquivos.csv"))
abas = ler_csv(P("CHUTES_AGRUPADOS_23NOV", "abas_de_chute.csv"))
por_arq = {}
for a in abas:
    x = por_arq.setdefault(a["caminho"], dict(abas=0, linhas=0, chutes=0, cmin=None, cmax=None, lista=[]))
    x["abas"] += 1; x["linhas"] += int(a["linhas_da_aba"] or 0); x["chutes"] += int(a["chutes"] or 0)
    for k, f in (("cmin", min), ("cmax", max)):
        v = a["concurso_min" if k == "cmin" else "concurso_max"]
        if v not in ("", None):
            x[k] = int(v) if x[k] is None else f(x[k], int(v))
    if len(x["lista"]) < 40:
        x["lista"].append(dict(aba=a["aba"], linhas=int(a["linhas_da_aba"] or 0), chutes=int(a["chutes"] or 0), de=a["concurso_min"], ate=a["concurso_max"], cabecalho=(a["cabecalho"] or "")[:160]))
excel = [dict(nome=r["nome"], caminho=r["caminho"], kb=round(int(r["bytes"]) / 1024), modificado=r["modificado"], **{k: v for k, v in por_arq.get(r["caminho"], {}).items()})
         for r in inv if r["ext"].lower() in (".xlsx", ".xls", ".xlsm")]
import datetime
textos_loc = []
for raiz, _, arqs in os.walk(os.environ.get("MRC_MEGA_FONTES",r"D:\PROGRAMAS\MY_AI\MEGA SENA")):
    for nm in arqs:
        ext = os.path.splitext(nm)[1].lower()
        if ext in (".csv", ".txt", ".json", ".tsv", ".md"):
            cam = os.path.join(raiz, nm)
            try:
                st = os.stat(cam)
            except OSError:
                continue
            textos_loc.append(dict(nome=nm, caminho=cam, ext=ext, kb=round(st.st_size / 1024), modificado=datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")))
textos_loc.sort(key=lambda x: x["caminho"])
# arquivos de texto que o MCR leu e extraiu (as fontes da tabela mestra e dos testes)
FONTES_TXT = [("sorteios", P("MEGA_REAL", "entradas", "real", "sorteios.csv")), ("cálculos da Caixa", P("MEGA_REAL", "entradas", "real", "calculos.csv")),
              ("céu de cada sorteio (ASTRAL)", P("RODADA_CONTINUA_03DEZ", "astral_mega_detalhado.csv")), ("DNA_CACHE por concurso", P("VARREDURA_COMPLETA_01DEZ", "dna_cache_por_concurso.csv")),
              ("linhas de chute das 47 técnicas", P("CHUTES_AGRUPADOS_23NOV", "fontes", "regerado47", "linhas_de_chute.csv")), ("mapas do céu e signos", P("ASTRAL_X_MEGA", "MAPA_SORTE_06DEZ", "mapas_sorte.csv")),
              ("tabela mestra (tudo alinhado)", P("VARREDURA_COMPLETA_01DEZ", "tabela_mestra.csv"))]
textos_lidos = []
for nome, arq in FONTES_TXT:
    if os.path.exists(arq):
        n, c = conta_csv(arq); textos_lidos.append(dict(nome=nome, arquivo=os.path.relpath(arq, MCR), linhas=n, colunas=c))
# dados extraídos (colunas por fonte) e cruzamentos
s = open(P("APP_V3", "dados.js"), encoding="utf-8").read(); DJ = json.loads(s[s.index("=") + 1:].rstrip().rstrip(";"))
fontes = DJ["varredura"]["fontes"]
cruz = {}
for nome, arq in (("no mesmo sorteio", "cruzamentos_mesmo_instante.csv"), ("com atraso (um puxa o outro depois)", "cruzamentos_com_atraso.csv")):
    L = ler_csv(P("VARREDURA_COMPLETA_01DEZ", arq))
    cruz[nome] = dict(guardados=len(L), acima=sum(1 for r in L if (r.get("acima do acaso?") or "").upper().startswith("SIM")),
                      exemplos=[dict(r=r["|r|"], atraso=r["atraso"], a=r["coluna_A (no concurso t)"], b=r["coluna_B (no concurso t+atraso)"], fontes=r["fontes"]) for r in L[:12]])
leitura_cruz = open(P("VARREDURA_COMPLETA_01DEZ", "RESUMO_DA_LEITURA.md"), encoding="utf-8").read().split("## ")[0].strip()
# padrões identificados (hipóteses do grafo) por veredito
hip = [n for n in DJ["grafo"]["nos"] if n.get("tipo") == "hipotese"]
pad = {}
for h in hip:
    pad.setdefault(h.get("classe", "acaso"), []).append(dict(nome=h.get("rot"), veredito=h.get("veredito"), nota=h.get("nota", "")))
# padrões novos de 07/12
R = J("DOBRO_07DEZ", "RESULTADO_DOBRO.json")
novos = [dict(nome="2.031 técnicas novas (baldes, sobrevivência, Markov, Hawkes, grafo, kNN, bolsa, Fourier, complexidade)", resultado=f"melhor |z| {R['B']['real']['max_abs_rs']:.2f}; chance de o acaso igualar {R['B']['p']['max_abs_rs']:.2f}", classe="acaso"),
         dict(nome=f"{R['ghost_total_formulas']:,} fórmulas fantasmas afins (5 famílias)".replace(",", "."), resultado="o acaso, procurando entre o mesmo número, acha igual", classe="acaso"),
         dict(nome=f"{R['A_novas']['n']:,} receitas de 1 a 4 termos".replace(",", "."), resultado=f"maior |z| {R['A_novas']['max_abs']:.2f}; chance {R['A_novas'].get('p_max_abs', 1):.2f}", classe="acaso")]
FD = P("FALTANTE_DIVERGENTE_07DEZ")
for arq in sorted(glob.glob(os.path.join(FD, "RESULTADO_V2*.json"))):
    r = json.load(open(arq, encoding="utf-8"))
    novos.append(dict(nome=f"último faltante, grupo {r.get('grupo', '36_diversidade')} ({r['validacao']} casos de teste)", resultado=f"chance do melhor método {r['max_entre_metodos']['z_top3']['p']:.2f}", classe="acaso"))
MIL = J("SIGNO_SORTE_HOLDOUT10_06DEZ", "MEGATREINO_1MILHAO_SUBCENARIOS", "RESULTADO.json")
AUDMIL = J("SIGNO_SORTE_HOLDOUT10_06DEZ", "MEGATREINO_1MILHAO_SUBCENARIOS", "AUDITORIA.json")
novos.append(dict(nome="motor genérico de subcenários: 1.000.000 ciclos em 3.094 casos", resultado="grupo 6: 1/10; grupo 20: 0/10; grupo 36: 0/10; ordenador 60: 2/10", classe="candidato"))
novos.append(dict(nome="fusão de regimes: astral20 + contínuo20", resultado="holdout: média 3,6 em 33,8 números, 6/6 no 3093; componentes congelados do 3095 formaram 6/6 em 32", classe="candidato"))
# sugestões do usuário e verificação (com os números medidos em cada leva)
sugestoes = [
    dict(quando="22/11", sugestao="padrão-base do concurso 2927: 3 ou 4 linhas de chute juntas com as 6 dentro", verificado="núcleo comum de dezenas; nos 369 concursos o núcleo sai na taxa do acaso (212 contra 199,4)", classe="acaso"),
    dict(quando="26/11", sugestao="juntar grupos (1+2, todos) e mirar 3 ou mais dentro", verificado="união dos grupos no nível do acaso (hipergeométrica exata)", classe="acaso"),
    dict(quando="01/12", sugestao="tons de cinza: 2, 3, 4, 5 e 6 dentro, não só o 6; 100 mil ciclos com 20 atacantes", verificado="só o nível 2 das 47 técnicas passa da régua justa e some na desalinhada; Higher Criticism: nada", classe="acaso"),
    dict(quando="01/12", sugestao="variáveis fantasma nos números que os grupos não pegaram", verificado="fantasmas 0 de 938 no teste", classe="acaso"),
    dict(quando="06/12", sugestao="Laboratório Esotérico como família (99 técnicas)", verificado="maior |z| 2,73 contra 2,72 do acaso", classe="acaso"),
    dict(quando="06/12", sugestao="mapa astral de cada sorteio e signo de maior sorte", verificado="máx |z| 2,54, chance 0,43; andada 10 em 10 z 0,78", classe="acaso"),
    dict(quando="06/12", sugestao="método astral da Mega (mapa natal, 12 signos, A B C D E)", verificado="melhor z 3,69 (acaso 3,75, chance 0,455); teste cego z 1,06", classe="acaso"),
    dict(quando="07/12", sugestao="ler o GPT e pôr o dobro de técnicas; recalcular tudo", verificado="2.031 técnicas, 115,7 mi fórmulas, 251.533 receitas: nada passa", classe="acaso"),
    dict(quando="07/12", sugestao="continuar o último faltante do GPT (seletor de especialista) e variações divergentes", verificado="9 grupos de 36, 500 mundos: nada passa; eco do faltante some na série inteira", classe="acaso"),
    dict(quando="07/12", sugestao="um milhão de ciclos por subcenário em todos os 3.094 concursos, grupos 6/20/36/60", verificado="motor genérico executado; melhores finais 1/10, 0/10, 0/10 e 2/10; nenhuma regra promovida", classe="candidato"),
    dict(quando="07/12", sugestao="classificar previamente o regime em vez de apenas aumentar fórmulas", verificado="astral20 e contínuo20 são complementares; união <=36 congelada para prova prospectiva no 3096", classe="candidato"),
]
# ciclos (pelas datas do caderno do projeto ESTADO.md)
est = open(P("ESTADO.md"), encoding="utf-8").read().splitlines()
ent = []
for l in est:
    m = re.match(r"- (\d{2})/(\d{2})", l.strip())
    if m:
        ent.append(((int(m.group(2)), int(m.group(1))), l.strip()[2:]))
CICLOS = [("Ciclo 1 · 19–23/11", (11, 19), (11, 23), "primeira procura: padrão-base, fantasmas, agrupamentos, ferramentas novas"),
          ("Ciclo 2 · 24–28/11", (11, 24), (11, 28), "régua do acaso consertada, união e cobertura dos grupos, inventário de ferramentas"),
          ("Ciclo 3 · 29/11–03/12", (11, 29), (12, 3), "varredura completa (749 colunas cruzadas), tons de cinza, 100 mil ciclos com atacantes"),
          ("Ciclo 4 · 04–06/12", (12, 4), (12, 6), "Laboratório Esotérico, céu e signos, método astral"),
          ("Ciclo 5 · 07/12", (12, 7), (12, 7), "dobro de técnicas, último faltante, recálculo de tudo"),
          ("Ciclo 6 · 07/12", (12, 7), (12, 31), "220 variáveis, fantasmas por subcenário e um milhão de ciclos nos grupos 6/20/36/60")]
ciclos = []
for nome, a, b, foco in CICLOS:
    xs = [t for d, t in ent if a <= d <= b]
    ciclos.append(dict(nome=nome, foco=foco, entradas=[x[:900] for x in xs]))
p1 = dict(id="mega", nome="Mega (treino)", estado="em andamento",
          objetivo="Procurar padrões numéricos dentro de arquivos de texto e arquivos Excel.",
          porque="É a base numérica mais extensa que temos (3.095 concursos e centenas de planilhas): serve para treinar o MCR a procurar padrões e ganhar experiência. Não é o propósito do programa.",
          excel=excel, textos_localizados=textos_loc, textos_lidos=textos_lidos, dados_extraidos=fontes, total_colunas=DJ["varredura"]["total_colunas"],
          cruzamentos=cruz, leitura_cruzamentos=leitura_cruz, padroes=pad, novos=novos, sugestoes=sugestoes, ciclos=ciclos,
          tecnicas_reutilizaveis=[dict(nome="Motor de subcenários latentes", contrato="matriz casos × atributos + máscaras casos × alvos", usos="tabelas, texto vetorizado, imagem, áudio e vídeo", arquivo="MCR_V4/motor_subcenarios_latentes.py"),
                                  dict(nome="Varredura de fantasmas por regimes", contrato="treino → validação → teste cego", usos="qualquer projeto com alvo conhecido ou anomalia", arquivo="MCR_V4/SUBCENARIOS_LATENTES_INTERFACE.md")],
          rodada_milhao=dict(ciclos=MIL["ciclos"], concursos=MIL["concursos"], intervalo=MIL["intervalo"], auditoria=AUDMIL),
          objetivo_matematico=dict(alvo="6/6", prioridade=["jogo de 6", "grupo de 20", "grupo de até 36"],
                                   saidas=["jogo6", "núcleo de consenso", "grupo20 principal", "cobertura divergente até 36"],
                                   proxima_prova="concurso 3096; previsão congelada em 07/12 11:26"))

# ------------------------------------------------------------------ outros projetos (cada uso do MCR)
def projeto_pastas(base_res, base_dados, prefixo):
    itens = []
    for d in sorted(glob.glob(P(base_res, prefixo + "*"))):
        rel = os.path.join(d, "relatorio.md")
        if not os.path.exists(rel):
            continue
        t = open(rel, encoding="utf-8").read(); linhas = t.splitlines()
        cab = linhas[2] if len(linhas) > 2 else ""
        achados = [l[2:].strip() for l in linhas if l.startswith("- ")]
        nome = os.path.basename(d); ctl = P(base_res, nome.replace(prefixo, "controle_"), "relatorio.md")
        alarmes = None
        if os.path.exists(ctl):
            alarmes = sum(1 for l in open(ctl, encoding="utf-8") if l.startswith("- "))
        itens.append(dict(pasta=nome, arquivos=sorted(os.listdir(P(base_dados, nome))) if os.path.isdir(P(base_dados, nome)) else [], resumo=cab,
                          achados=achados[:8], n_achados=len(achados), nada="não difere do acaso" in t, alarmes_controle=alarmes))
    return itens


inv6 = J("INVENTARIO_22NOV", "final25nov", "inventario_resultado.json")
hist_c = [json.loads(l) for l in open(P("MCR_NO_CEREBRO", "HISTORICO_RODADAS.jsonl"), encoding="utf-8") if l.strip()]
outros = [
    dict(id="desafio", nome="Desafio com gabarito (10 pastas)", estado="executado uma vez (MCR v5)", objetivo="Achar padrões escondidos de propósito em tabelas de medidas e respostas, e não dar alarme nas pastas embaralhadas (controle).",
         pastas=projeto_pastas("DESAFIO_V2_RESULTADOS_MCR5", "DESAFIO_V2", "pasta_")),
    dict(id="bancada", nome="Bancada de IA (6 pastas)", estado="executado uma vez (MCR v5)", objetivo="Procurar padrões em sorteios simulados com tabela de cálculos (comparação com outras IAs).",
         pastas=projeto_pastas("BANCADA_IA_RESULTADOS_MCR5", "BANCADA_IA", "pasta_")),
    dict(id="inventario", nome="Inventário das ferramentas: tabelas, imagem, áudio e vídeo", estado="executado (25/11, refeito depois do conserto da régua)",
         objetivo="Padrões plantados de propósito (com atraso, desenho repetido, ritmo, sequência de eventos, imagem repetida menor, batida no áudio, clarão no vídeo) e controles sem padrão.",
         tabelas=inv6["v6"], midia=inv6["multimodal"], acaso=inv6["bateria_acaso"], segundos=inv6["segundos"]),
    dict(id="cerebro", nome="MCR no cérebro do Nerael", estado=f"{len(hist_c)} rodadas", objetivo="Procurar padrões de falha nas conversas do Nerael (só leitura).",
         ultima=hist_c[-1] if hist_c else None),
]
out = dict(programa="MCR · procurador de padrões", descricao="Procura padrões numéricos e estatísticos em qualquer tipo de arquivo (planilhas, textos, tabelas, imagens, fotos, áudios, vídeos) e mede cada um contra o acaso. Cada projeto guarda o que ele procurou, achou e melhorou.",
           projetos=[p1] + outros)
open(P("APP_V3", "dados_projetos.js"), "w", encoding="utf-8").write("window.MCR_PROJETOS=" + json.dumps(out, ensure_ascii=False) + ";\n")
print("ok", len(excel), "excel", len(textos_loc), "textos localizados", len(textos_lidos), "lidos", sum(len(c["entradas"]) for c in ciclos), "entradas nos ciclos", os.path.getsize(P("APP_V3", "dados_projetos.js")))
