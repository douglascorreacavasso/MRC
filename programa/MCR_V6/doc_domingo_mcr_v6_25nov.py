# -*- coding: utf-8 -*-
r"""Acrescenta no documento único da lista de domingo a seção "15 – MCR v6: ferramentas de padrão para qualquer massa de dados (acréscimos de 25/11/2026)"
(Claude, regra do doug de 22/11 17:20: conferir o programa contra o documento e acrescentar o que foi pedido a mais).
- Só ACRESCENTA no fim do arquivo; não mexe em nenhum texto que já existe.
- Trava: FORJA\TRAVA_DOCUMENTO_DOMINGO.json (uma conversa por vez; abandonada após 20 min). Word aberto: sai sem mexer.
- Backup antes: E:\BACKUPS_CLAUDE\LISTA_DOMINGO_antes_mcr_v6_25nov.docx (um só). Se a seção já existir, não duplica.
- Os números vêm de INVENTARIO_22NOV\final25nov_b\inventario_resultado.json (lido na hora). Com --teste: trabalha numa CÓPIA."""
import json
import os
import shutil
import subprocess
import sys
import time

import docx

DOC = r'C:\Users\Douglas\Downloads\LISTA DESENVOLVER DOMINGO 9.00 - DESENVOLVIMENTO.docx'
TRAVA = r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\TRAVA_DOCUMENTO_DOMINGO.json'
BACKUP = r'E:\BACKUPS_CLAUDE\LISTA_DOMINGO_antes_mcr_v6_25nov.docx'
EU = 'thread MCR v6 ferramentas de padrão (Claude)'
TIT = '15 – MCR v6: ferramentas de padrão para qualquer massa de dados (acréscimos de 25/11/2026; conferido contra este documento)'
B_ = 'E:\\PROJETOS\\MCR - padro de dados massivos'
INV = B_ + '\\INVENTARIO_22NOV\\final25nov_b\\inventario_resultado.json'


def taxa(a, b):
    return f'{a} de {b}'


def montar(d):
    inv = json.load(open(INV, encoding='utf-8'))
    estilo_tab = next((t.style.name for t in d.tables if t.style is not None), None)
    H1, H2 = (lambda t: d.add_heading(t, 1)), (lambda t: d.add_heading(t, 2))
    P = d.add_paragraph
    B = lambda t: d.add_paragraph(t, style='List Bullet')

    def tabela(cab, linhas):
        t = d.add_table(rows=1, cols=len(cab))
        if estilo_tab:
            t.style = estilo_tab
        for i, c in enumerate(cab):
            t.rows[0].cells[i].text = c
            for run in t.rows[0].cells[i].paragraphs[0].runs:
                run.bold = True
        for l in linhas:
            cel = t.add_row().cells
            for i, c in enumerate(l):
                cel[i].text = c
        d.add_paragraph('')

    H1(TIT)
    P('Escrito pelo Claude em 25/11/2026, a pedido do doug (22/11 17:18: "o MCR não tem que ter só os fantasmas, ele tem vários; tem de reconhecer padrões que nem o Fable 5.2 '
      'consegue, em qualquer tipo de massa de dados: visual, audível ou numérica"; 17:20: conferir contra este documento e acrescentar o que foi pedido a mais). Infraestrutura '
      'minha; nada disto é aprendizado do Nerael. Programa: ' + B_ + '\\MCR_V6 (o v5 em MCR_V4 continua intacto e roda junto). Esta seção NÃO repete a de 22/11 noite (padrão-base, '
      'famílias da Mega); ela cobre as ferramentas gerais.')

    H2('1. O que o MCR deve conseguir (regra de ouro do item 15/16: o algoritmo de padrão é um só, o que muda por área é o extrator)')
    B('Analisar sozinho (modo AUTOMÁTICO): o doug aponta uma pasta e o MCR descobre o que há nela (tabelas, sorteios, imagens, áudio, vídeo), transforma cada tipo em séries '
      'e roda as mesmas ferramentas. Linha de comando: mcr6.py --pasta <pasta> --saida <pasta>.')
    B('Procurar onde o doug manda (modo DIRIGIDO): "procure padrões nesta pasta" com --foco tabelas,audios,imagens,videos, e --pista COLUNA:INI:FIM para mostrar um pedaço e pedir as '
      'variações dele (mesmo desenho com outra altura, esticado no tempo, invertido, espelhado, incompleto, em outra coluna). O resultado vai para 5 gavetas: confirmadas, variações '
      'estruturais, quase, hipóteses fantasmas e buscas pendentes. Nunca declara "não existe".')
    B('Toda ferramenta compara o que achou com o ACASO do mesmo jeito: a busca inteira é repetida em substitutos que mantêm a textura da série (fase aleatória, AR(1), deslocamento '
      'por coluna) e vale o máximo da família; sem isso nada vira achado. Se o controle embaralhado acusar padrão, o estudo é suspeito.')

    H2('2. As ferramentas (conferência contra o documento)')
    tabela(['Ferramenta (arquivo)', 'O que acha', 'Estado em 25/11'], [
        ['Perfil de matriz (mcr6_ferramentas)', 'mesmo desenho repetido, qualquer altura, também com o tempo esticado ou encolhido e entre colunas (item "Matrix Profile / DTW")', 'Feito; limite medido na seção 4'],
        ['Episódios (mcr6_ferramentas)', 'sequências de eventos A depois B depois C com atraso (mineração de sequências), com cauda de Poisson para eventos raros', 'Feito'],
        ['Ciclos multiescala e soma de ciclos', 'ritmo de p em p (pico, degrau, onda) em escalas 1, 2 e 4; padrão grande = soma de ciclos pequenos (decomposição)', 'Feito'],
        ['Grupos e fator oculto', 'colunas que andam juntas (e as opostas); variável latente que move várias colunas (análise paralela contra deslocamentos)', 'Feito'],
        ['Direção causal e contrafactual', 'quem puxa quem com atraso; o que acontece se a coluna for trocada por cópia deslocada', 'Feito'],
        ['Previsão com intervalo', 'só vale se bate o ingênuo por 25%; intervalo de 90% conferido fora da amostra', 'Feito'],
        ['MIC', 'relação de qualquer forma (ex.: em U) onde a correlação comum é zero', 'Feito'],
        ['Variáveis geradas e feixe (mcr6_crivo)', 'diferenças, razões, produtos, atrasos; poda de redundância; controle por cópias embaralhadas; busca em feixe com custo em bits e prova em trecho separado', 'Feito (milhares de variáveis; o desenho falava em milhões)'],
        ['Higiene dos dados (mcr6_crivo)', 'coluna duplicada, derivada por conta exata, cópia deslocada e vazamento do futuro', 'Feito'],
        ['Bateria do acaso (mcr6_crivo)', '14 provas "o sorteio é justo?" + calibração com loterias falsas; veredito NÃO DIFERE DO ACASO', 'Feito (a outra conversa corrigiu 3 provas e acrescentou a 15ª, o eco)'],
        ['Investigação guiada e padrão dentro de padrão (mcr6_guiado)', 'as variações de uma pista do doug; ritmo das rajadas', 'Feito; ritmo das rajadas com poder médio'],
        ['Biblioteca com estados (mcr6_guiado)', 'observado, hipótese, suportado, confirmado só com dado novo, refutado; reavaliação incremental', 'Feito (sem as 22.316 importações do ARCH)'],
        ['Extratores de áudio, vídeo e imagem (mcr6_extratores)', 'áudio: energia, brilho, fluxo, bandas; vídeo: brilho, cor, diferença, movimento, cortes; imagem: motivo repetido (também menor), simetria, varredura por linhas e colunas', 'Parcial: áudio e vídeo sintéticos acham o padrão plantado (3 de 3) mas dão alarme falso no ruído (veja a seção 4); imagem não achou o desenho repetido (0 de 3). Precisa de régua própria por tipo de sinal'],
        ['Telas do MCR (TELAS_V2)', '13 telas de protótipo', 'Falta: nenhuma tela do v6 existe (ver seção 3)'],
        ['Teste contra o Fable com gabarito lacrado', 'protocolo do item 15', 'Falta rodar para o v6'],
    ])

    H2('3. Formato da tela e onde ficam')
    B('Tela 02 Fontes ganha o detector de tipos: lista o que achou na pasta (tabelas, sorteios, imagens, áudio, vídeo) e quantos de cada, antes de calcular.')
    B('Tela 03 Investigar ganha dois botões: "Analisar esta pasta" (modo automático) e "Procurar aqui" (modo dirigido: escolher a pasta, os tipos e, se quiser, a pista).')
    B('Tela 04 Pistas mostra as 5 gavetas da investigação guiada; a pista pode ser um intervalo de uma coluna ou um trecho de imagem/áudio.')
    B('Tela 08 Prova do acaso mostra a bateria de 14 provas, o histograma dos p e o veredito; ao lado, a tabela de PODER (o que o MCR acha e o que escapa, por força do padrão).')
    B('Tela nova "Ferramentas": catálogo das ferramentas acima, quais rodaram, quanto custaram e o que cada uma achou; liga e desliga cada uma sem apagar nada.')
    B('O SUTIL (item 16) usa as mesmas ferramentas nas tabelas pequenas como famílias F9 a F14 (sutil\\mcr6_ponte.py); a ponte está nos 19 testes do SUTIL (19 de 19).')

    H2('4. Medida por prova (o que ele acha de verdade)')
    P('Em vez de afirmar, planta-se um padrão conhecido em ruído e mede-se o reencontro; cada sonda tem também uma versão só-ruído (controle). Rodada final de 25/11: '
      f'{inv["R"]} repetições por sonda (inventario_mcr.py; resultado em INVENTARIO_22NOV\\final25nov_b).')
    linhas = []
    for nome, v in inv['v6'].items():
        v5 = inv.get('v5', {}).get(nome)
        antes = '-' if not v5 else ('achou' if v5['plantado'].get('achou') else 'não achou') + (' (alarme no controle)' if v5['controle'].get('achou') else '')
        linhas.append([nome, taxa(v['acertos'], v['plantados']), taxa(v['alarmes'], v['controles']), antes])
    tabela(['Padrão plantado', 'v6 achou', 'Alarme falso no controle (qualquer ferramenta)', 'v5 de antes (critério generoso)'], linhas)
    if 'multimodal' in inv:
        P('Imagem, áudio e vídeo sintéticos (padrão plantado × só ruído):')
        tabela(['Teste', 'Achou', 'Alarme falso'], [[k, taxa(v['acertos'], v['plantados']), taxa(v['alarmes'], v['controles'])] for k, v in inv['multimodal'].items()])
    if 'bateria_acaso' in inv:
        b = inv['bateria_acaso']
        P(f'Bateria do acaso: {b["alarme_falso_em_loterias_justas"]} alarmes falsos em {b["loterias"]} loterias justas e {b["acertos_em_loterias_viciadas"]} acertos em {b["loterias"]} loterias com uma dezena 25% mais provável.')

    H2('5. O que ainda falta (honesto)')
    for t in ['Telas do MCR v6 (nenhuma existe); o importador GEP para o cérebro; as 22.316 importações do ARCH na biblioteca.',
              'Teste contra o Fable 5.2 com gabarito lacrado para as ferramentas novas (a régua combinada com o doug em 16/11).',
              'Extratores: calibrar o acaso de áudio e vídeo (as características têm textura própria, o substituto AR(1) não serve; hoje dão alarme falso) e melhorar o desenho repetido em imagem; falta passar arquivos reais do doug (fotos, músicas, vídeos).',
              'Bateria do acaso: com 1.500 sorteios ela acha 4 de 20 loterias com uma dezena 25% mais provável (poder baixo); alarme falso 1 de 20.',
              'Efeito pequeno escapa: o limite está na tabela da seção 4 (padrão fraco demais não se separa do acaso, nem pelo MCR nem por um modelo de linguagem).',
              'Variáveis geradas: milhares, não milhões; busca em placa de vídeo não foi feita.']:
        B(t)


def main():
    teste = '--teste' in sys.argv
    doc = DOC
    if teste:
        tmp = os.path.join(os.environ.get('TEMP', '.'), 'domingo_teste_copia_mcr_v6.docx')
        shutil.copy2(DOC, tmp)
        doc = tmp
    else:
        fim = time.time() + 40 * 60
        while os.path.exists(TRAVA):
            try:
                t = json.load(open(TRAVA, encoding='utf-8'))
            except (ValueError, OSError):
                t = {}
            if t.get('dono') == EU or time.time() - os.path.getmtime(TRAVA) >= 20 * 60:
                break
            if time.time() > fim:
                print('TRAVADO por', t.get('dono'), '- esperei 40 min e não mexi')
                return 2
            time.sleep(20)
        r = subprocess.run(['powershell', '-NoProfile', '-Command', '(Get-Process WINWORD -ErrorAction SilentlyContinue | Measure-Object).Count'], capture_output=True, text=True)
        if r.stdout.strip() not in ('0', ''):
            print('Word aberto - não mexi')
            return 3
        with open(TRAVA, 'w', encoding='utf-8') as fh:
            json.dump({'dono': EU, 'desde': time.strftime('%Y-%m-%dT%H:%M:%S'), 'o_que': 'acrescentar a seção 15 – MCR v6 (acréscimos de 25/11) no fim'}, fh, ensure_ascii=False)
    try:
        d = docx.Document(doc)
        if any(p.text.startswith('15 – MCR v6: ferramentas de padrão') for p in d.paragraphs):
            print('seção já existe - não dupliquei')
            return 0
        if not teste:
            os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
            shutil.copy2(DOC, BACKUP)
        n0 = len(d.paragraphs)
        montar(d)
        d.save(doc)
        d2 = docx.Document(doc)
        ok = sum(1 for p in d2.paragraphs if p.text.startswith('15 – MCR v6: ferramentas de padrão'))
        print(f'{"TESTE em cópia" if teste else "documento"}: parágrafos {n0} → {len(d2.paragraphs)}; seção nova {ok}/1')
        return 0 if ok == 1 else 1
    finally:
        if not teste and os.path.exists(TRAVA):
            try:
                if json.load(open(TRAVA, encoding='utf-8')).get('dono') == EU:
                    os.remove(TRAVA)
            except Exception:
                pass


if __name__ == '__main__':
    sys.exit(main())
