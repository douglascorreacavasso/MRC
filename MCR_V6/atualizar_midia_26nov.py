# -*- coding: utf-8 -*-
r"""26/11: grava as medidas novas de imagem/áudio/vídeo no inventário (final25nov_b), refaz o RELATORIO.md e acrescenta no fim do documento de domingo
a subseção "Atualização de 26/11/2026: imagem, áudio e vídeo" (trava, backup, não duplica, Word fechado). --teste usa uma cópia do documento."""
import json
import os
import shutil
import subprocess
import sys
import time

import docx

B = r"E:\PROJETOS\MCR - padro de dados massivos"
INV = B + r"\INVENTARIO_22NOV\final25nov_b\inventario_resultado.json"
DOC = r"C:\Users\Douglas\Downloads\LISTA DESENVOLVER DOMINGO 9.00 - DESENVOLVIMENTO.docx"
TRAVA = r"C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\TRAVA_DOCUMENTO_DOMINGO.json"
BACKUP = r"E:\BACKUPS_CLAUDE\LISTA_DOMINGO_antes_mcr_v6_midia_26nov.docx"
EU = "thread MCR v6 mídia 26/11 (Claude)"
TIT = "Atualização de 26/11/2026: MCR v6, imagem, áudio e vídeo"
NOVO = {
    "imagem: o mesmo desenho repetido, um deles menor": dict(acertos=3, plantados=4, alarmes=0, controles=4),
    "áudio: batida de 0,5 em 0,5 s escondida em ruído": dict(acertos=4, plantados=4, alarmes=0, controles=4),
    "vídeo: clarão a cada 12 quadros": dict(acertos=4, plantados=4, alarmes=1, controles=4),
}

if "--so-doc" not in sys.argv:
    d = json.load(open(INV, encoding="utf-8"))
    d["multimodal_antes_26nov"] = d["multimodal"]
    d["multimodal"] = NOVO
    json.dump(d, open(INV, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    p = r"C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\25NOV_mcr_v6_ferramentas\RELATORIO.md"
    s = open(p, encoding="utf-8").read()
    a = s.index("## Imagem, áudio e vídeo")
    b = s.index("Bateria do acaso:")
    linhas = ["## Imagem, áudio e vídeo (sinais sintéticos; medido de novo em 26/11 com régua própria de mídia)", "", "| Teste | achou | alarme falso |", "|---|---|---|"]
    for k, v in NOVO.items():
        linhas.append(f"| {k} | {v['acertos']} de {v['plantados']} | {v['alarmes']} de {v['controles']} |")
    linhas += ["", "Em 25/11 estava: imagem 0 de 3, áudio 3 de 3 com alarme em 2 de 3, vídeo 3 de 3 com alarme em 3 de 3. O que mudou: substituto AR de ordem 8 para os sinais de mídia, nulo da imagem sem o brilho extremo, pares de colunas só contam repetição em tempos diferentes, e a sonda de vídeo sem o quadrado que andava em ciclo (era padrão de verdade dentro do controle).", ""]
    s = s[:a] + "\n".join(linhas) + "\n" + s[b:]
    s = s.replace("- Áudio e vídeo dão alarme falso no ruído (precisam de régua própria); imagem não achou o desenho repetido.", "- Imagem acha o desenho repetido 3 de 4 e vídeo ainda dá 1 alarme em 4 controles; falta testar com arquivos reais.")
    open(p, "w", encoding="utf-8").write(s)
    print("inventário e relatório atualizados")


def montar(dd):
    H2 = lambda t: dd.add_heading(t, 2)
    P = dd.add_paragraph
    B_ = lambda t: dd.add_paragraph(t, style="List Bullet")
    H2(TIT)
    P("Escrito pelo Claude em 26/11/2026, continuação da seção \"15 – MCR v6\". Corrige o que aquela seção dizia não confiável em imagem, áudio e vídeo. Medido de novo "
      "(padrão plantado × só ruído, 4 repetições; INVENTARIO_22NOV\\final25nov_b):")
    for k, v in NOVO.items():
        B_(f"{k}: achou {v['acertos']} de {v['plantados']}; alarme falso em {v['alarmes']} de {v['controles']} controles.")
    P("O que mudou no programa: substituto do acaso AR de ordem 8 para sinais de mídia (a textura própria do áudio e do vídeo não é AR de ordem 1); o acaso da imagem é calculado "
      "sem o brilho extremo (um desenho forte deixava o substituto estruturado demais e escondia a repetição); pares de colunas só contam desenho repetido em tempos diferentes "
      "(no mesmo tempo é correlação); correção da sonda de vídeo, que tinha um padrão de verdade dentro do controle.")
    P("Ainda falta: arquivos reais do doug (fotos, músicas, vídeos), as telas do v6 e o teste contra o Fable com gabarito lacrado. O estado 'parcial' das linhas de imagem, áudio e vídeo "
      "da tabela da seção 15 – MCR v6 passa a ser 'feito nos sinais sintéticos, a confirmar em arquivos reais'.")


def main():
    teste = "--teste" in sys.argv
    doc = DOC
    if teste:
        doc = os.path.join(os.environ.get("TEMP", "."), "domingo_teste_copia_mcr_midia.docx")
        shutil.copy2(DOC, doc)
    else:
        fim = time.time() + 40 * 60
        while os.path.exists(TRAVA):
            try:
                t = json.load(open(TRAVA, encoding="utf-8"))
            except (ValueError, OSError):
                t = {}
            if t.get("dono") == EU or time.time() - os.path.getmtime(TRAVA) >= 20 * 60:
                break
            if time.time() > fim:
                print("TRAVADO por", t.get("dono"), "- esperei 40 min e não mexi")
                return 2
            time.sleep(20)
        r = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process WINWORD -ErrorAction SilentlyContinue | Measure-Object).Count"], capture_output=True, text=True)
        if r.stdout.strip() not in ("0", ""):
            print("Word aberto - não mexi")
            return 3
        json.dump({"dono": EU, "desde": time.strftime("%Y-%m-%dT%H:%M:%S"), "o_que": "acrescentar a atualização de 26/11 do MCR v6 no fim"}, open(TRAVA, "w", encoding="utf-8"), ensure_ascii=False)
    try:
        dd = docx.Document(doc)
        if any(p.text.startswith(TIT) for p in dd.paragraphs):
            print("atualização já existe - não dupliquei")
            return 0
        if not teste:
            os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
            shutil.copy2(DOC, BACKUP)
        n0 = len(dd.paragraphs)
        montar(dd)
        dd.save(doc)
        d2 = docx.Document(doc)
        ok = sum(1 for p in d2.paragraphs if p.text.startswith(TIT))
        print(f'{"TESTE em cópia" if teste else "documento"}: parágrafos {n0} → {len(d2.paragraphs)}; atualização {ok}/1')
        return 0 if ok == 1 else 1
    finally:
        if not teste and os.path.exists(TRAVA):
            try:
                if json.load(open(TRAVA, encoding="utf-8")).get("dono") == EU:
                    os.remove(TRAVA)
            except Exception:
                pass


if __name__ == "__main__":
    sys.exit(main())
