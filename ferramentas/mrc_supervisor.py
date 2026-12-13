"""Mantém o trabalhador das levas rodando até o pipeline concluir.

Reinicia o trabalhador quando ele cai, aplica espera crescente entre tentativas
e reinicia se ele ficar parado sem progresso. O trabalhador retoma do banco,
então nenhum resultado é perdido.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRABALHADOR = Path(__file__).with_name("mrc_duas_levas.py")
STATUS = ROOT / "MEGA_REAL" / "duas_levas_status.json"
LOG = ROOT / "MEGA_REAL" / "supervisor.log"
ESPERA_MAXIMA = 1800
INTERVALO = 30


def registrar(mensagem):
    carimbo = time.strftime("%Y-%m-%d %H:%M:%S")
    with LOG.open("a", encoding="utf-8") as arquivo:
        arquivo.write(f"{carimbo} {mensagem}\n")


def estado():
    """Segundos desde o último progresso; -1 quando o pipeline terminou."""
    try:
        documento = json.loads(STATUS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if documento.get("concluido"):
        return -1
    return time.time() - STATUS.stat().st_mtime


def main():
    if STATUS.exists():
        STATUS.replace(STATUS.with_name("duas_levas_status_anterior.json"))
    registrar(f"Supervisor iniciado (pid {os.getpid()}).")
    falhas = 0
    ultima_falha = 0.0
    while True:
        if estado() == -1:
            registrar("Pipeline já concluído. Encerrando.")
            return 0
        processo = subprocess.Popen([sys.executable, "-u", str(TRABALHADOR)], cwd=str(ROOT))
        registrar(f"Trabalhador iniciado (pid {processo.pid}).")
        while processo.poll() is None:
            time.sleep(INTERVALO)
            parado = estado()
            if parado is not None and parado > ESPERA_MAXIMA:
                registrar(f"Sem progresso há {int(parado)} s; reiniciando o trabalhador.")
                processo.terminate()
                try:
                    processo.wait(timeout=60)
                except subprocess.TimeoutExpired:
                    processo.kill()
                    processo.wait()
                break
        codigo = processo.returncode
        if codigo == 0 or estado() == -1:
            registrar("Pipeline concluído pelo trabalhador.")
            return 0
        agora = time.time()
        falhas = falhas + 1 if agora - ultima_falha < 60 else 1
        ultima_falha = agora
        if falhas >= 5:
            registrar("Cinco quedas seguidas em menos de um minuto; parando para não repetir a falha.")
            return 1
        espera = min(300, 15 * 2 ** (falhas - 1))
        registrar(f"Trabalhador saiu com código {codigo}; nova tentativa em {espera} s.")
        time.sleep(espera)


if __name__ == "__main__":
    raise SystemExit(main())
