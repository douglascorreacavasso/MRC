"""As 110 ideias calculadas em sequência (MRC 0.1.26).

Uma de cada vez, na ordem de `automatico/ideias_ordem.json` (ou na ordem padrão). O resultado é gravado depois de cada
uma: se o programa fechar no meio, continua da próxima. Concurso novo ou versão nova refaz a lista. O que depende de
internet ou de outro cálculo volta sozinho para a fila. As notas que apontam dezenas viram grupos para a previsão gravada
antes do sorteio (`legado/i110_proximo.json`), julgadas só pelo placar.
"""
import csv
import gc
import io
import json
import math
import os
import re
import threading
import time
import traceback

import numpy as np

try:
    from .ideias_nucleo import _imp, carregar, fdr, p2, portugues
except ImportError:
    from ideias_nucleo import _imp, carregar, fdr, p2, portugues

VERSAO = "0.1.26"
AREAS = ((1, "Suas 500 mil ideias"), (16, "Prêmio e pessoas"), (36, "Quântico e massas"), (48, "Períodos"), (56, "Astros"), (68, "Física do sorteio"),
         (75, "Aprendizado de máquina"), (87, "Fechamento de jogos"), (93, "Prova dos resultados"), (101, "Programa"))
TITULOS = dict(enumerate("""As 500.000 ideias viram conta
Tempo desde a última inclusão da dezena por cada motor
Dezena logo abaixo do corte
Ganho exclusivo da dezena no último bloco
Mudança de posição entre versões do motor
Dezena que fica no grupo sem uma família de sinais
Mudança na companhia do sorteio anterior
Erro de calibração fora do grupo de 36
Calendário real contra deslocado
Estabilidade com pequenas mudanças no horário astral
Posição prevista contra reconstituída
As 10 melhores receitas na previsão gravada
Grupos de 36 e 40
De 36 para 20 protegendo o consenso
No máximo duas trocas por concurso
Gerador de jogos pouco jogados
Nota de popularidade de um jogo
Mapa de pares e trios populares
Datas de aniversário
Desenhos no volante
Sequências e múltiplos
O povo repete ou foge do último sorteio
Mais sorteadas e atrasadas publicadas
Quanto será apostado no próximo
Chance de acumular
Quantos ganhadores esperar
Quanto volta por real apostado
Os melhores concursos para apostar
Estudo da Mega da Virada
Efeito do aumento de preço
Dois ou três sorteios por semana
Notícias e feriados longos
Onde saem os ganhadores
Dezenas do povo com prêmio recorde
Jogo de 6 ou de mais dezenas
Caminhada quântica com o povo como massa
Prêmio como gravidade
Várias caminhadas interferindo
Quântico contra clássico
Moeda quântica pelo dia
Emaranhamento de dezenas
Massa que se move
Gravidade entre vizinhas
Massa do atraso
Onda de apostas depois de um ganhador
Combinação de massas
Quântico contra o povo, gravado antes
Período próprio de cada dezena
Mudança de regime
Micro, mini e período juntos
Onda curta e onda longa
Mês, semana e dia do mês
Períodos que se repetem parecidos
Ciclo de cobertura das 60 dezenas
Distância entre repetições
Tabela astral sem data final
Astros sobre a soma, os pares e as faixas
Hora exata do sorteio
Lugar do sorteio no mapa do céu
Astros sobre o dinheiro
Combinações de três astros
Retrogradação e troca de signo
Lua por posição da dezena
Eclipses
Atividade do Sol
Clima no dia do sorteio
Quantos astros já foram testados
Bolas viciadas
Ordem de saída das bolas
Troca de lugar do sorteio
Peso e conjunto de bolas
Bolas em outras loterias
Simulador do globo
Laudos do sorteio
Em qual motor confiar agora
Peso dos motores pelo desempenho
Rede em grafo
Modelo de sequência
Fórmulas que evoluem
Regras simples de ler
Agrupar receitas parecidas
O modelo acha padrão plantado
Motores que erram diferente
Próxima hipótese criada sozinha
Grafo do que já foi aprendido
Técnicas do Machine_Learning_2
Fechamento de 20 dezenas
Garantia de quadra e quina
Custo de cada garantia
Fechamento com dezenas pouco jogadas
Pacote pelo seu orçamento
Limite de dezenas iguais entre jogos
Real, controle e reserva lado a lado
Todos os motores gravados antes do sorteio
Quantos sorteios faltam para provar
Séries fora do destaque
Padrão falso plantado todo mês
A mesma busca na Quina e na Lotofácil
Contagem de todas as tentativas
200 concursos nunca vistos
Aviso quando nada está calculando
Retomar a fila sozinho
Início com resultado e previsão
Fila que você ordena, com tempo
Ideia em texto vira cálculo
Reconhecer arquivo de outro projeto
Mais força com o PC parado
Relatório semanal
Placa de vídeo nas levas grandes
Buscador de padrões para outras tabelas""".split("\n"), 1))
INTERNET = (72, 98)                                          # por último: esperam a rede e baixam aos poucos
SEM_NOVIDADE_H, BAIXANDO_MIN = 6, 30


def area(n):
    return [nome for ini, nome in AREAS if ini <= n][-1]


def modulos():
    out = {}
    for m in ("ideias_aprendizado", "ideias_premio", "ideias_campo", "ideias_ceu", "fechamentos", "ideias_prova"):
        out.update(_imp(m).IDEIAS)
    out.update(IDEIAS)
    return out


def _ler(p, padrao):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


def _gravar(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_suffix(".tmp")
    t.write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8")
    t.replace(p)


def _md(e):
    return _imp("massas_quantico").Path(e.MEGA_DATA)


def _arq(e):
    return _md(e) / "automatico/ideias_110.json"


def estado(e):
    return _ler(_arq(e), {"ideias": {}})


def ordem(e):
    padrao = [n for n in TITULOS if n not in INTERNET] + list(INTERNET)
    minha = [n for n in _ler(_md(e) / "automatico/ideias_ordem.json", []) if n in TITULOS]
    return minha + [n for n in padrao if n not in minha]


def ordenar(e, lista):
    """104: a ordem que o usuário arrastou. O que faltar entra depois, na ordem padrão."""
    if not isinstance(lista, list) or any(not isinstance(n, int) or n not in TITULOS for n in lista) or len(set(lista)) != len(lista):
        raise ValueError("ordem inválida: use os números das ideias, sem repetir")
    _gravar(_md(e) / "automatico/ideias_ordem.json", lista)
    return {"ordem": ordem(e)}


def _ultimo_concurso(e):
    with (_md(e) / "entradas/real/sorteios.csv").open(encoding="utf-8-sig") as fh:
        return max(int(r["concurso"]) for r in csv.DictReader(fh, delimiter=";"))


def _falta(r, ate, agora=None):
    """True se a ideia precisa ser calculada (de novo)."""
    if not r or r.get("ate") != ate or r.get("versao") != VERSAO:
        return True
    return bool(r.get("repetir_em")) and (agora or time.time()) >= r["repetir_em"]


def pendentes(e):
    ate, R = _ultimo_concurso(e), estado(e)["ideias"]
    return [n for n in ordem(e) if _falta(R.get(str(n)), ate)]


def _pools(nome, M):
    o = np.argsort(-np.asarray(M, float)[-1], kind="stable")
    return {f"{nome}:{g}": sorted(int(x) + 1 for x in o[:g]) for g in (6, 20, 36)}


def calcular(e, so=None, log=print):
    ate = _ultimo_concurso(e)
    st = estado(e)
    fila = [n for n in ordem(e) if _falta(st["ideias"].get(str(n)), ate) and (so is None or n in so)]
    if not fila:
        return {"ja_calculadas": len(st["ideias"])}
    F = modulos()
    C = carregar(e)
    pasta = C["md"] / "automatico/ideias_notas"
    pasta.mkdir(parents=True, exist_ok=True)
    arq_p = C["md"] / "entradas/real/legado/i110_proximo.json"
    P = _ler(arq_p, {})
    P = P if P.get("concurso") == ate + 1 else {"concurso": ate + 1, "pools": {}}
    C["notas"] = {}
    for p in pasta.glob("*.npy"):
        x = np.load(p, allow_pickle=False)
        if x.shape == (C["n"] + 1, 60):                      # ideia já feita antes de o programa fechar
            C["notas"][p.stem] = x
    C["resultados"] = st["ideias"]
    t0, feitas, erros = time.time(), 0, 0
    for i, n in enumerate(fila):
        st.update(atual=n, titulo_atual=TITULOS[n], faltam=len(fila) - i, inicio=st.get("inicio") if i else time.strftime("%Y-%m-%d %H:%M:%S"), fim=None)
        _gravar(_arq(e), st)
        t = time.time()
        reg = {"titulo": TITULOS[n], "area": area(n), "ate": ate, "versao": VERSAO}
        try:
            r = F[n](C)
            for nome, M in (r.pop("proximo", None) or {}).items():
                M = np.asarray(M, np.float32)
                if M.shape == (C["n"] + 1, 60):
                    C["notas"][nome] = M
                    with (pasta / f"{nome}.tmp").open("wb") as fh:
                        np.save(fh, M)
                    (pasta / f"{nome}.tmp").replace(pasta / f"{nome}.npy")
                    P["pools"].update(_pools(nome, M))
            for nome, v in (r.pop("pools", None) or {}).items():
                P["pools"][f"{nome}:{len(v)}"] = sorted(int(x) for x in v)
            if r.pop("repetir", False):
                reg["repetir_em"] = time.time() + BAIXANDO_MIN * 60
            reg.update(veredito=r["veredito"], resumo=portugues(r["resumo"]), numeros=json.loads(json.dumps(r["numeros"], default=float)))
        except Exception as exc:
            sem = type(exc).__name__ == "SemDado"
            erros += not sem
            reg.update(veredito="esperando dado" if sem else "erro", resumo=portugues(str(exc)) or type(exc).__name__, numeros={}, repetir_em=time.time() + SEM_NOVIDADE_H * 3600)
            if not sem:
                reg["detalhe"] = traceback.format_exc()[-1500:]
                log(f"ideia {n} falhou: {exc!r}")
            velho = st["ideias"].get(str(n))
            if velho and velho["veredito"] not in ("erro", "esperando dado"):
                reg["resumo"] += " Último resultado: " + velho["resumo"]
        if reg["veredito"] == "na fila":
            reg["repetir_em"] = time.time() + 600
        reg.update(segundos=round(time.time() - t, 1), calculada_em=time.strftime("%Y-%m-%d %H:%M:%S"))
        st["ideias"][str(n)] = reg
        _gravar(arq_p, P)
        feitas += 1
        gc.collect()
        if ocioso_s() < 60:                                  # 107: com o PC em uso, dá um respiro entre uma conta e outra
            time.sleep(0.5)
    st.update(atual=None, titulo_atual=None, faltam=0, fim=time.strftime("%Y-%m-%d %H:%M:%S"), concurso=ate, segundos=round(time.time() - t0, 1))
    _gravar(_arq(e), st)
    log(f"110 ideias: {feitas} calculadas em {st['segundos']:.0f} s, {erros} erro(s)")
    return {"calculadas": feitas, "erros": erros, "segundos": st["segundos"], "palpites_para_o_proximo": len(P["pools"])}


def resumo(e):
    """O que a tela mostra: fila na ordem, tempo estimado, contagem por veredito e as 110 linhas."""
    st = estado(e)
    R = st["ideias"]
    try:
        ate = _ultimo_concurso(e)
    except (OSError, ValueError):
        ate = None
    med = float(np.median([r["segundos"] for r in R.values()])) if R else 2.0
    L, falta_s = [], 0.0
    for n in ordem(e):
        r = R.get(str(n), {})
        f = _falta(r, ate)
        s = r.get("segundos", med)
        falta_s += s if f else 0
        L.append({"n": n, "titulo": TITULOS[n], "area": area(n), "veredito": r.get("veredito", "na fila"), "resumo": r.get("resumo", ""), "segundos_previstos": round(s, 1), "falta": f, "calculada_em": r.get("calculada_em")})
    v = {}
    for x in L:
        v[x["veredito"]] = v.get(x["veredito"], 0) + 1
    return {"total": len(L), "calculadas": sum(not x["falta"] for x in L), "atual": st.get("atual"), "titulo_atual": st.get("titulo_atual"), "fim": st.get("fim"), "concurso": st.get("concurso"),
            "faltam_segundos": round(falta_s), "vereditos": v, "ideias": L}


# ------------------------------------------------------------------ painel: contexto guardado entre pedidos
_GUARDADO = {}
_TRAVA = threading.Lock()


def contexto(e):
    p = _md(e) / "entradas/real/sorteios.csv"
    k = (str(p), p.stat().st_mtime_ns)
    with _TRAVA:
        if _GUARDADO.get("k") != k:
            C = carregar(e)
            _imp("ideias_premio").povo(C)
            _GUARDADO.update(k=k, C=C)
        return _GUARDADO["C"]


def jogos(e, pedido):
    """Nota de um jogo, gerador, fechamento e pacote pelo orçamento, pedidos pela tela."""
    tipo = pedido.get("tipo")
    C = contexto(e)
    P = _imp("ideias_premio").povo(C)
    fe = _imp("fechamentos")
    if tipo == "nota":
        return P.nota(pedido["dezenas"])
    if tipo == "gerar":
        q = int(pedido.get("quantos", 10))
        if not 1 <= q <= 100:
            raise ValueError("Peça de 1 a 100 jogos")
        J = P.gerar(q, int(pedido.get("semente", 0)), max_iguais=2)
        return {"jogos": J, "custo": len(J) * float(C["preco"][-1]), "aviso": "São jogos que pouca gente faz: dividem menos o prêmio. A chance de acertar é a de qualquer jogo."}
    if tipo == "fechamento":
        cat = _ler(C["md"] / "automatico/fechamentos.json", {})
        if not cat:
            raise ValueError("Os fechamentos ainda estão sendo montados pela fila das 110 ideias")
        J = fe.aplicar(cat, pedido["dezenas"], int(pedido.get("garante", 4)))
        return {"jogos": J, "custo": len(J) * float(C["preco"][-1]), "aviso": "A garantia só vale se as seis sorteadas estiverem entre as suas dezenas."}
    if tipo == "orcamento":
        r = fe.orcamento(C, float(pedido["reais"]))
        return {**r, "aviso": "O pacote espalha os jogos para ter mais chance de alguma quadra. Em média, o que volta continua menor do que o apostado."}
    raise ValueError("Pedido desconhecido")


# ------------------------------------------------------------------ 101 a 110: programa
def ocioso_s():
    """Segundos sem mouse nem teclado (Windows). Fora dele, 0: trata como em uso."""
    if os.name != "nt":
        return 0.0
    try:
        import ctypes

        class Info(ctypes.Structure):
            _fields_ = [("tamanho", ctypes.c_uint), ("quando", ctypes.c_uint)]
        i = Info(ctypes.sizeof(Info), 0)
        if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(i)):
            return 0.0
        ctypes.windll.kernel32.GetTickCount.restype = ctypes.c_uint
        return ((ctypes.windll.kernel32.GetTickCount() - i.quando) & 0xFFFFFFFF) / 1000.0
    except (OSError, AttributeError):
        return 0.0


def situacao(e, auto=None):
    """101: está calculando? Se não, por quê e o que fazer."""
    auto = auto or {}
    J = e.jobs("mega")
    ativo = [s for s in J if s["state"] in ("executando", "iniciando") and time.time() - float(s.get("updated") or 0) < 300]
    st = estado(e)
    if ativo:
        s = ativo[0]
        nome = s.get("filename") or ("Leva " + str(s["leva"]) if s.get("leva") else "Cálculo")
        return {"calculando": True, "texto": f"Calculando {nome}: {100 * s['finished'] / max(1, s['total']):.0f}%".replace(".", ",")}
    if auto.get("rodando_agora"):
        if st.get("atual"):
            return {"calculando": True, "texto": f"Calculando a ideia {st['atual']} ({st['titulo_atual']}). Faltam {st['faltam']}."}
        et = [k for k, v in (auto.get("etapas") or {}).items() if v.get("fase") == "executando"]
        return {"calculando": True, "texto": "Cruzamento automático em andamento" + (f": {et[0].replace('_', ' ')}" if et else "") + "."}
    if auto.get("aviso"):
        return {"calculando": False, "texto": "Nada calculando: " + auto["aviso"] + ". Feche algum programa pesado; o MRC tenta de novo em 10 minutos."}
    if any(s["state"] == "erro" for s in J):
        s = next(s for s in J if s["state"] == "erro")
        return {"calculando": False, "texto": f"Nada calculando: {s.get('filename') or 'um cálculo'} parou com erro ({s.get('error') or 'sem detalhe'}). Abra a lista e clique em Retomar."}
    esp = [s for s in J if s["state"] in ("pronto", "pausado") and s.get("kind") != "ideias"]
    man = [s for s in esp if str(s.get("pause", "0")) == "1"]
    if man:
        return {"calculando": False, "texto": f"Nada calculando: {len(man)} cálculo(s) em pausa. Abra a lista e clique em Retomar."}
    if esp:
        return {"calculando": False, "tudo_certo": True, "texto": f"{len(esp)} cálculo(s) na fila. O próximo começa sozinho em até 10 minutos."}
    return {"calculando": False, "tudo_certo": True, "texto": "Tudo calculado até o último concurso. Quando sair resultado novo, o MRC recomeça sozinho."}


def inicio(e, auto=None):
    """103: último resultado, próxima previsão e situação, para a tela de início."""
    pm = _imp("previsao_mega")
    H, ids = pm._hist(e)
    arq = _md(e) / "automatico/previsoes.jsonl"
    u = pm._ultima_linha(arq)
    f = (u or {}).get("familias", {})
    k = next((x for x in ("ensemble:6",) if x in f), None)
    prox = {"concurso": u["concurso"], "data": u.get("data_alvo"), "dezenas": f.get(k), "grupo_de_20": f.get("ensemble:20"), "palpites": len(f), "gravada_em": u["gerado_em"]} if u and u["concurso"] > ids[-1] else None
    R = resumo(e)
    return {"ultimo": {"concurso": ids[-1], "dezenas": sorted(H[ids[-1]])}, "proxima": prox, "situacao": situacao(e, auto), "ideias": {k: R[k] for k in ("total", "calculadas", "vereditos", "faltam_segundos")}}


DADOS = {"dezenas sorteadas": r"dezena|numero|bola|sorte", "atraso": r"atras|sem sair|tempo desde", "frequência": r"frequen|mais sorteada|quente|fria", "dinheiro apostado": r"aposta|arrecad|dinheiro|volume",
         "prêmio e ganhadores": r"premio|ganhador|acumul|rateio", "astros": r"astro|lua|planeta|signo|sol |retrograd|eclipse|ascendente", "calendário": r"dia da semana|mes|feriado|data|calendario|virada",
         "popularidade": r"povo|popular|pouco jogad", "ordem de saída": r"ordem|primeira bola", "lugar do sorteio": r"cidade|lugar|local do sorteio", "clima": r"clima|chuva|temperatura|pressao"}
CONTAS = {"caminhada quântica": (r"quantic", (36, 38, 39)), "massas e gravidade": (r"massa|gravid", (42, 43, 46)), "períodos": (r"periodo|ciclo|repet|sazonal", (48, 50, 54)), "mudança de regime": (r"regime|mudanca|quebra", (49,)),
          "astros": (r"astro|lua|planeta|signo|eclipse", (57, 61, 62)), "rede neural e sequência": (r"rede|neural|lstm|transformer|sequencia", (77, 78)), "fórmula": (r"formula|equacao|razao|soma|multiplic", (79,)),
          "regra se/então": (r"\bse\b.*(entao|,)|regra", (80,)), "peso dos motores": (r"peso|confi|motor", (75, 76)), "popularidade e prêmio": (r"povo|popular|premio|ganhador|dividir", (16, 26, 27)),
          "fechamento": (r"fechament|garant|cobertura|desdobr", (87, 88)), "física das bolas": (r"bola|globo|vici|fisica", (68, 69)), "grupos": (r"grupo|36|40|20 dezenas", (13, 14))}


def ler_ideia(e, texto):
    """105: diz se a frase pode virar conta com os dados que existem, e com qual cálculo do MRC."""
    import unicodedata
    if not isinstance(texto, str) or not 8 <= len(texto.strip()) <= 4000:
        raise ValueError("Escreva a ideia em uma frase (de 8 a 4.000 letras)")
    t = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    d = [k for k, r in DADOS.items() if re.search(r, t)]
    c = [(k, ns) for k, (r, ns) in CONTAS.items() if re.search(r, t)]
    R = estado(e)["ideias"]
    lig = [{"n": n, "titulo": TITULOS[n], "veredito": R.get(str(n), {}).get("veredito", "na fila")} for n in dict.fromkeys(n for _, ns in c for n in ns)][:6]
    if d and c:
        s, m = "dá para calcular", "Os dados e o tipo de conta existem no MRC. Veja o que as ideias parecidas já mostraram."
    elif d:
        s, m = "falta dizer a conta", "Os dados existem. Diga o que comparar, por exemplo: “dezenas com mais de 20 concursos de atraso saem mais nos 3 seguintes”."
    elif c:
        s, m = "falta dizer o dado", "O tipo de conta existe. Diga sobre qual dado: dezenas, atraso, prêmio, apostas, astros, calendário ou lugar."
    else:
        s, m = "ainda não dá para calcular", "Não reconheci nem o dado nem a conta. Escreva o que acontece antes e o que você espera depois."
    p = _md(e) / "automatico/ideias_escritas.json"
    L = _ler(p, [])
    if not any(x["texto"] == texto.strip() for x in L):
        L.append({"texto": texto.strip(), "situacao": s, "quando": time.strftime("%Y-%m-%d %H:%M:%S")})
        _gravar(p, L[-1000:])
    return {"situacao": s, "mensagem": m, "dados": d, "contas": [k for k, _ in c], "ideias_parecidas": lig}


PROJETOS = {"RIP": r"\brip\b|halftone|\bicc\b|cmyk|meio.tom", "MOTRIZ": r"motriz|prova_de_fabrica|motor\.mjs", "ROBOFICINA": r"roboficina|servo|arduino|multimetro", "ORIGAMI": r"origami|vinco|dobradura|tsuru",
            "Fábrica de Regras ou Fórmulas": r"fabrica de (regras|formulas|receitas)|metacogn", "Bolsa de valores": r"\b(open|high|low|close|fechamento|abertura|ticker|ibov)\b"}


def reconhecer(nome, inicio_do_texto):
    """106: antes de importar, diz de onde o arquivo parece vir e o que fazer com ele."""
    import unicodedata
    t = str(inicio_do_texto or "")[:200000]
    b = "".join(c for c in unicodedata.normalize("NFD", (str(nome) + " " + t).lower()) if unicodedata.category(c) != "Mn")
    if re.search(r'"(calculos|formulas)"\s*:|"tipo"\s*:\s*"(catalogo_|cobertura)|"grade"\s*:|MRC_LEVA|"alvo"\s*:', t + str(nome)):
        return {"origem": "MRC", "acao": "importar", "mensagem": "Arquivo de cálculo do MRC."}
    achou = {k: len(re.findall(r, b)) for k, r in PROJETOS.items()}
    k = max(achou, key=achou.get)
    linhas = [x for x in t.splitlines() if x.strip()][:50]
    sep = max(";\t,", key=lambda s: sum(x.count(s) for x in linhas[:5]))
    tabela = len(linhas) > 5 and linhas[0].count(sep) > 0 and sum(x.count(sep) == linhas[0].count(sep) for x in linhas[1:-1] or [""]) > .8 * len(linhas[1:-1] or [""])
    if tabela:
        return {"origem": k if achou[k] else "tabela", "acao": "buscador", "mensagem": ("Parece uma tabela" + (f" do projeto {k}" if achou[k] else "") + ". Use o buscador de padrões para tabelas, no painel das 110 ideias.")}
    if achou[k]:
        return {"origem": k, "acao": "conferir", "mensagem": f"Parece ser do projeto {k}. O MRC guarda o texto como hipótese, mas não calcula sem fórmula."}
    return {"origem": "desconhecida", "acao": "importar", "mensagem": "Texto sem origem reconhecida: entra como lista de hipóteses."}


def _numero(x):
    x = x.strip().replace("R$", "").replace("%", "").replace(" ", "")
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+(,\d+)?|-?\d+,\d+", x):
        x = x.replace(".", "").replace(",", ".")
    try:
        v = float(x)
        return v if math.isfinite(v) else math.nan
    except ValueError:
        return math.nan


def buscar_em_tabela(texto, colunas_max=30, atrasos=(1, 2, 3, 5, 7, 10, 20)):
    """110: a busca do MRC em qualquer tabela no tempo. Cada linha é um momento, do mais antigo ao mais novo.

    Testa se a variação de uma coluna antecipa a variação da outra (ou dela mesma), e o dia da semana quando há data.
    Descobre em 70% das linhas e confere nos 30% finais. É pesquisa de padrões, não recomendação de compra ou venda.
    """
    from datetime import datetime
    if not isinstance(texto, str) or not texto.strip():
        raise ValueError("Tabela vazia")
    if len(texto) > 30_000_000:
        raise ValueError("Tabela acima de 30 milhões de letras")
    l0 = texto.lstrip("\ufeff").splitlines()
    sep = max(";\t,", key=lambda s: l0[0].count(s))
    R = list(csv.reader(io.StringIO("\n".join(l0)), delimiter=sep))
    cab, R = [c.strip() or f"coluna {i + 1}" for i, c in enumerate(R[0])], [r for r in R[1:] if len(r) == len(R[0])]
    if len(R) < 100:
        raise ValueError("São precisas ao menos 100 linhas completas")
    datas, cd = None, None
    for i in range(len(cab)):
        for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
            try:
                datas, cd = [datetime.strptime(r[i].strip()[:10], fmt) for r in R], i
                break
            except ValueError:
                continue
        if datas:
            break
    if datas:
        o = sorted(range(len(R)), key=lambda i: datas[i])
        R, datas = [R[i] for i in o], [datas[i] for i in o]
    V = {}
    for i, c in enumerate(cab):
        if i == cd or len(V) >= colunas_max:
            continue
        x = np.array([_numero(r[i]) for r in R])
        if np.isfinite(x).mean() < .9 or np.nanstd(x) == 0:
            continue
        ok = np.isfinite(x)
        x = np.interp(np.arange(len(x)), np.flatnonzero(ok), x[ok])
        # coluna que anda devagar (preço, saldo) vira variação; a que já oscila em torno de uma média fica como está,
        # porque a diferença de um ruído parece "voltar" no passo seguinte sem que exista padrão
        anda = np.corrcoef(x[:-1], x[1:])[0, 1] > .7
        d = (np.diff(np.log(x)) if (x > 0).all() else np.diff(x)) if anda else x[1:]
        if d.std() > 0:
            d = (d - np.median(d)) / (d.std() + 1e-12)
            V[("variação de " if anda else "valor de ") + c] = np.clip(d, -4, 4)
    if not V:
        raise ValueError("Nenhuma coluna numérica utilizável")
    n = len(R) - 1
    c = int(n * .7)
    L = []

    def par(nome, a, b):
        z = []
        for s in (slice(0, c - (n - len(a))), slice(c - (n - len(a)), None)):
            x, y = a[s], b[s]
            r = float(np.corrcoef(x, y)[0, 1]) if x.std() > 0 and y.std() > 0 else 0.0
            z.append((r, r * math.sqrt(len(x))))
        L.append({"padrao": nome, "correlacao": round(z[0][0], 3), "correlacao_na_reserva": round(z[1][0], 3), "z_descoberta": round(z[0][1], 2), "z_reserva": round(z[1][1], 2)})
    for a, x in V.items():
        for b, y in V.items():
            for k in atrasos:
                par(f"{a}, {k} linha(s) antes → {b}", x[:-k], y[k:])
    if datas and all((b - a).days <= 5 for a, b in zip(datas[:50], datas[1:51])):
        w = np.array([d.weekday() for d in datas[1:]])
        for k, nome in enumerate(("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")):
            if (w == k).sum() > 30:
                for b, y in V.items():
                    par(f"{nome}-feira → {b}" if k < 5 else f"{nome} → {b}", (w == k).astype(float), y)
    for r, q in zip(L, fdr([p2(r["z_descoberta"]) for r in L])):
        r["q"] = round(float(q), 4)
        r["confirmou"] = bool(q < .05 and r["z_descoberta"] * r["z_reserva"] > 0 and abs(r["z_reserva"]) > 1.96)
    L.sort(key=lambda r: (not r["confirmou"], -abs(r["z_descoberta"])))
    k = sum(r["confirmou"] for r in L)
    return {"linhas": len(R), "colunas": list(V), "testes": len(L), "confirmados": k, "achados": L[:40],
            "leitura": f"{len(L)} relações testadas, {k} se repetiram na reserva. Relação passada não garante o futuro e isto não é recomendação de investimento."}


def relatorio(e, forcar=False, dias=7):
    """108: uma página por semana, em texto simples."""
    p = _md(e) / "automatico/relatorio_semanal.md"
    if not forcar and p.is_file() and time.time() - p.stat().st_mtime < dias * 86400:
        return p.read_text(encoding="utf-8")
    R = resumo(e)
    I = inicio(e)
    L = [f"# MRC, relatório da semana ({time.strftime('%d/%m/%Y')})", "", f"Último concurso: {I['ultimo']['concurso']} ({' '.join(f'{x:02d}' for x in I['ultimo']['dezenas'])})."]
    if I["proxima"] and I["proxima"]["dezenas"]:
        L.append(f"Previsão gravada para o {I['proxima']['concurso']}: {' '.join(f'{x:02d}' for x in I['proxima']['dezenas'])}.")
    pl = _ler(_md(e) / "automatico/placar.json", {})
    L += [f"Previsões já conferidas: {pl.get('concursos_conferidos', 0)}.", "", f"## As 110 ideias: {R['calculadas']} calculadas", ""] + [f"- {k}: {v}" for k, v in sorted(R["vereditos"].items(), key=lambda x: -x[1])]
    for nome in [a for _, a in AREAS]:
        L += ["", f"## {nome}", ""] + [f"- {x['titulo']} ({x['veredito']}): {x['resumo']}" for x in R["ideias"] if x["area"] == nome and x["resumo"]]
    t = "\n".join(L) + "\n"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(t, encoding="utf-8")
    return t


def _pronta(texto, numeros=None, veredito="no programa"):
    return {"veredito": veredito, "resumo": texto, "numeros": numeros or {}}


def i101(C):
    return _pronta("A tela de início diz se o MRC está calculando e, quando não está, o motivo e o que fazer.", situacao(C["e"]))


def i102(C):
    return _pronta("As levas que param por fechamento ou espera voltam sozinhas; o vigia confere a cada minuto.")


def i103(C):
    x = inicio(C["e"])
    return _pronta("A tela de início mostra o último resultado e a próxima previsão gravada.", {"ultimo": x["ultimo"], "proxima": x["proxima"]})


def i104(C):
    return _pronta("Arraste as ideias no painel para mudar a ordem; cada uma mostra o tempo medido na última vez.", {"ordem": ordem(C["e"])})


def i105(C):
    L = _ler(C["md"] / "automatico/ideias_escritas.json", [])
    return _pronta(f"Escreva uma ideia no painel e o MRC diz se os dados e a conta existem. {len(L)} guardada(s). Criar a fórmula de uma ideia inédita ainda depende de um JSON de cálculo.", {"guardadas": L[-50:]}, "parcial")


def i106(C):
    return _pronta("Ao escolher um arquivo, o MRC avisa se ele parece ser de outro projeto e o que dá para fazer com ele.")


def i107(C):
    return _pronta("Sem mouse nem teclado por 15 minutos, a leva que começar usa um núcleo a mais; com você no PC, as ideias dão um respiro entre uma conta e outra.", {"segundos_parado": round(ocioso_s())})


def i108(C):
    relatorio(C["e"])
    return _pronta("Uma página por semana em automatico/relatorio_semanal.md, com botão para baixar no painel.")


def i109(C):
    return _pronta("As levas grandes continuam no processador. Passar para a placa de vídeo exige testar na sua placa, o que ainda não foi feito.", veredito="não feito")


def i110(C):
    F = C["F"]
    L = ["data;apostas;acumulado;soma"] + [f"{d};{a};{v};{int(s)}" for d, a, v, s in zip(C["datas"], F["arrecadado"], F["valor_acumulado"], (C["dez"]).sum(1)) if d and a == a and v == v]
    r = buscar_em_tabela("\n".join(L))
    return {"veredito": "ferramenta pronta", "resumo": f"O buscador aceita qualquer tabela no tempo (CSV com 100 linhas ou mais), inclusive de bolsa. No teste com dados da própria Mega: {r['testes']} relações, {r['confirmados']} confirmadas na reserva. Não é recomendação de investimento.", "numeros": r}


IDEIAS = {n: globals()[f"i{n}"] for n in range(101, 111)}
