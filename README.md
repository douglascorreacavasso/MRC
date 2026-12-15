# MRC — Procurador de padrões

O núcleo reutilizável está em `programa/MCR_V4` e `programa/MCR_V6`. O projeto Mega é uma bancada de pesquisa com resultados oficiais, fórmulas, grupos, cruzamentos e auditorias. Os estudos de cobertura ficam em `programa/SIGNO_SORTE_HOLDOUT10_06DEZ`.

## Reproduzir os cálculos

Instale NumPy em um ambiente Python e execute na raiz do repositório:

```sh
python -m pip install numpy
python programa/ferramentas/mega_cruzamentos_temporais.py
python programa/ferramentas/mcr_sexta_dezena.py programa/SIGNO_SORTE_HOLDOUT10_06DEZ/FUSAO_HISTORICA_20_36/CONCURSO_A_CONCURSO.json auditoria.json
```

O primeiro comando de análise cruza frequência recente e transições entre sorteios anteriores, com grupos de 6, 20, 36 e 40. A base empacotada inclui o [concurso 3097 da Caixa](https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena/3097). O segundo comando reproduz a auditoria de cobertura com os grupos históricos gravados até o concurso 3094.

Rotinas legadas e geradores do painel em `programa/APP_V3` ainda têm dependências e caminhos da estação original. O inventário local de projetos fica fora da publicação. Os resultados históricos são experimentais.


## Estrutura organizada (15/12/2026)

- `programa/`: interface APP_V3, motores MCR_V4 e MCR_V6, configurações, ferramentas, dependências comuns e todo o acervo experimental. Os diretórios irmãos originais foram mantidos juntos para preservar referências relativas.
- `documentos/`: documentação e homologação.
- `scripts/`: auditoria de manutenção.
- `instaladores/`: fonte do instalador e testes, não entradas do usuário.
- `index.html`: vitrine de distribuição.

A reorganização não reexecuta experimentos antigos nem integra dependências ausentes da estação original. O inventário privado de projetos continua fora da distribuição. A interface existente trabalha com os resultados empacotados; seleção de arquivos inéditos e integração completa dos motores não são comprovadas por abrir o painel.

Normas: [PTSA](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/main/PTSA_PROTOCOLO_V1.0.md) e [Protocolo Universal](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/main/PROTOCOLO.md).
