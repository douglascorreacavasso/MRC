"""Cruzamento exploratório de descritores por entidade explicitamente emparelhada."""
import hashlib
import math
import numpy as np

METRICS={"imagem":{"contraste","simetria_horizontal","simetria_vertical","curvatura_media","fracao_bordas_retas","k1_distorcao","fracao_iluminacao","fracao_sombra","retidao_contornos"},
         "texto":{"linhas","termos_distintos","termos_total"},
         "audio":{"rms_medio","pico_hz_medio"},
         "video":{"brilho_medio","contraste_medio","mudanca_media"}}

def feature(out,kind,metric):
    v=out["resultados"].get(kind)
    if v is None or metric not in METRICS.get(kind,()):raise ValueError("Descritor indisponível")
    if kind in ("imagem","texto"):value=v.get(metric)
    elif kind=="audio":
        k={"rms_medio":"rms","pico_hz_medio":"pico_hz"}[metric]
        data=[x[k] for x in v["medidas"] if x[k] is not None];value=np.mean(data) if data else None
    else:
        k={"brilho_medio":"brilho","contraste_medio":"contraste","mudanca_media":"mudanca_visual"}[metric]
        data=[x[k] for x in v["medidas"] if x[k] is not None];value=np.mean(data) if data else None
    if value is None or not math.isfinite(float(value)):raise ValueError("Medida ausente ou inválida")
    return float(value)

def compare(rows):
    # Split by stable entity hash, before seeing values. No entity can be in both parts.
    ordered=sorted(rows,key=lambda x:hashlib.sha256(x["id"].encode()).hexdigest())
    cut=len(ordered)//2
    def evaluate(part):
        x=np.asarray([q["a"] for q in part]);y=np.asarray([q["b"] for q in part])
        if len(part)<10 or x.std()<1e-12 or y.std()<1e-12:
            return {"n":len(part),"r":None,"estado":"inconclusivo"}
        return {"n":len(part),"r":float(np.clip(np.corrcoef(x,y)[0,1],-1,1)),"estado":"exploratorio"}
    a,b=evaluate(ordered[:cut]),evaluate(ordered[cut:])
    ra,rb=a["r"],b["r"]
    same=ra is not None and rb is not None and abs(ra)>=.5 and abs(rb)>=.5 and ra*rb>0
    return {"descoberta":a,"reserva":b,"estado":"associacao_consistente_exploratoria" if same else "inconclusivo",
            "pares":len(rows),"entidades_descoberta":[x["id"] for x in ordered[:cut]],"entidades_reserva":[x["id"] for x in ordered[cut:]],
            "limite":"Descritores por arquivo, associação não semântica; divisão por hash da entidade; independência real, controles e multiplicidade ainda precisam ser auditados."}
