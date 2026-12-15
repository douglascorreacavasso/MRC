# -*- coding: utf-8 -*-
"""MCR v6 · EXTRATORES (Claude, 22/11/2026). Regra de ouro do item 15/16: o algoritmo de padrão é UM só; o que muda por área é o extrator
(o que vira número). Cada extrator devolve uma matriz X (passos × características) + nomes, e as MESMAS ferramentas do mcr6_ferramentas
procuram os padrões: ritmo, motivo esticado, sequência de eventos, grupos, fatores ocultos...
Sem modelo de IA baixado: só FFT, bordas e estatística. Bibliotecas usadas: numpy, scipy, OpenCV/PIL (leitura de arquivo)."""
import os
import itertools

import numpy as np

from mcr6_ferramentas import ALFA, NS, achado, nulos_adapt, p_max, surr_fase, z


# ------------------------------------------------------------------ ÁUDIO
def extrair_audio(fonte, sr=None, hop_ms=20):
    """fonte = caminho .wav/.flac/.ogg ou (array, sr). Saída: passos de ~20 ms × [energia, brilho, fluxo (início de nota), cruzamentos, 6 bandas]"""
    if isinstance(fonte, tuple):
        y, sr = np.asarray(fonte[0], float), fonte[1]
    else:
        import soundfile as sf
        y, sr = sf.read(fonte, always_2d=False)
    y=np.asarray(y,float)
    if y.ndim==2: y=y.mean(axis=1)
    if y.ndim!=1 or not np.isfinite(y).all() or not np.isfinite(sr) or sr<=120 or not np.isfinite(hop_ms) or hop_ms<=0:
        raise ValueError("áudio inválido, não finito ou frequência de amostragem insuficiente")
    hop = int(sr * hop_ms / 1000)
    if hop<1: raise ValueError("janela de áudio menor que uma amostra")
    jan = hop * 2
    n = 1+(len(y) - jan) // hop
    if n<1: raise ValueError("áudio curto demais para uma janela de análise")
    if n*(jan//2+1)>30_000_000: raise ValueError("espectrograma acima do limite de memória; divida o áudio em partes")
    w = np.hanning(jan)
    espec = np.array([np.abs(np.fft.rfft(y[i * hop: i * hop + jan] * w)) for i in range(n)])
    f = np.fft.rfftfreq(jan, 1 / sr)
    energia = np.log1p(np.sqrt((espec ** 2).mean(1)) * 100)
    brilho = (espec * f).sum(1) / (espec.sum(1) + 1e-9)
    fluxo = np.r_[0, np.maximum(np.diff(np.log1p(espec), axis=0), 0).sum(1)]
    cz = np.array([np.mean(np.abs(np.diff(np.sign(y[i * hop: i * hop + jan])))) for i in range(n)])
    bordas = np.geomspace(60, min(sr / 2, 8000), 7)
    bandas = np.array([np.log1p(espec[:, (f >= a) & (f < b)].sum(1)) for a, b in zip(bordas[:-1], bordas[1:])]).T
    X = np.column_stack([energia, brilho, fluxo, cz, bandas])
    nomes = ["energia", "brilho", "fluxo", "cruzamentos"] + [f"banda{i + 1}" for i in range(bandas.shape[1])]
    return X, nomes, dict(sr=sr, hop_s=hop / sr, passos=n)


# ------------------------------------------------------------------ VÍDEO
def extrair_video(fonte, max_frames=2000, lado=96):
    """fonte = caminho do vídeo OU lista/array de quadros (H×W×3 ou H×W). Saída: passos × [brilho, R, G, B, diferença, movimento dx, dy, corte, nitidez]"""
    if type(max_frames) is not int or max_frames<1 or type(lado) is not int or lado<2:
        raise ValueError("limites de vídeo inválidos")
    if isinstance(fonte, (str, os.PathLike)):
        import cv2
        cap = cv2.VideoCapture(str(fonte))
        quadros = []
        try:
            while len(quadros) < max_frames:
                ok, fr = cap.read()
                if not ok:
                    break
                quadros.append(cv2.cvtColor(cv2.resize(fr, (lado, lado)), cv2.COLOR_BGR2RGB))
            fps = cap.get(cv2.CAP_PROP_FPS)
            if not np.isfinite(fps) or fps<=0: fps=25.0
        finally:
            cap.release()
    else:
        quadros, fps = [np.asarray(q) for q in itertools.islice(fonte,max_frames)], 25.0
    if not quadros: raise ValueError("vídeo vazio ou ilegível")
    Q=[]
    for q in quadros:
        if q.ndim==2: q=np.stack([q]*3,-1)
        elif q.ndim==3 and q.shape[2]==1: q=np.repeat(q,3,axis=2)
        elif q.ndim==3 and q.shape[2] in (3,4): q=q[:,:,:3]
        else: raise ValueError("formato de quadro inválido")
        if min(q.shape[:2])<2 or not np.isfinite(q).all(): raise ValueError("quadro vazio ou não finito")
        if Q and q.shape!=Q[0].shape: raise ValueError("quadros têm dimensões diferentes")
        Q.append(q.astype(np.float32))
    lin = []
    ant = None
    for q in Q:
        g = q.mean(2)
        if ant is None:
            dif, dx, dy = 0.0, 0.0, 0.0
        else:
            dif = float(np.abs(g - ant).mean())
            F = np.fft.fft2(g - g.mean()) * np.conj(np.fft.fft2(ant - ant.mean()))
            c = np.fft.ifft2(F / (np.abs(F) + 1e-9)).real
            dy, dx = np.unravel_index(np.argmax(c), c.shape)
            dy = dy - g.shape[0] if dy > g.shape[0] // 2 else dy
            dx = dx - g.shape[1] if dx > g.shape[1] // 2 else dx
        nit = float(np.abs(np.diff(g, axis=1)).mean() + np.abs(np.diff(g, axis=0)).mean())
        lin.append([g.mean(), q[..., 0].mean(), q[..., 1].mean(), q[..., 2].mean(), dif, dx, dy, 0.0, nit])
        ant = g
    X = np.array(lin)
    d = X[:, 4]
    X[:, 7] = (d > d.mean() + 3 * d.std()).astype(float)
    nomes = ["brilho", "R", "G", "B", "diferença", "movimento_x", "movimento_y", "corte", "nitidez"]
    return X, nomes, dict(fps=fps, passos=len(Q))


# ------------------------------------------------------------------ IMAGEM
def _cinza(fonte):
    if isinstance(fonte, np.ndarray):
        a = fonte.astype(np.float32)
    else:
        from PIL import Image
        with Image.open(fonte) as img:
            a = np.asarray(img.convert("L"), np.float32)
    return a.mean(2) if a.ndim == 3 else a


def extrair_imagem(fonte, lado=160):
    """duas matrizes de varredura: LINHAS (cada linha da imagem = um passo) e COLUNAS (cada coluna = um passo), com [brilho, contraste, borda, borda vertical]"""
    g = _cinza(fonte)
    import cv2
    if g.ndim!=2 or min(g.shape)<2 or not np.isfinite(g).all() or type(lado) is not int or lado<2:
        raise ValueError("imagem inválida, menor que 2x2 ou não finita")
    h, w = g.shape
    esc = lado / max(h, w)
    if esc < 1:
        g = cv2.resize(g, (max(2,int(w * esc)), max(2,int(h * esc))), interpolation=cv2.INTER_AREA)
    gy, gx = np.gradient(g)
    feats = lambda eixo: np.column_stack([g.mean(eixo), g.std(eixo), np.abs(gx).mean(eixo) + np.abs(gy).mean(eixo), np.abs(gx).mean(eixo)])
    nomes = ["brilho", "contraste", "borda", "borda_vertical"]
    return dict(linhas=(feats(1), nomes), colunas=(feats(0), nomes), imagem=g)


def _phase_random_2d(g, rng):
    F = np.fft.fft2(g - g.mean())
    ph = np.angle(np.fft.fft2(rng.standard_normal(g.shape)))
    return np.fft.ifft2(np.abs(F) * np.exp(1j * ph)).real + g.mean()


def _ncc_melhor(g, tile, ignora=None):
    import cv2
    if g.shape[0] < tile.shape[0] + 2 or g.shape[1] < tile.shape[1] + 2:
        return -1.0, (0, 0)
    r = cv2.matchTemplate(g.astype(np.float32), tile.astype(np.float32), cv2.TM_CCOEFF_NORMED)
    if ignora is not None:
        y, x, hh, ww = ignora
        r[max(0, y - hh + 1): y + hh, max(0, x - ww + 1): x + ww] = -2
    k = int(np.argmax(r))
    yy, xx = divmod(k, r.shape[1])
    return float(r[yy, xx]), (yy, xx)


def motivos_2d(g, rng, tam=14, ntiles=24, escalas=(1.0, 0.7, 1.4)):
    """o mesmo desenho (qualquer luz) repetido na imagem, também menor ou maior; nulo = imagens de fase aleatória (mesma textura, sem os desenhos)"""
    import cv2
    g = g.astype(np.float32)

    def busca(img):
        h, w = img.shape
        melhores = []
        gy, gx = np.gradient(img)
        pot = np.abs(gx) + np.abs(gy)
        cand = []
        for y in range(0, h - tam, tam // 2):
            for x in range(0, w - tam, tam // 2):
                cand.append((pot[y: y + tam, x: x + tam].mean(), y, x))
        cand.sort(reverse=True)
        usados = []
        for _, y, x in cand:
            if all(abs(y - a) > tam or abs(x - b) > tam for a, b in usados):
                usados.append((y, x))
            if len(usados) >= ntiles:
                break
        for y, x in usados:
            tile = img[y: y + tam, x: x + tam]
            if tile.std() < 1e-3:
                continue
            for f in escalas:
                im2 = img if f == 1.0 else cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
                ign = (y, x, tam, tam) if f == 1.0 else None
                c, pos = _ncc_melhor(im2, tile, ign)
                melhores.append((c, f, (y, x), pos))
        return max(melhores) if melhores else (-1, 1, (0, 0), (0, 0))

    real = busca(g)
    lo, hi = np.percentile(g, [5, 95])                   # nulo SEM o brilho extremo: um desenho forte deixava o substituto estruturado demais e escondia a repetição
    gw = np.clip(g, lo, hi)
    nulos = nulos_adapt(real[0], lambda: busca(_phase_random_2d(gw, rng))[0])
    p = p_max(real[0], nulos)
    out = []
    if p <= ALFA:
        out.append(achado("motivos_2d", "motivo_imagem", f"o mesmo desenho ({tam}×{tam}) volta na imagem" + ("" if real[1] == 1.0 else f", em tamanho ×{1 / real[1]:.2g}") +
                          f": posições {real[2]} e {tuple(int(v / real[1]) for v in real[3])}, semelhança {real[0]:.2f}", real[0], p, escala=real[1], origem=real[2], destino=real[3]))
    return out


def simetria_2d(g, rng):
    """espelho esquerda-direita / cima-baixo, comparado com imagens de fase aleatória"""
    def sim(img):
        a = img - img.mean()
        r = []
        for flip in (np.fliplr(a), np.flipud(a)):
            r.append(float(np.sum(a * flip) / (np.sqrt(np.sum(a * a) * np.sum(flip * flip)) + 1e-12)))
        return max(r), int(np.argmax(r))
    real, eixo = sim(g)
    nulos = nulos_adapt(real, lambda: sim(_phase_random_2d(g, rng))[0])
    p = p_max(real, nulos)
    return [achado("simetria_2d", "simetria", f"imagem simétrica (espelho {'esquerda-direita' if eixo == 0 else 'cima-baixo'}), semelhança {real:.2f} contra {np.mean(nulos):.2f} do acaso", real, p, eixo=eixo)] if p <= ALFA else []
