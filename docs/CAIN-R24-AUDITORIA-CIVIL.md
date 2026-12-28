# Prova abstrata CAIN R24 de auditoria de instrumentos civis
Candidato autônomo, sem integração com o MRC ativo, com dados de sorteios, previsão, apostas, motores existentes, perfil de usuário ou interface. Sem instalar, sem promover, sem acessar banco de dados do MRC. Base remota 1c75ea5d36799a9b33e18572d2e62b91772855cb. O arquivo aceita somente dois cenários artificialmente produzidos (null/offset), semente inteira e diretório explícito de QA. Não importa bibliotecas, módulos ou dados do MRC.

## Qualificação estatística
Doze instrumentos independentes, oito repetições técnicas correlacionadas por instrumento, dois lotes independentes. Controle nulo com efeito zero; controle positivo de deslocamento sintético conhecido. Por construção, as repetições do mesmo instrumento não são observações independentes. A referência ingênua é o teste de sinais sobre as 96 repetições; comparação correta é o teste de sinais sobre as 12 unidades, agregadas por média, mediana ou média aparada. Cada método necessita de p <= 0,05 nos dois lotes, sem seleção retrospectiva de p. Não se trata de teste de previsão ou renovação de números.

CAIN R24 autêntico propõe três protocolos de agregação e confirmação. Replay tipado independente, erro de contrato rejeitado. O módulo de calibração só roda manualmente ou quando a referência ingênua discorda da verdade sintética (conhecida de antemão, não disponível em dados reais). Recibos reproduzíveis e rótulos objetivos, grafo CAIN R17 dedicado no SQLite da pasta QA; sem rede neural, pesos ou pulsos 3D. Nenhum aprendizado do MRC é alterado.

## Resultados
5/5 grupos QA locais, inclusive manifesto 33/33, plano real, fallback, dedup/reabertura, adulteração, isolamento e recusa de arquivo. Holdout fixo de sementes 1000–1199, 200 controles nulos independentes e 200 controles com deslocamento. Referência ingênua 44/200 alarmes falsos; média 1/200; mediana 0/200; média aparada 1/200. Todos detectaram 200/200 controles positivos. A vantagem é explicar o erro por pseudorreplicação, não CAIN sobre um teste adequadamente agregado. Zero vs um alarme não estabelece superioridade; nenhum método foi escolhido pelo holdout, nem incorporado a grafo ou modelo. O resultado não implica qualquer capacidade de adivinhar eventos futuros. Ferramenta somente de demonstração sintética separada.

Comando QA: python programa/ferramentas/cain_r24_auditoria_civil/calibracao.py --profile <diretorio-qa-novo> --case null --seed 37 --manual
CI somente código sintético; não dispara workflows de distribuição/release. Não modificar app instalado ou fluxo de apostas/predição.

