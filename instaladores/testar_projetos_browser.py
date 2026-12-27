"""Teste real de navegação Chromium com API local e dados isolados; não é WebView2."""
import os
import json
import subprocess
import socket
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
PRINTS=ROOT/"dist"/"prints-projetos"
PRINTS.mkdir(parents=True,exist_ok=True)
# Independent fixture: a free local port and no unrelated background/network loop.
with socket.socket() as listener:
    listener.bind(("127.0.0.1",0))
    port=listener.getsockname()[1]
origin=f"http://127.0.0.1:{port}"
def open_previous_panel(page):
    # The current workspace deliberately lazy-mounts its legacy panel on expansion.
    expect(page.locator("#rr-workspace")).to_be_visible()
    legacy=page.locator("#conteudo > details.rr-legacy")
    expect(legacy).to_have_count(1)
    expect(legacy).not_to_have_attribute("open","")
    legacy.locator(":scope > summary").click()
    expect(legacy).to_have_attribute("open","")
with tempfile.TemporaryDirectory() as tmp:
    env=dict(os.environ,LOCALAPPDATA=tmp,MRC_PORT=str(port),MRC_DISABLE_AUTOMATIC="1")
    server=subprocess.Popen([sys.executable,str(ROOT/"programa/ferramentas/calculos_servidor.py"),"--sem-navegador"],cwd=ROOT,env=env)
    try:
        for _ in range(100):
            if server.poll() is not None:raise RuntimeError("Servidor encerrou")
            try:
                with urllib.request.urlopen(origin+"/api/session",timeout=.3) as r:
                    if r.status==200:break
            except OSError:time.sleep(.1)
        else:raise RuntimeError("Servidor não iniciou")
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            page=browser.new_page(viewport={"width":1360,"height":850})
            errors=[]
            page.on("pageerror",lambda e:(errors.append(str(e)),print("ERRO JAVASCRIPT:",str(e),flush=True)))
            page.add_init_script("localStorage.setItem('mcr3_tour_ok','true')")
            page.goto(origin+"/index.html")
            expect(page.locator("#splash-recuperacao")).to_be_hidden()
            if page.locator("#splash").is_visible():
                page.screenshot(path=str(PRINTS/"00-abertura-sem-sobreposicao.png"))
                assert page.evaluate("""() => {const a=document.querySelector('.barra').getBoundingClientRect(),b=document.querySelector('#splash-txt').getBoundingClientRect();return a.bottom<=b.top;}""")
            # Recovery path is tested independently with a deliberately unavailable historical bundle.
            recovery=browser.new_page(viewport={"width":600,"height":420})
            recovery.route("**/dados.js",lambda route:route.abort())
            recovery.goto(origin+"/index.html")
            expect(recovery.locator("#splash-recuperacao")).to_be_visible(timeout=12000)
            assert recovery.evaluate("""() => {const a=document.querySelector('#splash-txt').getBoundingClientRect(),b=document.querySelector('#splash-recuperacao').getBoundingClientRect();return a.bottom<=b.top;}""")
            recovery.screenshot(path=str(PRINTS/"00-recuperacao-sem-sobreposicao.png"))
            recovery.close()
            try:
                expect(page.locator("#inicio")).to_be_visible(timeout=15000)
            except AssertionError:
                page.screenshot(path=str(PRINTS/"erro-abertura.png"))
                raise AssertionError(f"Falha na abertura: {errors}")
            # New browser origin storage must not trigger another tutorial after the durable marker.
            page.wait_for_function("async () => (await window.MRC_API('tutorial')).seen")
            fresh=browser.new_page(viewport={"width":1360,"height":850})
            fresh.goto(origin+"/index.html")
            expect(fresh.locator("#inicio")).to_be_visible(timeout=15000)
            expect(fresh.locator("#mrc-demo")).to_have_count(0)
            fresh.locator("#bt-inicio-tour").click()
            expect(fresh.locator("#mrc-demo")).to_contain_text("DEMONSTRAÇÃO FICTÍCIA")
            fresh.screenshot(path=str(PRINTS/"00-tutorial-ficticio.png"))
            for _ in range(5):fresh.locator("#mrc-demo").get_by_role("button",name="Próximo").click()
            fresh.locator("#mrc-demo").get_by_role("button",name="Terminar").click()
            expect(fresh.locator("#inicio")).to_be_visible()
            assert len(fresh.evaluate("window.MRC_API('jobs?project=mega')"))==0
            fresh.close()
            page.locator('[data-modo="projetos"]').click()
            expect(page.locator("#pj-novo")).to_be_visible()
            expect(page.locator("#pj-mega")).to_be_visible()
            page.screenshot(path=str(PRINTS/"01-projetos.png"))
            expect(page.locator('#abas [data-tela="cinza"]')).to_have_count(0)
            page.locator("#pj-novo").click()
            page.get_by_label("Nome do projeto").fill("Pesquisa isolada")
            page.locator('#pj-form input[value="valores"]').check()
            page.locator("#pj-criar").click()
            # 0.1.14: abrir o projeto leva ao Painel; Projetos não mostra blocos 1/2/3.
            expect(page.locator("#mrc-titulo, #conteudo h2").first).to_contain_text("Painel")
            page.locator('#abas [data-tela="projetos"]').click()
            expect(page.locator("#conteudo")).not_to_contain_text("1 · Fontes")
            expect(page.locator("#pj-fontes")).to_have_count(0)
            page.locator('#abas [data-tela="fontes"]').click()
            expect(page.locator("#pj-fontes")).to_be_visible()
            page.locator('#abas [data-tela="varredura"]').click()
            expect(page.locator('#abas [data-tela="varredura"]')).to_be_visible()
            expect(page.locator('#abas [data-tela="cinza"]')).to_have_count(0)
            expect(page.locator("#rr-qstart")).to_be_visible()
            open_previous_panel(page)
            expect(page.locator("#vr-padroes-painel #pj-instrucoes")).to_be_visible()
            expect(page.locator("#pj-instrucoes")).to_contain_text("Lista atual vazia")
            page.locator("#pj-arquivo-padroes").set_input_files({"name":"teste.json","mimeType":"application/json","buffer":b'{"versao":1,"recursos":"cpu","calculos":[{"operacao":"binomial","n":2,"p":0.5,"minimo":1}]}'})
            expect(page.locator("#pj-calcular-lote")).to_be_enabled()
            page.locator("#pj-calcular-lote").click()
            expect(page.locator("#pj-instrucoes")).to_contain_text("1 / 1",timeout=20000)
            page.locator("#pj-instrucoes").scroll_into_view_if_needed()
            expect(page.locator("#pj-instrucoes .mrc-fila-row")).to_have_count(1)
            expect(page.locator("#pj-baixar-todos")).to_be_enabled()
            page.screenshot(path=str(PRINTS/"02-execucao-projeto-teste.png"))
            page.locator('#abas [data-tela="projetos"]').click()
            page.locator("#pj-mega").click()
            expect(page.locator('#abas [data-tela="cinza"]')).to_be_visible()
            page.screenshot(path=str(PRINTS/"03-mega-painel.png"))
            page.locator('#abas [data-tela="varredura"]').click()
            expect(page.locator("#rr-qstart")).to_be_visible()
            open_previous_panel(page)
            page.screenshot(path=str(PRINTS/"04-mega-importar-padroes.png"))
            expect(page.locator("#pj-instrucoes")).not_to_contain_text("1 / 1")
            expect(page.locator("#vr-padroes-painel #pj-importar-padroes")).to_be_visible()
            expect(page.locator("#vr-padroes-painel #pj-calcular-lote")).to_be_visible()
            expect(page.locator("#vr-padroes-painel #pj-pausar-lote")).to_be_visible()
            expect(page.locator("#vr-padroes-painel #pj-baixar-todos")).to_be_visible()
            page.screenshot(path=str(PRINTS/"05-varredura-botoes.png"))
            def fixture(n):
                return {"name":f"lote-{n}.json","mimeType":"application/json","buffer":json.dumps({"versao":1,"recursos":"cpu","calculos":[{"operacao":"binomial","n":i+1,"p":0.5,"minimo":1} for i in range(n)]}).encode()}
            page.locator("#pj-arquivo-padroes").set_input_files([fixture(3),fixture(1),fixture(2)])
            expect(page.locator("#pj-instrucoes")).to_contain_text("3 arquivo(s) importado(s)",timeout=20000)
            expect(page.locator("#pj-calcular-lote")).to_be_enabled(timeout=10000)
            expect(page.locator("#pj-instrucoes .mrc-fila-row [data-executar]")).to_have_count(3)
            page.locator("#pj-avancado > summary").click()
            page.locator("#pj-auditar-duplicidades").click()
            expect(page.locator("#pj-instrucoes")).to_contain_text("3 instruções repetidas · 3 distintas · 6 verificadas",timeout=20000)
            page.screenshot(path=str(PRINTS/"06-varredura-multi-importacao.png"))
            page.locator("#pj-calcular-lote").click()
            expect(page.locator("#pj-instrucoes")).to_contain_text("Lote: concluido",timeout=30000)
            result=page.evaluate("window.MRC_API('batch-status?project=mega')")
            assert result["totals"]==[1,2,3] and result["done"]==3,result
            page.screenshot(path=str(PRINTS/"07-varredura-lote-concluido.png"))
            page.on("dialog",lambda d:d.accept())
            page.locator("#pj-instrucoes").get_by_role("button",name="Confirmar downloads e limpar").click()
            expect(page.locator("#pj-instrucoes")).to_contain_text("Lista atual vazia")
            assert len(page.evaluate("window.MRC_API('jobs?project=mega')"))==3
            page.locator('#abas [data-tela="grafo"]').click()
            expect(page.locator("#gr-diagnostico")).to_contain_text("0 isolados")
            expect(page.locator("#gr-diagnostico")).to_contain_text("280 relações medidas recuperadas")
            page.locator("#gr-organizar").click()
            page.screenshot(path=str(PRINTS/"08-grafo-auditado.png"))
            page.locator('#abas [data-tela="hipoteses"]').click()
            open_previous_panel(page)
            expect(page.get_by_role("heading",name="Acervo recuperado de pesquisas")).to_be_visible()
            expect(page.get_by_role("heading",name="Biblioteca de hipóteses importadas")).to_be_visible()
            expect(page.get_by_role("heading",name="Laboratório de hipóteses e autoquestionamento")).to_be_visible()
            page.get_by_role("button",name="Levantar e autocruzar hipóteses").click()
            expect(page.get_by_text("42 propostas únicas persistidas",exact=False)).to_be_visible(timeout=20000)
            plan=page.evaluate("window.MRC_API('research-plan?project=mega')")
            assert len(plan["propostas"])>=42 and plan["total_auditado"]>=6,plan
            page.screenshot(path=str(PRINTS/"09-autoquestionamento.png"))
            # Sweep every visible application tab in two window sizes, both themes.
            tabs=page.locator("#abas [data-tela]").evaluate_all("(xs)=>xs.map(x=>x.dataset.tela)")
            for width,height in [(1360,850),(900,600)]:
                page.set_viewport_size({"width":width,"height":height})
                if width==900:page.locator("#bt-tema").click()
                for tab in tabs:
                    page.locator(f'#abas [data-tela="{tab}"]').click()
                    expect(page.locator("#conteudo")).to_be_visible()
                    page.wait_for_timeout(150)
                    page.screenshot(path=str(PRINTS/f"tela-{width}-{tab}.png"))
                    assert page.evaluate("""() => {const c=document.querySelector('#conteudo'),r=c.getBoundingClientRect();return r.width>0&&r.height>0;}"""),tab
            page.set_viewport_size({"width":1360,"height":850})
            page.locator('#abas [data-tela="cinza"]').click()
            expect(page.get_by_role("heading",name="Tons de cinza")).to_be_visible()
            page.locator('#abas [data-tela="projetos"]').click()
            expect(page.locator("#pj-mega")).to_contain_text("aberto")
            assert not errors,errors
            browser.close()
        print("Navegacao Chromium: OK; criação, isolamento, importação e execução local verificadas.")
    finally:
        server.terminate();server.wait(timeout=10)
