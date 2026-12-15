# Organização e protocolo do MRC
Norma: https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/main/PROTOCOLO.md (seções 0, 5, 8, 9).
A raiz de distribuição (dist/Kit_MRC) contém MRC.exe, Instalar_MRC.exe, _internal, manifesto, checksums e LEIA-ME. A raiz Git contém fontes e receitas de compilação; binários ficam em artefatos de build, não no histórico Git.
- APP_V3: interface preservada.
- desktop: requisitos, ícone e instruções do empacotamento.
- ferramentas, MCR_V4, MCR_V6: motores e testes existentes.
- MEGA_REAL e pastas históricas: dados e estudos; não mover nesta revisão pois scripts legados dependem de caminhos fixos.
- testes: validação; .github/workflows: build Windows beta.
- iniciar_mrc_local.bat e rodar_*.bat: atalhos legados de desenvolvimento, não aplicativos finais.
O novo kit não é uma substituição integral do ambiente de pesquisa V5/V6; empacota a interface existente, executor JSON e levas Mega. O inventário privado não é embalado; se existir na pasta original vinculada, o servidor local o lê.
A instalação é por usuário, usa a pasta própria, não força encerramento do trabalhador e não remove dados. WebView2 deve estar instalado; a configuração vincula explicitamente a pasta do usuário. O kit ainda não possui rollback transacional, verificação de assinatura, instaladores Linux/macOS ou tela completa de atualização. Status beta: verificar resultado do workflow, testar UI e instalação/upgrade em Windows antes de homologar. Nenhum binário deve ser anunciado como disponível antes de conferir o artefato.

Beta 0.1.1: gate de instalação automatizado em Windows e registro em documentos/MRC.md; nenhuma homologação visual implícita.
