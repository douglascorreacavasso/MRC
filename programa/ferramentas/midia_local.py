"""Descritores locais, limitados e exploratórios. Nunca executa conteúdo importado."""
import math
import wave
import io
import numpy as np
from scipy.signal import periodogram

AUDIO={"wav"}
VIDEO={"avi","mp4","mov","mkv","webm"}
MAX_SECONDS=30
MAX_FRAMES=120
MAX_PIXELS=1920*1080

def audio(raw):
    with wave.open(io.BytesIO(raw),"rb") as w:
        rate=w.getframerate(); channels=w.getnchannels(); width=w.getsampwidth(); total=w.getnframes()
        if not 8000<=rate<=96000 or not 1<=channels<=8 or width not in (1,2,4):
            raise ValueError("WAV PCM: 8–96 kHz, 1–8 canais, 8/16/32 bits")
        count=min(total,rate*MAX_SECONDS)
        data=w.readframes(count)
    if len(data)!=count*channels*width or not count:raise ValueError("WAV vazio ou truncado")
    dtype={1:"u1",2:"<i2",4:"<i4"}[width]
    x=np.frombuffer(data,dtype=dtype).reshape(-1,channels).astype(np.float32)
    if width==1:x=(x-128)/128
    else:x/=2**(width*8-1)
    # Separate channels to avoid cancellation of opposite phases.
    metrics=[]
    for i in range(channels):
        y=x[:,i]; step=max(1,rate//2); energies=[]
        for offset in range(0,len(y),step):
            seg=y[offset:offset+step]
            energies.append({"t_s":offset/rate,"rms":float(np.sqrt(np.mean(seg*seg)))})
        f,p=periodogram(y[:min(len(y),rate*4)],fs=rate,window="hann")
        peak=float(f[1+np.argmax(p[1:])]) if len(f)>1 and np.max(p[1:])>0 else None
        metrics.append({"canal":i+1,"rms":float(np.sqrt(np.mean(y*y))),"pico_hz":peak,"energia_janelas":energies,"saturacao":float(np.mean(np.abs(y)>=.999))})
    return {"formato":"WAV PCM","taxa_hz":rate,"canais":channels,"duracao_s":total/rate,"analisados_s":count/rate,"truncado":count<total,"medidas":metrics,"status":"descritores exploratórios; pico dos primeiros 4 s, energia em janelas de 0,5 s"}

def video(path):
    import cv2
    cv2.setNumThreads(1)
    cap=cv2.VideoCapture(str(path),cv2.CAP_FFMPEG)
    try:
        if not cap.isOpened():raise ValueError("Vídeo ilegível ou codec não suportado")
        fps=float(cap.get(cv2.CAP_PROP_FPS));width=float(cap.get(cv2.CAP_PROP_FRAME_WIDTH));height=float(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if not all(math.isfinite(v) for v in (fps,width,height)) or not 1<=fps<=120 or min(width,height)<1 or width*height>MAX_PIXELS:raise ValueError("Vídeo exige FPS válido e resolução até 1920×1080 pixels totais")
        stride=max(1,math.ceil(fps/4));max_read=min(math.ceil(fps*MAX_SECONDS),3600)
        frames=[];prev=None;decoded=0
        for idx in range(max_read):
            ok,frame=cap.read()
            if not ok:break
            decoded+=1
            if frame.shape[0]*frame.shape[1]>MAX_PIXELS:raise ValueError("Quadro excede limite")
            if idx%stride:continue
            gray=cv2.resize(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),(160,90),interpolation=cv2.INTER_AREA)
            item={"t_s":idx/fps,"brilho":float(gray.mean()/255),"contraste":float(gray.std()/255),"mudanca_visual":None}
            if prev is not None:item["mudanca_visual"]=float(np.abs(gray.astype(np.int16)-prev.astype(np.int16)).mean()/255)
            frames.append(item);prev=gray
            if len(frames)>=MAX_FRAMES:break
        if not frames:raise ValueError("Nenhum quadro decodificado")
        return {"fps_nominal":fps,"dimensoes":[int(width),int(height)],"quadros_decodificados":decoded,"quadros_amostrados":len(frames),"medidas":frames,"limite_s":MAX_SECONDS,"status":"amostra inicial; tempo aproximado por FPS nominal, mudança visual não equivale a movimento de objeto"}
    finally:cap.release()


def cross_audio_video(a,v,offset):
    """Compare normalized RMS and visual change on explicit shared nominal clock."""
    if not math.isfinite(offset) or abs(offset)>30:raise ValueError("Deslocamento deve estar entre -30 e 30 segundos")
    # video t = audio t + offset. Only complete audio windows.
    bins={}
    for row in v["medidas"]:
        if row["mudanca_visual"] is None:continue
        k=math.floor((row["t_s"]-offset)*2+1e-9)
        bins.setdefault(k,[]).append(row["mudanca_visual"])
    out=[]
    for ch in a["medidas"]:
        pairs=[]
        for row in ch["energia_janelas"]:
            k=round(row["t_s"]*2)
            if row["t_s"]+.5>a["analisados_s"]+1e-9:continue
            if k in bins:pairs.append((k,row["rms"],float(np.mean(bins[k]))))
        # Separate initial and later windows; no p-value for autocorrelated observations.
        cut=len(pairs)//2
        def summarize(rows):
            if len(rows)<10:return {"n":len(rows),"r":None,"estado":"suporte_insuficiente"}
            x=np.asarray([r[1] for r in rows]);y=np.asarray([r[2] for r in rows])
            if x.std()<1e-12 or y.std()<1e-12:return {"n":len(rows),"r":None,"estado":"serie_constante"}
            return {"n":len(rows),"r":float(np.clip(np.corrcoef(x,y)[0,1],-1,1)),"estado":"exploratorio"}
        train,test=summarize(pairs[:cut]),summarize(pairs[cut:])
        out.append({"canal":ch["canal"],"janelas_pareadas":len(pairs),"primeira_metade":train,"segunda_metade":test})
    return {"operacao":"cruzamento_audiovisual","offset_s":offset,"canais":out,"estado":"exploratorio",
            "limite":"RMS versus diferença de quadros em janelas de 0,5 s; tempo nominal e offset informado, sem sincronização certificada, p-valor ou inferência causal. Segunda metade não é fonte independente."}
