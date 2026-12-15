# MRC — documentação

**Idealização e desenvolvimento:** Douglas Corrêa Cavasso
*Desenvolvido com apoio de ferramentas de inteligência artificial.*

## Apresentação

O núcleo reutilizável está em `programa/motores/MCR_V4` e `programa/motores/MCR_V6`. O projeto Mega é uma bancada de pesquisa com resultados oficiais, fórmulas, grupos, cruzamentos e auditorias. Os estudos de cobertura ficam em `programa/pesquisas/SIGNO_SORTE_HOLDOUT10_06DEZ`.

Instale NumPy em um ambiente Python e execute na raiz do repositório:

python programa/ferramentas/mega_cruzamentos_temporais.py

## Recursos

- ver README

## Estrutura do repositório

- `index.html` — vitrine de distribuição.
- `programa/interface/` — painel.
- `programa/motores/` — motores e núcleo comum.
- `programa/config/` — configurações.
- `programa/ferramentas/` — utilitários.
- `programa/pesquisas/` — estudos e experiências externas.
- `Instalar_Windows.exe` — instalador candidato do painel, 0.1.1, testado em CI Windows; WebView2 Runtime necessário.
- `documentos/` — documentação.
- `scripts/` — manutenção.
- `instaladores/` — compilação e verificação de instalador.

## Como executar

Ver README do repositório.

## Estado da documentação

Esta página foi montada a partir dos arquivos que já existiam no projeto
(README.md, readme.md, DESENHO.md, INDICE.md, ARQUITETURA.md, MANUAL.md, INSTALACAO.md, MANUAL_DO_PROTOTIPO.md). O que ainda falta para a entrega completa, segundo o protocolo:
homologação física do candidato Windows, integração completa dos motores Python no aplicativo instalado, instaladores Linux/macOS, rollback integral e capturas revisadas. Consulte o README para preparar um workspace de compatibilidade.
