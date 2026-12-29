# Modo Criativo do MRC — candidato R3
**Estado:** candidato de interface, não instalação e não promoção; nenhuma alteração de fórmula, motor, dados, grafo, pesos ou modo Explorar.

- Aba por projeto, botão no painel e acesso isolado para arquivos legados.
- Expressões matemáticas explicitamente formalizadas ou exemplos sintéticos: parser de gramática restrita, AST imutável, operadores matemáticos permitidos, variáveis/parâmetros e orçamento de amostragem limitado, abstém em pontos indefinidos.
- Curvas paramétricas, parábolas, espirais, Lissajous, contornos implícitos e superfícies.
- Cenas sintéticas animadas: cilindro por fatias congruentes (volume invariante), círculo unitário/projeções de Euler e soma parcial de harmônicos matemáticos sem áudio. Tempo, câmera/escala e expressão são estados separados; animação encerra ao sair da bancada.
- Contratos versionados: `mrc-visual-math.v1`, `mrc-math-scene.v2`, `mrc-visual-aggregate.v1` e alternativas externas de câmera `mrc-visual-camera.v1`; ID de projeto obrigatório. A origem formal é declarada pelo usuário, o arquivo importado recebe SHA no cliente; ausência/contradição recebe abstenção. No escopo Mega, somente exemplos sintéticos e recibos agregados explícitos, não reconstrução de fórmulas.
- Recibo agregado genérico: `project_id`, fonte com rótulo e SHA declarado, linhas limitadas com `label,total,distinct,redundant` e identidade `total=distinct+redundant`; visual radial proporcional. Não inclui recibos reais, resultados ou exemplos privados. Não há API nova, gravação, rede ou uso de IA no módulo.
- Adaptador de câmera aceita somente geometria declarada (yaw/pitch/scale) com SHA de origem, sem permitir alterações de AST. Não afirma que câmera foi gerada por CAIN; integração com um provedor real ainda depende de contrato verificável.

## Teste local isolado
```sh
node --test testes/test_modo_criativo_contracts.cjs
```
A interface foi exercitada em navegador headless com backend e projetos fictícios. O teste do navegador não equivale a empacotamento/EXE de produção. O overlay Explorar existente deve ser reconciliado com o ramo estável antes de qualquer instalação; não substituir o índice do usuário por uma versão que perca seus controles. Não há mudança de versão ou instalador neste candidato.
