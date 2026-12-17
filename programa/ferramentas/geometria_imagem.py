"""Percepção geométrica e óptica de imagens (MRC 0.1.15).

Famílias de descritores, cada uma calculada em várias escalas/limiares/orientações:
  1. Curvatura das isofotas (curvatura do nível de brilho) nas bordas: média, quantis, fração reta vs curva.
  2. Retas: detecção de segmentos (Hough probabilístico), comprimento, histograma de orientações, ortogonalidade.
  3. Curva -> reta: contornos aproximados por polígono em várias tolerâncias (quantos vértices sobram),
     razão corda/arco (retidão), curvatura ao longo do contorno, pontos de inflexão.
  4. Distorção focal (radial, modelo de Brown k1, k2): busca do coeficiente que mais endireita os contornos
     longos. Reta curvada pela lente vira reta de novo quando k é o certo; k≈0 indica sem distorção.
  5. Sombreamento x textura (Retinex/homomórfico): separa iluminação lenta (sombreamento) da refletância;
     energia de cada parte, direção dominante da luz, fração "só sombreamento".
  6. Sombra: regiões escuras que preservam a cromaticidade (sombra) x escuras por cor (material);
     largura da penumbra (bordas de sombra suaves x duras).
  7. Perspectiva/convergência: coerência de orientação (tensor de estrutura) por escala e
     concentração de interseções de retas (indício de ponto de fuga).
  8. Simetrias por rotação (90°, 180°) e espelho; espectro de frequências (inclinação, anisotropia).
Tudo é medida exploratória da imagem; não identifica objetos nem confirma padrões.
"""
import math

import numpy as np

try:
    import cv2
except ImportError:  # OpenCV é dependência do motor; sem ele, só as medidas em NumPy
    cv2 = None

ESCALAS = (1.0, 2.0, 4.0)
LIMIARES_CURV = (0.02, 0.05, 0.1, 0.2)
TOLERANCIAS_POLI = (0.005, 0.01, 0.02, 0.04)
K1_GRADE = np.round(np.linspace(-0.35, 0.35, 29), 4)
K2_GRADE = (0.0,)


def _blur(a, s):
    if cv2 is not None:
        return cv2.GaussianBlur(a, (0, 0), s)
    r = int(3 * s)
    x = np.arange(-r, r + 1)
    k = np.exp(-x * x / (2 * s * s))
    k /= k.sum()
    a = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 0, a)
    return np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 1, a)


def _grad(a):
    gy, gx = np.gradient(a)
    return gx, gy


def _q(v, qs=(0.5, 0.9, 0.99)):
    if v.size == 0:
        return {f"q{int(q*100)}": None for q in qs}
    return {f"q{int(q*100)}": float(np.quantile(v, q)) for q in qs}


def curvatura_isofotas(g):
    out = {}
    for s in ESCALAS:
        a = _blur(g, s)
        ix, iy = _grad(a)
        ixx, ixy = _grad(ix)
        _, iyy = _grad(iy)
        mag2 = ix * ix + iy * iy
        mag = np.sqrt(mag2)
        borda = mag > np.quantile(mag, 0.85)
        k = (ixx * iy * iy - 2 * ixy * ix * iy + iyy * ix * ix) / np.power(mag2 + 1e-9, 1.5)
        kb = np.abs(k[borda])
        kb = kb[np.isfinite(kb)]
        pre = f"curvatura.s{s:g}"
        out[pre + ".media"] = float(kb.mean()) if kb.size else None
        out.update({f"{pre}.{n}": v for n, v in _q(kb).items()})
        for t in LIMIARES_CURV:
            out[f"{pre}.fracao_reta_k<{t}"] = float((kb < t).mean()) if kb.size else None
        sinal = k[borda]
        sinal = sinal[np.isfinite(sinal)]
        out[pre + ".assimetria_convexo_concavo"] = float(np.mean(np.sign(sinal))) if sinal.size else None
    return out


def retas(g8):
    out = {}
    if cv2 is None:
        return out
    h, w = g8.shape
    diag = math.hypot(h, w)
    for lo, hi in ((50, 150), (30, 90), (80, 200)):
        ed = cv2.Canny(g8, lo, hi)
        for minfrac in (0.03, 0.08, 0.15):
            segs = cv2.HoughLinesP(ed, 1, np.pi / 180, 40, minLineLength=int(diag * minfrac), maxLineGap=4)
            pre = f"retas.canny{lo}_{hi}.min{minfrac:g}"
            if segs is None:
                out[pre + ".quantidade"] = 0
                continue
            s = np.asarray(segs, dtype=float).reshape(-1, 4)
            L = np.hypot(s[:, 2] - s[:, 0], s[:, 3] - s[:, 1])
            ang = np.mod(np.degrees(np.arctan2(s[:, 3] - s[:, 1], s[:, 2] - s[:, 0])), 180)
            out[pre + ".quantidade"] = int(len(s))
            out[pre + ".comprimento_medio_rel"] = float(L.mean() / diag)
            hist, _ = np.histogram(ang, bins=8, range=(0, 180), weights=L)
            hist = hist / max(hist.sum(), 1e-9)
            for i, v in enumerate(hist):
                out[f"{pre}.orientacao_{i*22.5:g}_{(i+1)*22.5:g}"] = float(v)
            out[pre + ".fracao_horizontal_vertical"] = float(hist[0] + hist[7] + hist[3] + hist[4])
            dom = ang[np.argmax(L)]
            orto = np.abs(((ang - dom + 90) % 180) - 90)
            out[pre + ".ortogonalidade"] = float(np.mean(np.minimum(orto, np.abs(orto - 90)) < 5))
    return out


def _contornos(g8):
    if cv2 is None:
        return []
    ed = cv2.Canny(g8, 50, 150)
    cs, _ = cv2.findContours(ed, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    return [c[:, 0, :].astype(float) for c in cs if len(c) >= 40]


def curva_para_reta(g8):
    out = {}
    cs = _contornos(g8)
    out["contornos.quantidade"] = len(cs)
    if not cs:
        return out
    ret, inflex, kmed = [], [], []
    for c in cs:
        arco = np.sum(np.hypot(*np.diff(c, axis=0).T))
        corda = np.hypot(*(c[-1] - c[0]))
        if arco > 0:
            ret.append(corda / arco)
        d1 = np.gradient(c, axis=0)
        d2 = np.gradient(d1, axis=0)
        num = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
        k = num / np.power((d1 ** 2).sum(1) + 1e-9, 1.5)
        k = _blur(k.reshape(1, -1).astype(np.float32), 2.0).ravel() if cv2 is not None else k
        kmed.append(float(np.mean(np.abs(k))))
        inflex.append(int(np.sum(np.diff(np.sign(k[np.abs(k) > 1e-3])) != 0)))
    ret = np.array(ret)
    out.update({f"contornos.retidao_corda_arco.{n}": v for n, v in _q(ret).items()})
    out["contornos.fracao_quase_retos_>0.95"] = float((ret > 0.95).mean())
    out["contornos.curvatura_media"] = float(np.mean(kmed))
    out["contornos.inflexoes_media"] = float(np.mean(inflex))
    for eps in TOLERANCIAS_POLI:
        verts = []
        for c in cs:
            arco = cv2.arcLength(c.astype(np.float32).reshape(-1, 1, 2), False)
            ap = cv2.approxPolyDP(c.astype(np.float32).reshape(-1, 1, 2), eps * arco, False)
            verts.append(len(ap) / max(len(c), 1))
        out[f"contornos.poligonalidade_tol{eps:g}"] = float(np.mean(verts))
    return out


def _cadeias_de_borda(g8, minimo=40):
    """Trechos de borda entre cruzamentos (junções removidas), cada um como lista de pontos."""
    ed = (cv2.Canny(g8, 50, 150) > 0).astype(np.uint8)
    viz = cv2.filter2D(ed, -1, np.ones((3, 3), np.float32)) - ed
    juncao = (ed > 0) & (viz > 2)
    juncao = cv2.dilate(juncao.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    ed[juncao] = 0
    n, lab = cv2.connectedComponents(ed, connectivity=8)
    ys, xs = np.nonzero(lab)
    ordem = np.argsort(lab[ys, xs], kind="stable")
    ys, xs, ls = ys[ordem], xs[ordem], lab[ys, xs][ordem]
    cortes = np.flatnonzero(np.diff(ls)) + 1
    out = []
    for py, px in zip(np.split(ys, cortes), np.split(xs, cortes)):
        if len(px) >= minimo:
            out.append(np.stack([px, py], 1).astype(float))
    return out


def _desvio_reta(p):
    """Curvamento relativo do trecho (independe da escala): (espessura / comprimento)^2."""
    p = p - p.mean(0)
    sv = np.linalg.svd(p, compute_uv=False)
    return (sv[-1] / (sv[0] + 1e-12)) ** 2


def distorcao_focal(g8):
    """Método do fio de prumo: procura k1/k2 que deixam os trechos de borda mais retos."""
    out = {}
    if cv2 is None:
        return out
    h, w = g8.shape
    cadeias = [c for c in _cadeias_de_borda(g8, max(30, int(math.hypot(h, w) * 0.04)))]
    cand = []
    for c in cadeias:
        p = c - c.mean(0)
        sv = np.linalg.svd(p, compute_uv=False)
        if sv[0] > 0 and sv[-1] / sv[0] < 0.2 and sv[0] / math.sqrt(len(c)) > 8:
            cand.append(c)
    if len(cand) < 4:
        out["distorcao.estado"] = "poucos trechos de reta para estimar (imagem sem linhas retas longas)"
        return out
    cand = sorted(cand, key=len, reverse=True)[:300]
    cx, cy, norm = w / 2, h / 2, math.hypot(w, h) / 2
    pesos = np.ones(len(cand))

    def custo(k1, k2):
        tot = 0.0
        for c, wgt in zip(cand, pesos):
            x = (c[:, 0] - cx) / norm
            y = (c[:, 1] - cy) / norm
            r2 = x * x + y * y
            f = 1 + k1 * r2 + k2 * r2 * r2
            tot += wgt * _desvio_reta(np.stack([x * f, y * f], 1))
        return tot / pesos.sum()
    base = custo(0.0, 0.0)
    best = (base, 0.0, 0.0)
    curva = {}
    for k2 in K2_GRADE:
        for k1 in K1_GRADE:
            v = custo(float(k1), float(k2))
            if k2 == 0:
                curva[float(k1)] = v
            if v < best[0]:
                best = (v, float(k1), float(k2))
    def por_trecho(k1, k2):
        r = []
        for c in cand:
            x = (c[:, 0] - cx) / norm
            y = (c[:, 1] - cy) / norm
            r2 = x * x + y * y
            f = 1 + k1 * r2 + k2 * r2 * r2
            r.append(_desvio_reta(np.stack([x * f, y * f], 1)))
        return np.array(r)
    antes, depois = por_trecho(0.0, 0.0), por_trecho(best[1], best[2])
    consist = float(np.mean(depois < antes)) if best[1] else 0.0
    out["distorcao.consistencia_trechos"] = consist
    out["distorcao.trechos_usados"] = len(cand)
    out["distorcao.desvio_original"] = float(base)
    out["distorcao.desvio_corrigido"] = float(best[0])
    out["distorcao.melhora_relativa"] = float(1 - best[0] / base) if base else 0.0
    out["distorcao.k1_estimado"] = best[1]
    out["distorcao.k2_estimado"] = best[2]
    forte = out["distorcao.melhora_relativa"] > 0.25 and consist >= 0.65
    out["distorcao.confiavel"] = bool(forte)
    out["distorcao.tipo"] = ("barril" if best[1] > 0.02 else "almofada" if best[1] < -0.02 else "desprezível") if forte else "desprezível"
    for k1, v in curva.items():
        out[f"distorcao.curva_desvio_k1={k1:+.3f}"] = float(v)
    return out


def sombreamento(rgb):
    out = {}
    g = rgb.mean(2) + 1.0
    lg = np.log(g)
    for frac in (1 / 32, 1 / 16, 1 / 8):
        s = max(2.0, min(g.shape) * frac)
        L = _blur(lg.astype(np.float32), s)          # iluminação lenta (sombreamento)
        R = lg - L                                    # refletância/textura
        pre = f"sombreamento.escala{1/frac:g}"
        eL, eR = float(L.var()), float(R.var())
        out[pre + ".energia_iluminacao"] = eL
        out[pre + ".energia_textura"] = eR
        out[pre + ".fracao_iluminacao"] = eL / (eL + eR + 1e-12)
        lx, ly = _grad(L)
        out[pre + ".direcao_luz_graus"] = float(np.degrees(np.arctan2(-ly.mean(), -lx.mean())) % 360)
        out[pre + ".forca_direcional"] = float(np.hypot(lx.mean(), ly.mean()) / (np.hypot(lx, ly).mean() + 1e-12))
        rx, ry = _grad(R)
        mL, mR = np.hypot(lx, ly), np.hypot(rx, ry)
        so = (mL > np.quantile(mL, 0.8)) & (mR < np.quantile(mR, 0.3))
        out[pre + ".fracao_so_sombreamento"] = float(so.mean())
    return out


def sombras(rgb):
    out = {}
    eps = 1.0
    soma = rgb.sum(2) + eps
    croma = rgb / soma[..., None]
    lum = rgb.mean(2)
    viz_l = _blur(lum.astype(np.float32), 8)
    viz_c = np.stack([_blur(croma[..., i].astype(np.float32), 8) for i in range(3)], 2)
    for t in (0.5, 0.65, 0.8):
        escuro = lum < t * viz_l
        dcroma = np.abs(croma - viz_c).sum(2)
        sombra = escuro & (dcroma < 0.06)
        material = escuro & (dcroma >= 0.06)
        out[f"sombra.lim{t:g}.fracao_sombra"] = float(sombra.mean())
        out[f"sombra.lim{t:g}.fracao_escuro_por_cor"] = float(material.mean())
    if cv2 is not None:
        m = (lum < 0.65 * viz_l).astype(np.uint8)
        dist = cv2.distanceTransform(1 - m, cv2.DIST_L2, 3)
        gx, gy = _grad(_blur(lum.astype(np.float32), 1))
        mag = np.hypot(gx, gy)
        borda = (dist > 0) & (dist < 6)
        if borda.any():
            perfil = [float(mag[(dist >= d) & (dist < d + 1)].mean()) if ((dist >= d) & (dist < d + 1)).any() else 0.0 for d in range(0, 6)]
            pico = max(perfil) or 1.0
            out["sombra.penumbra_largura_px"] = float(sum(p > 0.5 * pico for p in perfil))
            out["sombra.borda_dura_1_suave_0"] = float(perfil[0] / pico)
    return out


def perspectiva(g):
    out = {}
    for s in ESCALAS:
        a = _blur(g, s)
        ix, iy = _grad(a)
        jxx, jyy, jxy = _blur(ix * ix, 2 * s), _blur(iy * iy, 2 * s), _blur(ix * iy, 2 * s)
        tr = jxx + jyy
        det = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2)
        coh = det / (tr + 1e-9)
        out[f"orientacao.s{s:g}.coerencia_media"] = float(coh.mean())
        ang = 0.5 * np.degrees(np.arctan2(2 * jxy, jxx - jyy)) % 180
        hist, _ = np.histogram(ang, bins=12, range=(0, 180), weights=coh)
        hist = hist / max(hist.sum(), 1e-9)
        out[f"orientacao.s{s:g}.entropia"] = float(-(hist * np.log(hist + 1e-12)).sum() / math.log(12))
    return out


def simetrias_espectro(g):
    out = {}
    gn = (g - g.mean()) / (g.std() + 1e-9)
    def corr(b):
        return float((gn * b).mean())
    out["simetria.espelho_horizontal"] = corr(np.fliplr(gn))
    out["simetria.espelho_vertical"] = corr(np.flipud(gn))
    out["simetria.rotacao_180"] = corr(np.rot90(gn, 2))
    if gn.shape[0] == gn.shape[1]:
        out["simetria.rotacao_90"] = corr(np.rot90(gn, 1))
    F = np.abs(np.fft.fftshift(np.fft.fft2(gn))) ** 2
    h, w = F.shape
    yy, xx = np.indices(F.shape)
    r = np.hypot(yy - h / 2, xx - w / 2)
    th = np.arctan2(yy - h / 2, xx - w / 2)
    rb = np.clip(r.astype(int), 1, min(h, w) // 2 - 1)
    radial = np.bincount(rb.ravel(), F.ravel()) / np.maximum(np.bincount(rb.ravel()), 1)
    k = np.arange(len(radial))
    ok = (k > 2) & (radial > 0)
    if ok.sum() > 5:
        out["espectro.inclinacao_loglog"] = float(np.polyfit(np.log(k[ok]), np.log(radial[ok]), 1)[0])
    sect = np.bincount(((th % np.pi) / (np.pi / 8)).astype(int).ravel() % 8, F.ravel())
    out["espectro.anisotropia"] = float(sect.max() / (sect.mean() + 1e-12))
    return out


def analisar(rgb_u8):
    """rgb_u8: array HxWx3 uint8 (até ~1024 px no maior lado). Retorna descritores e contagem."""
    rgb = rgb_u8.astype(np.float32)
    g = rgb.mean(2)
    g8 = np.clip(g, 0, 255).astype(np.uint8)
    out = {}
    for fn in (curvatura_isofotas, perspectiva, simetrias_espectro):
        out.update(fn(g))
    for fn in (retas, curva_para_reta, distorcao_focal):
        out.update(fn(g8))
    out.update(sombreamento(rgb))
    out.update(sombras(rgb))
    numericos = sum(isinstance(v, (int, float)) and not isinstance(v, bool) for v in out.values())
    return {"descritores": out, "quantidade_descritores": numericos,
            "familias": ["curvatura das isofotas", "retas", "curva para reta", "distorção focal (k1,k2)",
                         "sombreamento x textura", "sombras e penumbra", "orientação/perspectiva", "simetrias e espectro"],
            "status": "medidas exploratórias; não identificam objetos nem confirmam padrões"}
