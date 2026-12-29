# Contramedidas de integridade — MRC

A identidade da receita original (ID, SHA-256, revisão, estágios e operadores) não pode ser substituída por alternativas. Arquivado não significa concluído. O auditor independente verifica o último recibo de cada etapa, seu contrato, o estado terminal e o SHA-256 do artefato localizado dentro da própria execução. Não abre o conteúdo científico do artefato, não executa operadores, não grava na fila e não atribui validade científica ao hash de um resultado.

## Processo de recuperação

1. Preservar os artefatos e recibos verificados; não recalcular por rotina.
2. Recibo ausente ou artefato faltante/divergente: localizar evidência verificável do contrato original; sem ela, a etapa continua pendente até que um operador e seus dados sejam legitimamente validados.
3. Contrato divergente: reconciliar a versão original, sem sobrescrever as versões anteriores nem usar uma alternativa como prova equivalente.
4. Etapa bloqueada ou pulada: explicitar o pré-requisito original, preservar a pendência e resolver a entrada/protocolo antes de uma execução legítima.
5. Somente um recibo correspondente ao contrato e a um artefato íntegro, com estado terminal da execução, conta como prova de integridade. Integridade de arquivo não é validação científica.

## Integração candidata

- A API autenticada `GET /api/receitas-rastreio/receipt-audit` consulta apenas o projeto selecionado e os artefatos de cada execução.
- A interface exibe os totais ativos e os originais arquivados separadamente. A auditoria roda em leitura, uma vez ao término ou falha de cada estado de fila, e pode ser consultada manualmente.
- Nenhum algoritmo de cálculo, previsão, base privada, recibo ou fila de produção é alterado por esta funcionalidade.

## Validação

- 12 testes unitários isolados (contratos, estado terminal, prova ausente, adulteração, bloqueio, travessia de diretórios e arquivo histórico).
- 2 testes da rota em fixture isolada.
- 52 verificações da interface real em Edge com API simulada, seis estados de fila. Nenhuma análise de produção disparada.
- A rota integrada exige recompilação/homologação do backend Windows antes de ser promovida à instalação. O controle geral de interface anterior é retrocompatível com a versão 0.1.39.
