# MRC — Manual e estado de homologação

Idealização e desenvolvimento: Douglas Corrêa Cavasso. Canal desktop beta, versão 0.1.1. Base de revisão: commit 4866a076f3df94473a6baf01b47f5f21cb8c1992. Norma: [DOCUMENTA-O-BASE/PROTOCOLO.md](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/main/PROTOCOLO.md).

## Objetivo e arquitetura
MRC pesquisa padrões em dados, não é exclusivamente um sistema de loterias. Interface APP_V3, motores MCR_V4/MCR_V6 e ferramentas de pesquisa; laboratório JSON/TXT em ferramentas/calculos_json.py, catalogos_mrc.py e calculos_servidor.py. As hipóteses e evidências são persistidas em SQLite; a Mega é uma bancada retrospectiva. Consulte [contrato de cálculos](../CALCULOS_JSON.md) e [organização](../desktop/ORGANIZACAO.md).

## Instalação e uso
O [pipeline Windows](https://github.com/douglascorreacavasso/MRC/actions/workflows/windows-beta.yml) produz o kit quando todos os gates passam. Extraia o kit inteiro; execute MRC.exe ou Instalar_MRC.exe. WebView2 Runtime é requisito externo. Na primeira abertura vincule a pasta antiga com MEGA_REAL ou crie uma área nova. Projetos > Laboratório local > importe JSON/TXT. Para a Mega, execute a leva de 1M antes da de 5M. Não encerre o trabalhador à força; pause antes de atualizar. Não apague os SQLite e arquivos WAL/SHM. Desinstalação preserva dados fora da instalação.

## Histórico e homologação (mais recente primeiro)
### 0.1.1 — 15/12/2026
Causa confirmada do build anterior: teste usava context manager SQLite que faz commit/rollback, mas não fecha o arquivo. Corrigido fechamento explícito no teste e no pipeline legado. Documentada a fronteira correta da janela móvel do motor condicional e mantido o cálculo existente. A rotina de compilação passa a exigir instalação silenciosa, smoke instalado, reinstalação da mesma versão e desinstalação, com arquivo sentinela sintético. Adicionada detecção de versão superior/desconhecida e idioma do instalador em inglês. Resultado desta versão: consultar execução do Actions; nenhuma aprovação declarada antecipadamente.

### 0.1.0 — 15/12/2026
[Execução 49471223854](https://github.com/douglascorreacavasso/MRC/actions/runs/49471223854): REPROVADA. 25 testes, 23 sem falha reportada, 1 erro de limpeza SQLite (WinError 32), 1 ignorado (OpenCV ausente). Compilação e publicação do artefato não alcançadas. Ambiente Windows x64, CPython 3.12.10.

## Requisitos ainda não homologados
Interface nativa, ícone da barra de tarefas, capturas reais, upgrade histórico, recuperação/rollback, preservação de banco real do usuário, GPU, execução prolongada, Linux/macOS, tradução integral e release assinado: NÃO TESTADO ou incompleto. O smoke não é homologação completa. Não publicar versão estável com esses requisitos pendentes.

### Salvaguardas adicionais do build 0.1.1
O teste de instalação é restrito a runner GitHub hospedado, sem instalação anterior. Compilação manual não executa instalação/desinstalação de teste. Novos testes injetam falha e pausa em uma fila sintética de 25 amostras e verificam o checkpoint, retomada e ausência de recontagem. Não representam teste de interrupção física nem dos bancos Mega reais.

## Projetos universais — separação de escopo
A aba Projetos agora possui + Novo projeto e Seus projetos, com Mega pré-cadastrada. Abrir Mega libera exclusivamente suas telas históricas; novos projetos têm fontes e filas próprias. Arquivos são copiados localmente por hash, sem executar código. O motor inicial analisa correlações dentro de tabelas/abas, frequência/repetição textual, sintaxe Python e descritores de imagens. Ainda não cruza automaticamente arquivos distintos nem modalidades heterogêneas; limites de 64 MiB, 100 fontes, 20 mil linhas/100 colunas e 10 abas por planilha. O grafo local mostra proveniência real de filas e resultados, não uma rede neural. Os antigos gravadores GEP dependem de FORJA/CONTRATO_GRAFO_PROGRAMAS e mcr.gep.sqlite externos; integração com o Nerael não foi verificada. O tutorial mostra importação e execução por projeto. Corrigida falha Inno Setup 'BEGIN expected' de 49472144130; testes dessa rodada anteriores à compilação: 27 executados; instalador reprovado. Nova execução necessária.

Complemento: cruzamento entre arquivos tabulares por coluna-chave explicitamente escolhida (CSV/TXT tabular/JSON tabular/XLSX). Identificadores textuais exatos, rejeição de duplicados, interseção por chave, exclusão de ausentes por par, Pearson e correção Bonferroni; limites 20 fontes, 20 mil pares válidos e 2 milhões de células numéricas. Não combina automaticamente imagens/texto/código com valores. Visualização hierárquica de evidências reais por projeto, não rede neural. Teste sintético com ordem invertida de chaves incluído; execução pendente.

Revisão da navegação: corrigidos seletores múltiplos do JavaScript, preservado acesso aos outros históricos do inventário privado, botões de catálogo Mega de 1M e 5M e atalho de importação no cabeçalho do projeto. Pipeline exige teste Chromium com API real, projeto isolado, importação e execução de uma receita, abertura e fechamento do escopo Mega. Não equivale ao teste visual WebView2. O teste será avaliado pelo Actions, sem declarar aprovação antecipada.

### Correção de abertura e evidências visuais
A execução 49478645654 falhou antes de mostrar a tela inicial. Identificado no código um seletor singular (`$("#ini-recentes li")`) tratado como lista (`forEach`); substituído pelo seletor múltiplo. Adicionado link de recuperação para o importador Mega, mensagem explícita de erro na abertura, destaque do botão de importação e captura real de telas na navegação Chromium. Capturas só existirão quando a respectiva etapa do teste for alcançada. A atualização do código não modifica executáveis já instalados.
