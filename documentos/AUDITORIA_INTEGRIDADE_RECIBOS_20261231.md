# Integridade dos recibos — candidato 31/12/2026

Base: `644f66a843729eb77014f0c6216ab8d5825edba0` (varredura controle geral). A auditoria externa
confronta o SHA canônico real da receita, inclui SHA da revisão no registro
nativo, verifica correspondência exata dos estágios e lê cada artefato uma
única vez para validar hash e JSON. Chaves repetidas, números não finitos e
artefatos inválidos são rejeitados. Metadados externos limitados a 32 MiB.
Receitas inválidas ficam explicitamente sem estágios verificados; não alteramos
os arquivos, resultados, catálogo, reservas ou peso neural. Recibo externo
continua apenas evidência candidata, nunca conclusão nativa.

## Evidência reproduzível (Linux, Python 3.12)

`python testes/test_integridade_recibos_externos.py -v`

Fixtures sintéticas isoladas: versão anterior 5/10 (5 falhas); candidata 10/10.
Casos: sucesso, receita adulterada, revisão alterada após auditoria, chave
duplicada, arquivo não regular, adulteração de artefato, symlink, estágio já
verificado, estágio ausente e JSON não finito. Não é teste de previsão ou
instalação Windows. Entrada HTTP continua utilizando as mesmas duas funções;
servidor nativo e perfil real não foram exercitados nesta rodada.
