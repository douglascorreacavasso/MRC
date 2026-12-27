# Auditorias externas — R36/R36B (MRC 0.1.36 candidato)

## O que entra no MRC

Uma fonte documental JSON imutável pelo SHA-256, registrada via API local existente `POST /api/source?project=mega&name=MRC-External-Audit-R36-R36B-....json`. O registro não inicia fila, análise genérica, treinamento ou promoção. A versão 0.1.35 consegue armazenar a fonte; a projeção científica e o aviso semântico exigem a extensão 0.1.36 candidata.

O pacote externo contém 112 recibos em bytes preservados, dois planos prérregistrados, provas consolidadas e relatórios de verificação. Os 447.888 valores agregados de controle foram re-hashados no momento da exportação. O documento contém os hashes referenciados dos checkpoints, não insere os dados de origem nem os valores brutos dos controles. A leitura futura valida o SHA do arquivo, os planos e as cadeias dos 112 recibos; não recalcula controles e não alega uma nova execução nativa.

## Limites científicos

R36: 43 protocolos, dois blocos temporais por protocolo. R36B: todos os 13 controles estruturais contra conjunto uniforme sem reposição. Seis associações aparentes por colunas independentes não se repetiram sob nulo justo. Nenhuma contraprova uniforme demonstrou diferença replicada, e nenhuma associação passou critério de incerteza Monte Carlo familiar. Isso não prova uma ausência universal de efeito nem vantagem preditiva. Blocos 1–2019 e 2020–2559, o último já consultado. Reserva/futuro lacrados.

## Integração e aprendizado de não repetir

- `/api/external-audits?project=mega`: lista auditorias válidas; documento ilegível ou alterado aparece como inconsistência.
- `/api/external-audits?project=mega&repeat_key=<SHA>`: aviso semântico, não bloqueio. O identificador usa método, características, parâmetro, controle, hash da fonte autorizada e partições. Mudar o nome ou a semente não transforma o mesmo experimento em validação inédita. Alterar um parâmetro, controle ou fonte modifica a identidade; a nova experiência ainda exige revisão.
- `/api/cognicao`: acrescenta seção separada `external_audits`; não atualiza tabelas de pulsos, provas nativas, memória operacional ou pesos neurais.
- Grafo de receitas: nós de auditoria/contraprova externa, ligados às receitas existentes e aos artefatos R35 cuja integridade foi confirmada. Sem contaminar contagens de recibos nativos.
- Auditoria documental excluída de entradas de cálculo genérico na extensão, inclusive análise de fontes e cruzamento.

## Segurança e rollback

O upload é idempotente por digest; a migração não altera ou apaga recepções originais. Antes do primeiro upload, efetuar backup SQLite online e checar integridade e catálogo; verificar depois o registro e arquivo físico. Não restaurar automaticamente um backup sobre alterações posteriores. O pacote específico contém dados de pesquisa local e permanece como arquivo autorizado do usuário, não é publicado com código-fonte.

Teste de contrato: `python testes/qa_auditoria_externa.py <caminho-do-documento-de-auditoria.json>`. A homologação isolada da integração exercita a API de fonte, backup, repetição, alteração falsa, grafo, UI, exclusão de análise genérica e preservação das tabelas/arquivos nativos. Não é uma nova versão instalada nem treinamento da rede.


## Estado da preparação 0.1.36

O projeto instalado 0.1.35 registrou uma fonte documental (backup íntegro, SHA verificado, nenhuma execução), e a fila de receitas permanece em 63/63, 194/194 etapas, 30 originais arquivadas. A 0.1.36 não inicia novas pesquisas, não altera essas receitas, não muda ícone e não contém o documento local privado no código ou instalador. O armazenamento local existente é preservado para a nova projeção.
