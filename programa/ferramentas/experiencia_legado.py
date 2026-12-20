"""Experiência do legado (MRC 0.1.21): transforma a pasta Machine_Learning_2 em experiência do MRC.

Varre a pasta legada em modo SOMENTE-LEITURA (nunca escreve lá), cataloga cada módulo
(arch_modulo*, mega_v*, mega_lab, representações, otimizador...) com o resumo do próprio
docstring e classifica cada um em três estados:

  portado_mrc     o módulo já vive no MRC (legado_mega, tecnicas_*, formulas_ml3...)
  coberto_mrc     a MESMA medida já existe no motor/omega/astro8 com outro nome — nunca repetir
  novo_experiencia técnica que o MRC ainda não tem → vira hipótese na biblioteca do projeto
                  mega, com escopo "mega_especifico" ou "generalizavel" (reutilizável em
                  qualquer projeto futuro) e a localização da implementação original

Nada do que já foi feito se repete; tudo que existe no legado vira experiência registrada,
com deduplicação por assinatura (sha256 do texto normalizado) — rodar de novo não duplica.

Saídas: <MEGA_DATA>/automatico/experiencia_legado.json e .md + hipóteses na biblioteca.
Roda no ciclo automático (etapa "experiencia_legado") e pode rodar avulso.
A pasta legada é configurável por MRC_LEGADO_ROOT.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import time
from pathlib import Path

try:
    from . import catalogos_mrc as catalogos
except ImportError:  # pragma: no cover
    import catalogos_mrc as catalogos

ROOT_PADRAO = r"D:\PROGRAMAS\MY_AI\MEGA SENA\Machine_Learning_MEGA\Machine_Learning_3\Machine_Learning_3\Machine_Learning_2"
VERSAO = 1

# ------------------------------------------------------------------ o que o MRC JÁ tem (nunca repetir)
COBERTURA = {
    "arch_modulo41_quantico": ("portado_mrc", "legado_mega.arch_modulo41_quantico + dinamica_mega (caminhada quântica)"),
    "arch_modulo36_walkforward": ("coberto_mrc", "walk-forward é padrão no MRC: placar congelado, omega (D3/D4) e astro8_chutes"),
    "arch_modulo27_leak_detector": ("coberto_mrc", "regra R2 + separação antes/depois do sorteio + controles E1–E7"),
    "arch_modulo28_engenharia_reversa": ("coberto_mrc", "astro8 pos_astro8_* (B5/B6) — reverso por distância com céus falsos"),
    "arch_modulo34_correlacao": ("coberto_mrc", "cruzamento_total + padroes_auto (correlações entre métricas, FDR 5%)"),
    "arch_modulo35_condicional": ("coberto_mrc", "motor_condicional / operação padrao_condicional do motor JSON"),
    "arch_modulo37_dossie": ("coberto_mrc", "omega C34 — ficha por concurso (omega_fichas.jsonl)"),
    "arch_modulo39_pipeline_triplo": ("coberto_mrc", "orquestrador: ciclo calcular→padrões→hipóteses→previsão"),
    "arch_modulo26_tecnicas": ("portado_mrc", "tecnicas_legado + tecnicas_fechamento"),
    "arch_modulo25_rastreio": ("coberto_mrc", "rastreio de fórmulas: padroes_auto + descobertas com prova"),
    "arch_modulo38_rastreio_formulas": ("coberto_mrc", "rastreio de fórmulas: padroes_auto + descobertas com prova"),
    "arch_modulo40_regressao_simbolica": ("coberto_parcial", "busca de regras existe (padroes_auto); regressão simbólica formal não"),
    "arch_modulo31_periodo_adaptativo": ("coberto_parcial", "seis_periodos + periodos_mega + busca_adaptativa"),
    "arch_modulo32_gerador_periodo": ("coberto_parcial", "busca_adaptativa gera a próxima leva sozinha"),
    "mega_lab": ("portado_mrc", "legado_mega.f_lab_dinamica / f_lab_extras"),
    "mega_representacoes": ("coberto_parcial", "representações parciais em legado_mega (vetores10, universal)"),
    "mega_otimizador_pool": ("coberto_parcial", "fila_cruzamento + buscas do orquestrador; otimização de pool formal não"),
    "mega_tecnicas_foco_montante": ("coberto_parcial", "financeiro entra no astro8; payout/montante formal é novo"),
    "mega_v8": ("coberto_parcial", "geradores antigos consolidados nas levas 2/3 do MRC"),
    "mega_v9": ("coberto_parcial", "geradores antigos consolidados nas levas 2/3 do MRC"),
}

# medidas do MRC de hoje — registro explícito do que NÃO repetir
JA_NA_MRC = [
    "astro8: mapas 08h, espelhos (6 famílias), harmônicos, aspectos, retrogradação, declinação, casas, eclipses, progressão, ponto de reflexão, Markov das classes, céus falsos, natal falso",
    "omega: Rayleigh C23, FFT C21, SPRT D4, cobertura honesta D3/D5, séries temporais D12, linha por dezena C24, grupo-20 por classe C25, fichas C34, bayes/especialistas/calibração C30/C31/C32",
    "motor JSON: binomial/hipergeométrica exata, simulações com semente determinística, frequência, auditoria temporal, padrão condicional, cruzamentos de fontes, protocolo de permutação",
    "levas 2/3/4/6/7: catálogos de perfis e cobertura com controle aleatório deslocado",
    "ciclo automático: técnicas legado → base única → cruzamentos → descobertas → previsão congelada → placar → busca adaptativa",
]

GENERALIZAVEL_CHAVES = ("walk", "leak", "correlac", "condicion", "regress", "latente", "dossie",
                        "pipeline", "memoria", "validac", "ensemble", "meta", "rastreio", "adaptat")


def _docstring_resumo(py: Path, maximo=420) -> str:
    """Resumo do módulo a partir do docstring/comentários iniciais (somente leitura)."""
    try:
        bruto = py.read_text(encoding="utf-8", errors="replace")[:3000]
    except OSError:
        return ""
    m = re.search(r'"""(.*?)"""', bruto, re.S) or re.search(r"'''(.*?)'''", bruto, re.S)
    texto = m.group(1).strip() if m else ""
    if not texto:
        linhas = [l.lstrip("# ").strip() for l in bruto.splitlines() if l.strip().startswith("#")]
        texto = " ".join(linhas[:3])
    texto = " ".join(texto.split())
    return texto[:maximo]


def _escopo(nome: str, resumo: str) -> str:
    alvo = (nome + " " + resumo).lower()
    if any(g in alvo for g in GENERALIZAVEL_CHAVES):
        return "generalizavel"
    return "mega_especifico"


def _descricao_experiencia(nome: str, resumo: str, escopo: str) -> str:
    sinal = resumo or f"técnica do legado {nome} (docstring ausente; ler o arquivo original antes de formalizar)"
    return (f"Usar a experiência do módulo legado {nome}: {sinal} "
            f"Tratamento — reutilizar a implementação original como referência (não reimplementar sem necessidade); "
            f"traduzir para JSON executável versão 1 quando a fórmula for declarativa. "
            f"Aplicação — {'em qualquer projeto do MRC (técnica generalizável)' if escopo == 'generalizavel' else 'no projeto Mega'}, "
            f"começando por amostra pequena antes de catálogo grande. "
            f"Comparar com o acaso do mesmo tamanho e com o controle deslocado do MRC. "
            f"Testar walk-forward com valores congelados (nada conta sem vencer o acaso). "
            f"Medir acertos, fechamentos e desvio contra o nulo com correção pelo número de tentativas.")


def calcular(e, log=print):
    t0 = time.time()
    root = Path(os.environ.get("MRC_LEGADO_ROOT", ROOT_PADRAO))
    md = Path(e.MEGA_DATA)
    pasta = md / "automatico"
    pasta.mkdir(parents=True, exist_ok=True)
    saida = {"gerado_em": time.strftime("%Y-%m-%d %H:%M:%S"), "versao": VERSAO,
             "pasta_legado": str(root), "pasta_existe": root.is_dir(),
             "nao_repetir_medidas_mrc": JA_NA_MRC}
    modulos = []
    pastas = {}
    _vistos = set()
    if root.is_dir():
        for py in sorted(p for p in root.rglob("*.py")
                         if not any(x in p.parts for x in (".venv", "_backups", "__pycache__"))
                         and p.stat().st_size >= 100):
            nome = py.stem
            if nome in _vistos:
                continue
            _vistos.add(nome)
            resumo = _docstring_resumo(py)
            estado, equivalente = COBERTURA.get(nome, ("novo_experiencia", ""))
            escopo = "" if estado.startswith(("portado", "coberto")) else _escopo(nome, resumo)
            modulos.append({"modulo": nome, "arquivo": str(py.relative_to(root).as_posix()), "kb": round(py.stat().st_size / 1024, 1),
                            "estado": estado, "equivalente_mrc": equivalente,
                            "escopo": escopo, "resumo": resumo})
        for pasta_leg in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(("_", ".", "__"))):
            try:
                n = sum(1 for _ in pasta_leg.rglob("*"))
            except OSError:
                n = None
            pastas[pasta_leg.name] = n
    saida["modulos"] = modulos
    saida["pastas_de_dados"] = pastas
    por_estado = {}
    for m in modulos:
        por_estado[m["estado"]] = por_estado.get(m["estado"], 0) + 1
    saida["resumo_estados"] = por_estado

    # registra os NOVOS como hipóteses (dedupe por chave = sha256 do texto normalizado)
    novas = repetidas = 0
    erro_bib = None
    if root.is_dir():
        try:
            with contextlib.closing(catalogos.open_library(e, "mega")) as db:
                for m in modulos:
                    if m["estado"] != "novo_experiencia":
                        continue
                    escopo = m["escopo"] or "mega_especifico"
                    desc = _descricao_experiencia(m["modulo"], m["resumo"], escopo)
                    chave = hashlib.sha256(catalogos.normalize(desc).encode()).hexdigest()
                    campos = {"sinal": (m["resumo"] or m["modulo"])[:300],
                              "tratamento": f"referência: {m['arquivo']} na pasta legada (somente leitura)",
                              "aplicacao": "qualquer projeto (generalizável)" if escopo == "generalizavel" else "projeto Mega",
                              "controle": "acaso do mesmo tamanho + controle deslocado",
                              "teste": "walk-forward com valores congelados",
                              "metrica": "acertos/fechamentos + desvio vs nulo com Bonferroni",
                              "escopo": escopo,
                              "origem_legado": m["arquivo"]}
                    cur = db.execute("INSERT OR IGNORE INTO ideias(chave,origem,id_original,descricao,campos) VALUES (?,?,?,?,?)",
                                     (chave, "experiencia_legado_v1", None, desc, e.canonical(campos)))
                    if cur.rowcount:
                        novas += 1
                    else:
                        repetidas += 1
        except Exception as exc:
            erro_bib = str(exc)
            log(f"experiencia: biblioteca indisponível: {exc}")
    saida["erro_biblioteca"] = erro_bib
    saida["hipoteses_registradas"] = {"novas": novas, "ja_existiam": repetidas}

    # documento de experiência (o "não repetir" em formato legível)
    linhas = ["# Experiência do legado Machine_Learning_2 → MRC", "",
              f"Gerado em {saida['gerado_em']} · pasta: `{saida['pasta_legado']}` (somente leitura)", "",
              "## Medidas que o MRC JÁ tem — nunca repetir", ""]
    for item in JA_NA_MRC:
        linhas.append(f"- {item}")
    linhas += ["", "## Módulos do legado", "",
               "| Módulo | Estado | Equivalente no MRC | Escopo |",
               "|---|---|---|---|"]
    for m in modulos:
        linhas.append(f"| {m['modulo']} | {m['estado']} | {m['equivalente_mrc'] or '—'} | {m['escopo'] or '—'} |")
    linhas += ["", f"Hipóteses novas registradas na biblioteca do projeto mega: **{novas}** "
               f"(já existentes: {repetidas}).", "",
               "Pastas de dados do legado (referência para futuras fontes): " +
               ", ".join(f"`{k}` ({v} itens)" for k, v in pastas.items()) + "."]
    destino_md = pasta / "experiencia_legado.md"
    tmp = destino_md.with_suffix(".tmp")
    tmp.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    tmp.replace(destino_md)
    destino = pasta / "experiencia_legado.json"
    tmp = destino.with_suffix(".tmp")
    tmp.write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(destino)
    saida["segundos"] = round(time.time() - t0, 1)
    log(f"experiencia: {len(modulos)} módulos · {por_estado.get('novo_experiencia', 0)} novo(s) · "
        f"{novas} hipótese(s) registrada(s) · {saida['segundos']} s")
    return {"modulos": len(modulos), "estados": por_estado, "hipoteses_novas": novas,
            "ja_existiam": repetidas, "pasta_legado": str(root)}


if __name__ == "__main__":
    import sys
    raiz = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(raiz / "ferramentas"))
    import calculos_json as engine
    print(json.dumps(calcular(engine), ensure_ascii=False, indent=1, default=str))
