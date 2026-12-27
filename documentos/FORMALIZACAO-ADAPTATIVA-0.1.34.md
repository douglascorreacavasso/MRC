# MRC 0.1.34 — formalização adaptativa e fila serial

## Funcionamento
- Operador ausente ou formato incompatível: dez transformações explícitas de estruturas, chaves, listas, aliases e números, com geração composicional deduplicada (até 256 variantes), sem executar código arbitrário nem inventar fórmula.
- Rede local 16→16→10 ordena transformações; aprende formato, não resultado de sorteio. Validador e contraprova matemática nativa decidem execução. Caminhos anteriores podem ser reaplicados somente com nova validação dos valores.
- Etapa sem cálculo formalizável após tentativas recebe recibo pulada com motivo; não recebe crédito de cálculo concluído. A fila prossegue em série. Pausar/retomar são ações explícitas. Erros de integridade permanecem erros.
- Barra elegível = concluídas / (previstas − puladas). Se não existe nenhuma elegível, não há porcentagem. A cobertura integral continua separada; 100% elegível não significa 100% do escopo. Receitas concluídas com pulos não são consideradas integralmente concluídas.
- Entradas explícitas: formalization em etapa manual, hint começando com JSON: ou EXACT: (somente funções e parâmetros admitidos). Não há inferência semântica de linguagem livre sem evidência matemática.
- Fila automática começa por comando do usuário, preserva snapshots, ordem e recibos; não abre partições futuras nem gera palpites.

## Validação
- 17/17 verificações de backend em projetos sintéticos: conversões, composição, casos negativos, contraprova, pausa/retomada, memória com novos números, fila e denominadores.
- 7/7 verificações reais em navegador local isolado.
- Exemplo: 5 etapas previstas, 2 puladas, 3 calculadas → 100% elegível, 60% integral.
- Rede R1 sem ganho (10% top-1); R2 720 exercícios de treino, 180 inéditos de mesmas famílias de formato, 100% top-1 contra 10% fixo. Este teste não demonstra generalização semântica arbitrária nem capacidade de previsão.
- Nenhum dado privado, recibo de produção ou histórico de apostas incluído.
