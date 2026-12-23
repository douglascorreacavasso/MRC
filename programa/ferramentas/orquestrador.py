"""Cruzamento automático (MRC 0.1.19): roda sozinho em segundo plano enquanto o programa está aberto.

A cada 10 minutos (e logo ao abrir, ou quando pedem "Rodar agora") confere se algo mudou — concurso novo, cálculo
que avançou/terminou, dado novo do legado — e, se mudou, roda em sequência:
  1. séries do legado (técnicas TEC/VET, Mega Formula, pêndulo/laboratórios) e dinâmica (quântico, massa, posições)
  2. base única por concurso
  3. cruzamentos automáticos + reavaliação das descobertas nos concursos novos
  4. portfólio, previsão congelada do próximo concurso, placar e placar retroativo
  5. busca adaptativa: leva de cobertura terminada com alvos sobrando → gera e enfileira a próxima;
     se não houver cálculo pesado rodando, inicia o próximo pendente da lista do projeto mega
Cada etapa é independente: erro numa não impede as outras. Estado em <MEGA_DATA>/automatico/status.json.
Prioridade de thread abaixo do normal no Windows para não disputar com os cálculos.
"""
import contextlib
import gc
import hashlib
import json
import os
import threading
import time
import traceback
from pathlib import Path

INTERVALO = 600
_evento = threading.Event()
_thread = None
_lock = threading.Lock()


MOTOR = "0.1.27"             # muda quando entra cálculo novo: o ciclo roda ao abrir a versão nova
OCIOSO_RASTREIO = 300        # segundos sem mexer no PC para o rastreador continuar sozinho
MEMORIA_MINIMA_GB = 2.0      # 0.1.20: ciclo automático só roda com pelo menos isto de RAM livre

def _pasta(e):
    p = Path(e.MEGA_DATA) / "automatico"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _assinatura(e):
    partes = ["motor:" + MOTOR]
    for p in [Path(e.MEGA_DATA) / "entradas/real/sorteios.csv"] + sorted((Path(e.MEGA_DATA) / "entradas/real/legado").glob("*.csv")):
        with contextlib.suppress(OSError):
            st = p.stat()
            partes.append(f"{p.name}:{st.st_size}:{int(st.st_mtime)}")
    with contextlib.suppress(Exception):
        for s in e.jobs("mega"):
            partes.append(f"{s['id']}:{s['finished']}:{s['state']}")
    return hashlib.sha256("|".join(partes).encode()).hexdigest()


def _ler_estado(e):
    p = _pasta(e) / "status.json"
    with contextlib.suppress(Exception):
        return json.loads(p.read_text(encoding="utf-8"))
    return {"etapas": {}, "buscas_feitas": []}


def _gravar_estado(e, est):
    p = _pasta(e) / "status.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(est, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    tmp.replace(p)


def status(e):
    est = _ler_estado(e)
    est["rodando_agora"] = _lock.locked()
    return est


def _imp(nome):
    try:
        return __import__(f"{__package__}.{nome}", fromlist=[nome]) if __package__ else __import__(nome)
    except ImportError:
        return __import__(nome)


def ciclo(e, forcar=False, log=print):
    if not _lock.acquire(blocking=False):
        return {"ocupado": True}
    try:
        est = _ler_estado(e)
        livre = None
        try:                                    # 0.1.20: sem memória livre, pula a rodada (antes: MemoryError em cadeia)
            livre = _imp("cobertura_mega").ram_livre_gb()
        except Exception:
            pass
        if livre is not None and livre < MEMORIA_MINIMA_GB:
            est["ultima_verificacao"] = time.strftime("%Y-%m-%d %H:%M:%S")
            est["aviso"] = f"rodada adiada: memória livre {livre:.1f} GB (mínimo {MEMORIA_MINIMA_GB} GB)"
            _gravar_estado(e, est)
            return {"memoria_baixa": round(livre, 2)}
        est.pop("aviso", None)
        # 0.1.24: consulta a Caixa ANTES de decidir se algo mudou (antes, sem outra mudança, o concurso novo nunca chegava)
        caixa, erro_caixa = None, None
        try:
            caixa = _imp("atualizar_resultados").atualizar(e.MEGA_DATA, log=lambda m: None)
        except Exception as exc:
            erro_caixa = exc
        assin = _assinatura(e)
        if not forcar and est.get("assinatura") == assin:
            est["ultima_verificacao"] = time.strftime("%Y-%m-%d %H:%M:%S")
            _gravar_estado(e, est)
            with contextlib.suppress(Exception):       # 0.1.26: ideias que esperavam internet ou outro cálculo
                if _imp("ideias_110").pendentes(e):
                    return {"sem_mudanca": True, "ideias": _imp("ideias_110").calcular(e, log=log)}
            with contextlib.suppress(Exception):       # 0.1.27: com o PC parado, o rastreador abre mais uma rodada de padrões novos
                if _imp("ideias_110").ocioso_s() >= OCIOSO_RASTREIO and _imp("rastreador").pode_rodar(e, _imp("ideias_110")._ultimo_concurso(e)):
                    return {"sem_mudanca": True, "rastreador": _imp("rastreador").rodada(e, log=log)}
            return {"sem_mudanca": True}
        est["ultimo_ciclo_inicio"] = time.strftime("%Y-%m-%d %H:%M:%S")
        md = e.MEGA_DATA

        repetir = {}                            # 0.1.22: faltou memória → tenta de novo uma vez no fim do ciclo

        def etapa(nome, fn):
            gc.collect()                        # 0.1.22: devolve a memória da etapa anterior
            t = time.time()
            info = est["etapas"].setdefault(nome, {})
            info["inicio"] = time.strftime("%Y-%m-%d %H:%M:%S")
            info["fase"] = "executando"
            _gravar_estado(e, est)
            try:
                r = fn()
                info.pop("detalhe", None)      # 0.1.22: erro antigo já resolvido não fica no estado
                info.update(fase="ok", erro=None, resultado=r if isinstance(r, (dict, str, int, float, type(None))) else str(r))
            except Exception as exc:
                info.update(fase="erro", erro=f"{exc}", detalhe=traceback.format_exc()[-1500:])
                log(f"automático: {nome} falhou: {exc}")
                if isinstance(exc, MemoryError) and nome not in repetir:
                    repetir[nome] = fn
            info["segundos"] = round(time.time() - t, 1)
            _gravar_estado(e, est)

        q = lambda m: None  # noqa: E731

        def resultados():
            if erro_caixa:
                raise erro_caixa
            return caixa
        etapa("resultados_da_caixa", resultados)   # 0.1.22
        etapa("tecnicas_legado", lambda: _imp("tecnicas_legado").calcular(md, log=q))
        etapa("formulas_ml3_lab", lambda: _imp("formulas_ml3_lab").calcular(md, log=q))
        etapa("formulas_ml3", lambda: _imp("formulas_ml3").calcular(md, log=q))
        etapa("dinamica_quantico_massa_posicoes", lambda: _imp("dinamica_mega").calcular(md, log=q))
        etapa("astro8_mapas_08h", lambda: _imp("astro_mapas").calcular(md, log=q, limite_s=1200))   # 0.1.20
        etapa("omega_ciclos", lambda: _imp("omega_ciclos").calcular(md, log=q))   # 0.1.21: Rayleigh, FFT, SPRT, cobertura honesta
        etapa("experiencia_legado", lambda: _imp("experiencia_legado").calcular(e, log=q))   # 0.1.21: legado ML2 vira experiencia, sem repetir
        etapa("massas_quantico", lambda: _imp("massas_quantico").hipoteses(e, log=q))   # 0.1.22: massas × quântico × acúmulo × períodos
        etapa("juncao_total", lambda: _imp("juncao_total").calcular(e, log=q))   # 0.1.24: todas as camadas no mesmo modelo
        etapa("ideias_do_proximo", lambda: _imp("ideias_500mil").proximo(e, log=q))   # 0.1.25: receitas seguidas
        etapa("base_unica", lambda: _imp("base_concursos").construir(e, log=q))
        etapa("cruzamentos_e_descobertas", lambda: {k: v for k, v in _imp("padroes_auto").rodar(e, log=q).items()
                                                     if not isinstance(v, (list, dict))})
        etapa("ideias_110", lambda: _imp("ideias_110").calcular(e, log=q))   # 0.1.26: em sequência, antes de gravar a previsão
        etapa("rastreador", lambda: _imp("rastreador").rodada(e, log=q))   # 0.1.27: hipóteses próprias, refinadas, com sorteios inventados ao lado
        etapa("portfolio", lambda: {k: v for k, v in _imp("previsao_mega").portfolio(e).items() if k != "grupos"})
        etapa("previsao_congelada", lambda: (lambda r: {"concurso": r["concurso"], "palpites": len(r["familias"])} if r
                                            else "já congelada")(_imp("previsao_mega").gerar(e, log=q, motor=MOTOR)))
        etapa("placar", lambda: {"conferidos": _imp("previsao_mega").pontuar(e, log=q)["concursos_conferidos"]})
        etapa("placar_retroativo", lambda: (_imp("previsao_mega").retroativo(e, log=q), "ok")[1])

        def busca():
            feitas = set(est.get("buscas_feitas", []))
            geradas = []
            for s in e.jobs("mega"):
                if s.get("kind") == "cobertura" and s["state"] == "concluido" and s["id"] not in feitas:
                    with contextlib.suppress(Exception):
                        doc = json.loads(s["manifesto"])
                        if _imp("massas_quantico").eh(doc):          # 0.1.22
                            r = _imp("massas_quantico").proxima(e, s["id"], log=q)
                            geradas += [r[1]] if r else []
                        elif doc.get("alvo") and _imp("massas_quantico").abertos(e):   # sem alvo aberto não há o que buscar
                            job, nome = _imp("busca_adaptativa").proxima(e, s["id"], log=q)
                            geradas.append(nome)
                    feitas.add(s["id"])
            est["buscas_feitas"] = sorted(feitas)
            leva = None
            with contextlib.suppress(Exception):       # 0.1.22: leva de massas × quântico para os concursos abertos
                leva = _imp("massas_quantico").garantir_leva(e, log=q)
            with contextlib.suppress(Exception):       # 0.1.25: a leva prioritária acabou → as que esperavam por ela voltam
                est["levas_retomadas"] = _imp("massas_quantico").liberar_antigas(e, log=q) or est.get("levas_retomadas")
            return {"geradas": geradas, "massas_quantico": leva, "iniciado": _iniciar_pendente(e)}
        etapa("busca_adaptativa", busca)
        etapa("ideias_500mil", lambda: _imp("ideias_500mil").calcular(e, log=q))   # 0.1.25: por último, porque demora minutos
        etapa("ideias_das_500mil", lambda: _imp("ideias_110").calcular(e, so={1, 12, 13, 14, 81}, log=q))   # 0.1.26: as que usam o resultado acima
        for nome, fn in list(repetir.items()):
            etapa(nome, fn)
        est["assinatura"] = _assinatura(e)
        est["ultimo_ciclo_fim"] = time.strftime("%Y-%m-%d %H:%M:%S")
        _gravar_estado(e, est)
        return {"ok": True}
    finally:
        _lock.release()


def _iniciar_pendente(e):
    """Se nada pesado estiver rodando, inicia o primeiro cálculo pendente do projeto mega (menor primeiro)."""
    jobs = e.jobs("mega")
    if any(s["state"] in ("executando", "iniciando") for s in jobs):
        return None
    pend = sorted((s for s in jobs if s.get("kind") not in ("ideias",) and s["state"] in ("pronto", "pausado")
                   and str(s.get("pause", "0")) != "1"), key=lambda s: ("catalogo_massas_quantico" not in (s.get("manifesto") or ""), s["total"], s["id"]))   # 0.1.22
    if not pend:
        return None
    try:
        srv = _imp("calculos_servidor")
        with srv.START_LOCK:
            srv.launch(pend[0]["id"])
        with contextlib.suppress(Exception):         # 0.1.25: o cálculo automático aparece na lista da tela
            e.queue_add("mega", pend[0]["id"])
        return pend[0]["id"][:12]
    except Exception as exc:
        return f"não iniciado: {exc}"


def _baixa_prioridade():
    if os.name == "nt":
        with contextlib.suppress(Exception):
            import ctypes
            ctypes.windll.kernel32.SetThreadPriority(ctypes.windll.kernel32.GetCurrentThread(), -1)


def iniciar(e, log=print):
    global _thread
    if _thread and _thread.is_alive():
        return

    def laco():
        _baixa_prioridade()
        time.sleep(5)
        while True:
            with contextlib.suppress(Exception):
                ciclo(e, log=log)
            _evento.wait(INTERVALO)
            _evento.clear()
    _thread = threading.Thread(target=laco, name="mrc-automatico", daemon=True)
    _thread.start()


def rodar_agora(e):
    est = _ler_estado(e)
    est.pop("assinatura", None)                 # força o próximo ciclo
    _gravar_estado(e, est)
    _evento.set()
    return {"agendado": True}
