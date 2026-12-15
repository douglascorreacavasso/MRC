"""Hipóteses declarativas e autoquestionamento persistente, sem editar resultados.
Propostas não são resultados. Auditorias são checks locais, não validação prospectiva.
"""
import contextlib
import hashlib
import json
import math
import sqlite3
import time
from pathlib import Path

CATALOG = "{\"versao\":1,\"hipoteses\":[{\"id\":\"geral:integridade\",\"dominio\":\"geral\",\"hipotese\":\"duplicatas ou fontes derivadas explicam o padrão\",\"teste\":\"hashes, linhagem e remoção de duplicatas\",\"nula\":\"não há associação após deduplicação\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"geral:ausentes\",\"dominio\":\"geral\",\"hipotese\":\"a ausência de valores é informativa\",\"teste\":\"comparar presença/ausência por grupo e tempo\",\"nula\":\"ausência independente do grupo\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"geral:regimes\",\"dominio\":\"geral\",\"hipotese\":\"existem mudanças de regime\",\"teste\":\"segmentação temporal e confirmação em janelas futuras\",\"nula\":\"distribuição estacionária\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"geral:anomalias\",\"dominio\":\"geral\",\"hipotese\":\"observações extremas são recorrentes\",\"teste\":\"MAD e validação em fonte independente\",\"nula\":\"extremos explicados pelo modelo nulo\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"geral:periodicidade\",\"dominio\":\"geral\",\"hipotese\":\"existe periodicidade residual\",\"teste\":\"autocorrelação e espectro após remover tendência\",\"nula\":\"sem pico além do nulo temporal\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"geral:robustez\",\"dominio\":\"geral\",\"hipotese\":\"o achado depende de poucos exemplos\",\"teste\":\"remoção de blocos e análise de sensibilidade\",\"nula\":\"efeito instável fora dos exemplos iniciais\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"geral:confundimento\",\"dominio\":\"geral\",\"hipotese\":\"uma terceira variável explica associação\",\"teste\":\"estratificação e controles negativos\",\"nula\":\"associação desaparece após ajuste\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"geral:escala\",\"dominio\":\"geral\",\"hipotese\":\"o achado depende da unidade ou resolução\",\"teste\":\"normalização por unidade e análise multiescala\",\"nula\":\"efeito não resiste a transformação justificável\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"geral:transferencia\",\"dominio\":\"geral\",\"hipotese\":\"o padrão se repete em outra fonte\",\"teste\":\"validação por fonte/grupo separado\",\"nula\":\"efeito não generaliza\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"geral:vazamento\",\"dominio\":\"geral\",\"hipotese\":\"informação posterior produz desempenho aparente\",\"teste\":\"auditar timestamps e treino/teste por ordem\",\"nula\":\"nenhuma informação futura disponível\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"geral:comparacoes\",\"dominio\":\"geral\",\"hipotese\":\"o melhor efeito é fruto de seleção múltipla\",\"teste\":\"família congelada, ajuste BY ou permutação do pipeline\",\"nula\":\"nenhum efeito além do acaso corrigido\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"geral:baseline\",\"dominio\":\"geral\",\"hipotese\":\"a complexidade não supera referência simples\",\"teste\":\"comparação pareada com baseline e intervalo\",\"nula\":\"ganho prático não positivo\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"valores:linear\",\"dominio\":\"valores\",\"hipotese\":\"duas variáveis têm dependência linear\",\"teste\":\"Pearson, resíduos e holdout\",\"nula\":\"correlação nula\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"valores:monotono\",\"dominio\":\"valores\",\"hipotese\":\"a relação é monotônica não linear\",\"teste\":\"Spearman e teste por blocos se temporal\",\"nula\":\"dependência monotônica nula\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"valores:nao_linear\",\"dominio\":\"valores\",\"hipotese\":\"há dependência não monotônica\",\"teste\":\"informação mútua com permutação e controle de viés\",\"nula\":\"independência\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"valores:atraso\",\"dominio\":\"valores\",\"hipotese\":\"uma série antecede outra\",\"teste\":\"lags pré-fixados e validação cronológica\",\"nula\":\"nenhum lag excede controle\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"valores:distribuicao\",\"dominio\":\"valores\",\"hipotese\":\"grupos têm distribuições diferentes\",\"teste\":\"KS ou distância de energia com reamostragem\",\"nula\":\"distribuições iguais\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"valores:interacao\",\"dominio\":\"valores\",\"hipotese\":\"um efeito depende da combinação de fatores\",\"teste\":\"modelo com interação versus aditivo em holdout\",\"nula\":\"interação não melhora baseline\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"valores:cauda\",\"dominio\":\"valores\",\"hipotese\":\"extremos coocorrem acima da referência\",\"teste\":\"probabilidade condicional de cauda e bootstrap\",\"nula\":\"coocorrência explicada por marginais\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"valores:calibracao\",\"dominio\":\"valores\",\"hipotese\":\"probabilidades previstas são mal calibradas\",\"teste\":\"Brier, curva de confiabilidade e grupos\",\"nula\":\"calibração compatível com incerteza\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"mega:uniformidade\",\"dominio\":\"mega\",\"hipotese\":\"frequências marginais divergem do sorteio uniforme\",\"teste\":\"simular sorteios de seis dezenas sem reposição\",\"nula\":\"uniformidade compatível\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"mega:pares\",\"dominio\":\"mega\",\"hipotese\":\"pares e trios recorrentes excedem o acaso\",\"teste\":\"nulo hipergeométrico e máximo por família\",\"nula\":\"sem excesso após seleção múltipla\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"mega:ausencia\",\"dominio\":\"mega\",\"hipotese\":\"tempo desde última ocorrência tem informação adicional\",\"teste\":\"previsão cronológica contra frequência e uniforme\",\"nula\":\"ganho não positivo\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"mega:repeticao\",\"dominio\":\"mega\",\"hipotese\":\"repetição entre sorteios depende da história\",\"teste\":\"distribuição hipergeométrica de interseções\",\"nula\":\"sorteios independentes\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"mega:cobertura\",\"dominio\":\"mega\",\"hipotese\":\"fechamentos aparentes vêm do tamanho do conjunto\",\"teste\":\"comparar conjuntos de mesma cardinalidade\",\"nula\":\"nenhum ganho além da cobertura\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"mega:espelho\",\"dominio\":\"mega\",\"hipotese\":\"transformação 61−n produz estrutura residual\",\"teste\":\"controle de simetria e teste prospectivo\",\"nula\":\"sem vantagem da transformação\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"mega:fantasma\",\"dominio\":\"mega\",\"hipotese\":\"subcenário residual repete-se fora da janela descoberta\",\"teste\":\"congelar fórmula e regime; controle nulo integral\",\"nula\":\"não replica\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"mega:regime\",\"dominio\":\"mega\",\"hipotese\":\"mudança de equipamento ou regra explica diferença\",\"teste\":\"metadados verificáveis e comparação por regime\",\"nula\":\"sem diferença ajustada\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"mega:astral\",\"dominio\":\"mega\",\"hipotese\":\"variáveis calendáricas são proxies do tempo\",\"teste\":\"controle de tendência, periodicidade e fonte temporal\",\"nula\":\"sem ganho incremental\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"mega:futuro\",\"dominio\":\"mega\",\"hipotese\":\"a fórmula usa dados indisponíveis antes do concurso\",\"teste\":\"reconstruir disponibilidade por data e teste cego\",\"nula\":\"sem vazamento\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"mega:ganho\",\"dominio\":\"mega\",\"hipotese\":\"a melhor receita retrospectiva tem ganho fora da amostra\",\"teste\":\"congelar seleção e medir Brier/acertos em concursos posteriores\",\"nula\":\"nenhum ganho replicado\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"mega:custo\",\"dominio\":\"mega\",\"hipotese\":\"cobertura aumenta acertos mas também custo\",\"teste\":\"normalizar por número de combinações e custo\",\"nula\":\"sem ganho sob orçamento igual\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"imagens:simetria\",\"dominio\":\"imagens\",\"hipotese\":\"há simetria geométrica além do fundo\",\"teste\":\"espelhamento com máscara e contraste nulo\",\"nula\":\"simetria explicada pelo fundo\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"imagens:textura\",\"dominio\":\"imagens\",\"hipotese\":\"texturas compartilham padrão espacial\",\"teste\":\"descritores locais e espectro 2D\",\"nula\":\"sem similaridade acima do controle\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"imagens:contorno\",\"dominio\":\"imagens\",\"hipotese\":\"contornos reaparecem em escalas diferentes\",\"teste\":\"descritores de forma com rotação/escala controladas\",\"nula\":\"sem recorrência de forma\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"imagens:cor\",\"dominio\":\"imagens\",\"hipotese\":\"distribuição de cor identifica grupos\",\"teste\":\"histograma normalizado e controle de iluminação\",\"nula\":\"cor não separa grupos independentes\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"imagens:compressao\",\"dominio\":\"imagens\",\"hipotese\":\"artefato de compressão gera similaridade\",\"teste\":\"comparar original/recompressão e metadados\",\"nula\":\"efeito não depende do codec\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"imagens:duplicata\",\"dominio\":\"imagens\",\"hipotese\":\"imagens quase idênticas repetem conteúdo\",\"teste\":\"hash perceptual com validação humana\",\"nula\":\"nenhuma duplicata confirmada\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"imagens:partes\",\"dominio\":\"imagens\",\"hipotese\":\"motivos locais persistem sob recorte\",\"teste\":\"correspondência de pontos e transformação geométrica\",\"nula\":\"correspondência casual\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"audios:ritmo\",\"dominio\":\"audios\",\"hipotese\":\"eventos sonoros têm ritmo recorrente\",\"teste\":\"autocorrelação de onsets e nulo por blocos\",\"nula\":\"sem periodicidade robusta\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"audios:harmonia\",\"dominio\":\"audios\",\"hipotese\":\"componentes espectrais reaparecem\",\"teste\":\"STFT, cromas e controle de afinação\",\"nula\":\"sem recorrência espectral\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"audios:timbre\",\"dominio\":\"audios\",\"hipotese\":\"descritores de timbre diferenciam fontes\",\"teste\":\"MFCC e separação por gravação\",\"nula\":\"não generaliza a novas gravações\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"audios:energia\",\"dominio\":\"audios\",\"hipotese\":\"energia muda em eventos\",\"teste\":\"RMS por janela e controle de ganho\",\"nula\":\"diferença explicada pelo volume\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"audios:ruido\",\"dominio\":\"audios\",\"hipotese\":\"ruído de fundo explica o padrão\",\"teste\":\"comparar silêncio, canal e SNR\",\"nula\":\"efeito desaparece sem ruído\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"audios:motivo\",\"dominio\":\"audios\",\"hipotese\":\"sequências acústicas repetem-se com velocidade distinta\",\"teste\":\"DTW com penalidade e controle embaralhado\",\"nula\":\"sem alinhamento superior ao nulo\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"audios:fase\",\"dominio\":\"audios\",\"hipotese\":\"dois canais exibem atraso consistente\",\"teste\":\"correlação cruzada e sincronização de relógio\",\"nula\":\"atraso não distinguível do controle\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"videos:cena\",\"dominio\":\"videos\",\"hipotese\":\"mudanças de cena coincidem com eventos\",\"teste\":\"diferença de histogramas e anotação independente\",\"nula\":\"sem excesso de coincidências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"videos:movimento\",\"dominio\":\"videos\",\"hipotese\":\"movimento apresenta periodicidade\",\"teste\":\"fluxo óptico após controle de câmera\",\"nula\":\"sem movimento residual periódico\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"videos:trajetoria\",\"dominio\":\"videos\",\"hipotese\":\"trajetórias repetem estrutura\",\"teste\":\"rastreamento, normalização espacial e controle\",\"nula\":\"sem recorrência de trajetória\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"videos:quadros\",\"dominio\":\"videos\",\"hipotese\":\"quadros duplicados explicam padrões\",\"teste\":\"hashes e timestamps de apresentação\",\"nula\":\"padrão persiste após deduplicar\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"videos:velocidade\",\"dominio\":\"videos\",\"hipotese\":\"efeito depende da taxa de quadros\",\"teste\":\"usar tempo real e reamostrar\",\"nula\":\"efeito não resiste à taxa\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"videos:oclusao\",\"dominio\":\"videos\",\"hipotese\":\"perda de rastreio cria movimento aparente\",\"teste\":\"máscara de oclusão e auditoria de confiança\",\"nula\":\"efeito explicado por erro de rastreio\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"videos:sequencia\",\"dominio\":\"videos\",\"hipotese\":\"ordem de cenas possui motivos recorrentes\",\"teste\":\"sequências de descritores e permutação por clipe\",\"nula\":\"nenhum motivo replicado\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"textos:lexico\",\"dominio\":\"textos\",\"hipotese\":\"termos recorrentes caracterizam grupos\",\"teste\":\"frequência normalizada, TF-IDF e holdout por documento\",\"nula\":\"sem diferença replicada\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"textos:coocorrencia\",\"dominio\":\"textos\",\"hipotese\":\"termos aparecem juntos além das marginais\",\"teste\":\"PMI com suporte mínimo e permutação\",\"nula\":\"coocorrência esperada pelas marginais\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"textos:sequencia\",\"dominio\":\"textos\",\"hipotese\":\"expressões recorrentes têm ordem significativa\",\"teste\":\"n-gramas contra texto embaralhado por documento\",\"nula\":\"sem excesso de sequências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"textos:tema\",\"dominio\":\"textos\",\"hipotese\":\"documentos compartilham estrutura temática\",\"teste\":\"agrupamento e avaliação por corpus independente\",\"nula\":\"grupos instáveis\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"textos:estilo\",\"dominio\":\"textos\",\"hipotese\":\"estilo distingue grupos após controlar tema\",\"teste\":\"descritores estilométricos e divisão por documento\",\"nula\":\"sem distinção independente\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"textos:negacao\",\"dominio\":\"textos\",\"hipotese\":\"similaridade textual ignora contradições\",\"teste\":\"pares com negação e revisão semântica\",\"nula\":\"sem diferença de classificação\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"textos:duplicacao\",\"dominio\":\"textos\",\"hipotese\":\"trechos copiados inflacionam evidência\",\"teste\":\"deduplicação aproximada e divisão por origem\",\"nula\":\"efeito não persiste\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"codigo:clones\",\"dominio\":\"codigo\",\"hipotese\":\"blocos repetem estrutura além de nomes\",\"teste\":\"tokens ou AST normalizada; não executar código\",\"nula\":\"sem clones estruturalmente relevantes\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"codigo:falha\",\"dominio\":\"codigo\",\"hipotese\":\"erros recorrentes compartilham caminho lógico\",\"teste\":\"análise estática e testes controlados\",\"nula\":\"sem causa comum demonstrada\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"codigo:dependencias\",\"dominio\":\"codigo\",\"hipotese\":\"ciclos de dependência concentram defeitos\",\"teste\":\"grafo de imports e comparação por módulo\",\"nula\":\"sem associação ajustada\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"codigo:complexidade\",\"dominio\":\"codigo\",\"hipotese\":\"complexidade prediz falhas futuras\",\"teste\":\"métrica estática, controle de tamanho e holdout temporal\",\"nula\":\"sem ganho sobre tamanho\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"codigo:invariancia\",\"dominio\":\"codigo\",\"hipotese\":\"fórmula viola propriedade matemática esperada\",\"teste\":\"teste metamórfico e oráculo independente\",\"nula\":\"propriedade preservada\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"},{\"id\":\"codigo:regressao\",\"dominio\":\"codigo\",\"hipotese\":\"mudança altera resultado antes aprovado\",\"teste\":\"fixtures congeladas e comparação tolerante\",\"nula\":\"sem regressão relevante\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica, não resultado experimental\"}],\"cruzamentos\":[{\"id\":\"cross:imagens+textos\",\"dominios\":[\"imagens\",\"textos\"],\"hipotese\":\"motivos visuais correspondem a descrições\",\"teste\":\"pares anotados por ID, contraste com descrições trocadas\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"},{\"id\":\"cross:audios+imagens\",\"dominios\":[\"imagens\",\"audios\"],\"hipotese\":\"mudança visual acompanha evento sonoro\",\"teste\":\"sequências sincronizadas por timestamp e controle de atraso\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"},{\"id\":\"cross:imagens+videos\",\"dominios\":[\"imagens\",\"videos\"],\"hipotese\":\"motivos estáticos reaparecem em quadros\",\"teste\":\"comparação por descritor e holdout por vídeo\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"},{\"id\":\"cross:audios+videos\",\"dominios\":[\"audios\",\"videos\"],\"hipotese\":\"eventos acústicos coincidem com movimento\",\"teste\":\"onsets e fluxo óptico em relógio comum, permutação por clipe\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"},{\"id\":\"cross:audios+textos\",\"dominios\":[\"audios\",\"textos\"],\"hipotese\":\"eventos de fala coincidem com trechos transcritos\",\"teste\":\"alinhamento por timestamp e revisão de erros de transcrição\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"},{\"id\":\"cross:textos+videos\",\"dominios\":[\"videos\",\"textos\"],\"hipotese\":\"descrições coincidem com cenas\",\"teste\":\"segmentos anotados e controle de legendas deslocadas\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"},{\"id\":\"cross:imagens+valores\",\"dominios\":[\"valores\",\"imagens\"],\"hipotese\":\"medidas numéricas se associam a características visuais\",\"teste\":\"chave de entidade explícita, descritores e validação por entidade\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"},{\"id\":\"cross:audios+valores\",\"dominios\":[\"valores\",\"audios\"],\"hipotese\":\"medidas acompanham eventos acústicos\",\"teste\":\"timestamp comum, controle de volume e atraso\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"},{\"id\":\"cross:valores+videos\",\"dominios\":[\"valores\",\"videos\"],\"hipotese\":\"medidas acompanham mudanças de movimento\",\"teste\":\"timestamp/entidade, controle de câmera e validação temporal\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"},{\"id\":\"cross:textos+valores\",\"dominios\":[\"valores\",\"textos\"],\"hipotese\":\"indicadores numéricos se associam a termos ou temas\",\"teste\":\"chave de documento, controle de tamanho e holdout\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"},{\"id\":\"cross:codigo+textos\",\"dominios\":[\"codigo\",\"textos\"],\"hipotese\":\"documentação corresponde a estrutura do código\",\"teste\":\"vínculo arquivo/função e versão, análise estática\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"},{\"id\":\"cross:codigo+valores\",\"dominios\":[\"codigo\",\"valores\"],\"hipotese\":\"métricas de código se associam a defeitos medidos\",\"teste\":\"identificador de versão, controle de tamanho\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"},{\"id\":\"cross:codigo+imagens\",\"dominios\":[\"codigo\",\"imagens\"],\"hipotese\":\"alterações de interface correspondem a alterações de código\",\"teste\":\"build e captura vinculados, comparação de regiões\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"},{\"id\":\"cross:codigo+videos\",\"dominios\":[\"codigo\",\"videos\"],\"hipotese\":\"regressões de código correspondem a eventos em vídeo\",\"teste\":\"build, cenário e tempo de evento explícitos\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"},{\"id\":\"cross:audios+codigo\",\"dominios\":[\"codigo\",\"audios\"],\"hipotese\":\"alterações de processamento correspondem a diferenças acústicas\",\"teste\":\"versão de algoritmo, fixture sonora e comparação espectral\",\"nula\":\"sem associação replicada após controlar alinhamento e dependências\",\"estado\":\"proposta\",\"origem\":\"MRC: síntese metodológica\"}],\"autoquestionamento\":[{\"tipo\":\"generalizado\",\"id\":\"proveniência\",\"pergunta\":\"Qual é a origem independente da evidência?\"},{\"tipo\":\"generalizado\",\"id\":\"alternativa\",\"pergunta\":\"Qual explicação mais simples produz o mesmo resultado?\"},{\"tipo\":\"generalizado\",\"id\":\"contradicao\",\"pergunta\":\"Que contraexemplo refutaria o achado?\"},{\"tipo\":\"generalizado\",\"id\":\"custo\",\"pergunta\":\"O ganho justifica recursos, latência e complexidade?\"},{\"tipo\":\"metricas\",\"id\":\"denominador\",\"pergunta\":\"O denominador e a unidade são comparáveis?\"},{\"tipo\":\"metricas\",\"id\":\"calibracao\",\"pergunta\":\"A métrica mede o objetivo ou apenas um substituto?\"},{\"tipo\":\"metricas\",\"id\":\"incerteza\",\"pergunta\":\"Qual intervalo, variância e tamanho de efeito?\"},{\"tipo\":\"metricas\",\"id\":\"multiplicidade\",\"pergunta\":\"Quantas escolhas foram feitas antes de obter o resultado?\"},{\"tipo\":\"padroes\",\"id\":\"estabilidade\",\"pergunta\":\"O padrão resiste a mudanças justificáveis de escala e janela?\"},{\"tipo\":\"padroes\",\"id\":\"nulo\",\"pergunta\":\"O pipeline inteiro produz o mesmo padrão em dados nulos?\"},{\"tipo\":\"padroes\",\"id\":\"fonte\",\"pergunta\":\"O padrão reaparece em uma fonte independente?\"},{\"tipo\":\"padroes\",\"id\":\"tempo\",\"pergunta\":\"O padrão continua depois de congelar a descoberta?\"},{\"tipo\":\"hipoteses\",\"id\":\"falsificacao\",\"pergunta\":\"Existe hipótese nula explícita e critério de rejeição prévio?\"},{\"tipo\":\"hipoteses\",\"id\":\"selecao\",\"pergunta\":\"A hipótese foi levantada depois de observar o teste?\"},{\"tipo\":\"hipoteses\",\"id\":\"dependencia\",\"pergunta\":\"A hipótese é redundante ou depende de outra?\"},{\"tipo\":\"hipoteses\",\"id\":\"conflito\",\"pergunta\":\"Quais evidências apoiam e contradizem a hipótese?\"},{\"tipo\":\"formulas\",\"id\":\"dominio\",\"pergunta\":\"A fórmula respeita domínio, limites, unidades e finitude?\"},{\"tipo\":\"formulas\",\"id\":\"oraculo\",\"pergunta\":\"Uma implementação independente retorna o mesmo resultado?\"},{\"tipo\":\"formulas\",\"id\":\"metamorfico\",\"pergunta\":\"Invariantes e monotonicidade são preservadas?\"},{\"tipo\":\"formulas\",\"id\":\"numerico\",\"pergunta\":\"Há cancelamento, overflow, arredondamento ou instabilidade?\"}],\"referencias\":[{\"url\":\"https://itl.nist.gov/div898/handbook/eda/eda.htm\",\"uso\":\"exploração, pressupostos e séries\"},{\"url\":\"https://scikit-learn.org/stable/common_pitfalls.html\",\"uso\":\"separação treino/teste e vazamento\"},{\"url\":\"https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html\",\"uso\":\"avaliação cronológica\"},{\"url\":\"https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.false_discovery_control.html\",\"uso\":\"comparações múltiplas\"},{\"url\":\"https://librosa.org/doc/latest/feature.html\",\"uso\":\"descritores acústicos\"},{\"url\":\"https://docs.opencv.org/4.x/d4/dee/tutorial_optical_flow.html\",\"uso\":\"movimento aparente\"},{\"url\":\"https://pmc.ncbi.nlm.nih.gov/articles/PMC7252536/\",\"uso\":\"testes metamórficos de software científico\"}]}"
BASE=json.loads(CATALOG)
MAX_PER_PASS=8
DOMAINS={"valores","textos","imagens","audios","videos","codigo"}
def db_open(e):
    e.HOME.mkdir(parents=True,exist_ok=True)
    db=sqlite3.connect(e.HOME/"autoquestionamento.sqlite",timeout=3)
    db.row_factory=sqlite3.Row
    db.execute("CREATE TABLE IF NOT EXISTS proposals(project TEXT,id TEXT,payload TEXT,PRIMARY KEY(project,id))")
    db.execute("CREATE TABLE IF NOT EXISTS audits(project TEXT,job TEXT,task INTEGER,payload TEXT,PRIMARY KEY(job,task))")
    db.execute("CREATE TABLE IF NOT EXISTS cursors(job TEXT PRIMARY KEY,last INTEGER NOT NULL)")
    return db

try:
    from . import periodos_mega as periodos
except ImportError:
    import periodos_mega as periodos
BASE['hipoteses'].extend(periodos.HYPOTHESES)

def plan(e,project,domains=None):
    info=e.projetos.require(e,project)
    selected=set(info["types"] if domains is None else domains)
    if not selected or not selected<=DOMAINS:raise ValueError("Modalidades de planejamento inválidas")
    sources=e.projetos.sources(e,project)
    picked=[h for h in BASE["hipoteses"] if h["dominio"]=="geral" or h["dominio"] in selected or (project=="mega" and h["dominio"]=="mega")]
    picked += [h for h in BASE["cruzamentos"] if set(h["dominios"])<=selected]
    # The source inventory determines applicability, not evidence of a match.
    available=set(info["types"])
    proposals=[]
    for h in picked:
        need=set(h.get("dominios",[]))
        if h.get("dominio") in DOMAINS:need.add(h["dominio"])
        entry={**h,"modalidades":sorted(need),"objetivo":info["objective"],"fontes_cadastradas":len(sources),
               "prerequisito":"alinhamento explícito por entidade/tempo; fontes independentes" if len(need)>1 else "dados adequados e hipótese nula congelada",
               "capacidade":"descritores iniciais WAV/vídeo disponíveis; protocolos completos e alinhamento ainda requerem confirmação" if need&{"audios","videos"} else "planejamento; verificar motor específico",
               "modalidades_no_projeto":need<=available}
        proposals.append(entry)
    # Pair hypotheses that have actual sources: no implied alignment or statistical result.
    tab=[s for s in sources if s["ext"] in {"csv","tsv","txt","json","xlsx","xlsm"}]
    if "valores" in selected:
        from itertools import combinations
        for a,b in list(combinations(tab[:20],2))[:40]:
            k="fontes:"+hashlib.sha256((a["digest"]+":"+a["ext"]+"|"+b["digest"]+":"+b["ext"]).encode()).hexdigest()
            proposals.append({"id":k,"dominio":"valores","hipotese":"As fontes compartilham relações numéricas replicáveis após alinhamento por chave",
              "nula":"nenhuma associação robusta após controle de multiplicidade","teste":"informar chave comum; cruzar fontes; reservar amostra independente",
              "estado":"proposta","origem":"inventário local de fontes","fontes":[{"nome":s["name"],"sha256":s["digest"],"ext":s["ext"]} for s in (a,b)],"capacidade":"cruzamento tabular existente; chave ainda não confirmada","objetivo":info["objective"]})
    with contextlib.closing(db_open(e)) as db,db:
        for item in proposals:
            db.execute("INSERT OR IGNORE INTO proposals VALUES (?,?,?)",(project,item["id"],json.dumps(item,ensure_ascii=False,allow_nan=False)))
    return {"novas_ou_reutilizadas":len(proposals),"selecionadas":sorted(selected)}

def audit_result(e,spec,result):
    op=spec.get("operacao");checks=[]
    def add(tipo,name,state,detail):checks.append({"tipo":tipo,"check":name,"estado":state,"detalhe":detail})
    add("hipoteses","validacao independente","pendente","Resultado disponível não demonstra generalização; reservar fonte/eventos independentes.")
    add("generalizado","explicacao alternativa","pendente","Comparar com referência simples, controles negativos e origem dos dados.")
    add("padroes","estabilidade","pendente","Repetir em janelas/fonte reservadas; não selecionar parâmetros usando o teste final.")
    def boolean(tipo,name,ok,detail):add(tipo,name,"passou" if ok else "falhou",detail)
    if op in {"binomial","hipergeometrica","simular_binomial","simular_hipergeometrica"}:
        from scipy.stats import binom,hypergeom
        n,k=spec["n"],spec["minimo"]
        ref=float(binom.sf(k-1,n,spec["p"]) if op.endswith("binomial") else hypergeom.sf(k-1,spec["populacao"],spec["favoraveis"],n))
        q=result.get("probabilidade_teorica")
        valid=isinstance(q,(int,float)) and math.isfinite(q) and 0<=q<=1
        boolean("formulas","dominio da probabilidade",valid,"p em [0,1]")
        boolean("formulas","oráculo SciPy",valid and math.isclose(q,ref,rel_tol=1e-9,abs_tol=1e-12),{"referencia":ref,"observado":q})
        if valid and k<n:
            next_q=e.exact({**spec,"minimo":k+1})["probabilidade_teorica"]
            boolean("formulas","monotonicidade da cauda",next_q<=q+1e-12,{"cauda_k":q,"cauda_kmais1":next_q})
        if op.startswith("simular_"):
            m=result.get("amostras",0);h=result.get("favoraveis",-1);v=result.get("estimativa")
            boolean("metricas","denominador e estimativa",m==spec["amostras"] and m>0 and 0<=h<=m and isinstance(v,(int,float)) and math.isclose(v,h/m,abs_tol=1e-12),"estimativa = favoráveis/amostras")
            add("metricas","intervalo amostral","informativo","Intervalo de uma simulação pode não cobrir o parâmetro; não equivale a erro automático.")
    elif op=="frequencia":
        v=spec["valores"];n=len(v);h=sum(x>=spec["limiar"] for x in v)
        boolean("metricas","contagem e denominador",result.get("observacoes")==n and result.get("favoraveis")==h and math.isclose(result.get("probabilidade_empirica",-1),h/n,abs_tol=1e-12),{"n":n,"favoraveis":h})
        reverse=e.exact({**spec,"valores":v[::-1]})
        boolean("formulas","invariancia a permutacao",reverse==result,"frequência simples independe da ordem")
    elif op in ("perfis_mega","periodos_astrais_mega"):
        n=result.get("n",0);a=result.get("acertos",-1);b=result.get("acertos_controle",-1)
        boolean("metricas","mesmo denominador e faixa",type(n) is int and n>0 and 0<=a<=6*n and 0<=b<=6*n,{"n":n,"acertos":a,"controle":b})
        f=result.get("fechamentos",-1);c=result.get("fechamentos_controle",-1);g=result.get("ganhos",-1);l=result.get("perdas",-1)
        boolean("formulas","identidade pareada",n>0 and all(0<=x<=n for x in (f,c,g,l)) and f-c==g-l,{"saldo":f-c,"ganhos_menos_perdas":g-l})
        add("hipoteses","seleção retrospectiva","pendente","Receitas selecionadas no histórico não demonstram vantagem futura; congelar e avaliar eventos posteriores.")
    elif op=="padrao_condicional":
        for stage in ("exploracao","teste"):
            x=result.get(stage,{})
            a=x.get("brier_candidato",-1);b=x.get("brier_controle",-1);g=x.get("ganho_brier",2)
            expected=len(spec["serie"])-spec["corte"] if stage=="teste" else spec["corte"]-max(spec["ordem"],10)
            boolean("metricas","Brier e suporte "+stage,0<=a<=1 and 0<=b<=1 and x.get("n")==expected and math.isclose(g,b-a,abs_tol=1e-10),{"ganho":g,"referencia":b-a,"n_esperado":expected})
        # A previsão de um prefixo não pode mudar quando o futuro é alterado.
        from itertools import islice
        k=min(spec["corte"],128)
        altered={**spec,"serie":spec["serie"][:k]+[1-v for v in spec["serie"][k:]]}
        first=list(islice(e.condicional.previsoes(spec),k))
        other=list(islice(e.condicional.previsoes(altered),k))
        boolean("padroes","invariancia ao futuro",first==other,"alteração do sufixo não altera previsões anteriores; não verifica proveniência externa")
    elif op=="auditoria_temporal":
        from scipy.stats import binom
        c=spec["corte"];a=spec["candidato"][c:];b=spec["controle"][c:]
        x=result.get("teste",{});g=sum(i>j for i,j in zip(a,b));l=sum(i<j for i,j in zip(a,b))
        boolean("metricas","saldo pareado e denominador",x.get("n")==len(a) and x.get("ganhos")==g and x.get("perdas")==l and x.get("saldo")==g-l,"recontagem independente da janela de teste")
        w=spec["bloco"];d=[sum(a[i:i+w])-sum(b[i:i+w]) for i in range(0,len(a)-w+1,w)]
        pos=sum(v>0 for v in d);neg=sum(v<0 for v in d);n=pos+neg
        q=float(binom.sf(pos-1,n,.5)) if n else 1.
        boolean("formulas","teste de sinal e ajuste",result.get("blocos_positivos")==pos and result.get("blocos_negativos")==neg and math.isclose(result.get("p_sinal_unilateral",-1),q,abs_tol=1e-12) and math.isclose(result.get("p_bonferroni",-1),min(1,q*spec["hipoteses"]),abs_tol=1e-12),"oráculo binomial; independência dos blocos não demonstrada")
    elif op=="analise_fonte":
        sub=result.get("resultados",{})
        if "audio" in sub:
            a=sub["audio"]
            for ch in a["medidas"]:
                peak=ch["pico_hz"]
                boolean("metricas","energia e faixa espectral",0<=ch["rms"]<=1 and (peak is None or 0<=peak<=a["taxa_hz"]/2),"RMS normalizado; frequência limitada por Nyquist")
        if "video" in sub:
            v=sub["video"]; rows=v["medidas"]
            boolean("metricas","quadros e intervalos",len(rows)==v["quadros_amostrados"] and len(rows)<=120 and all(0<=x["brilho"]<=1 and (x["mudanca_visual"] is None or 0<=x["mudanca_visual"]<=1) for x in rows),"descritores limitados; sem validar causalidade ou relógio")
            boolean("formulas","ordem temporal nominal",all(a["t_s"]<b["t_s"] for a,b in zip(rows,rows[1:])),"timestamps estimados pelo FPS")
            tr=v.get("trajetorias")
            if tr:
                tracks=tr["trajetorias"];ids={x["id"] for x in tracks}
                boolean("metricas","contagem de trajetórias",len(ids)==len(tracks)==tr["total_persistentes"]<=tr["total_iniciadas"],"IDs distintos e contagem consistente")
                times={x["t_s"] for x in rows}
                valid=True
                for track in tracks:
                    points=track["pontos"]
                    length=sum(math.dist(x["xy"],y["xy"]) for x,y in zip(points,points[1:]))
                    duration=points[-1]["t_s"]-points[0]["t_s"] if points else 0
                    valid=valid and len(points)>=3 and duration>0 and all(p["t_s"] in times and all(math.isfinite(v) for v in p["xy"]) and 0<=p["xy"][0]<160 and 0<=p["xy"][1]<90 for p in points) and all(x["t_s"]<y["t_s"] for x,y in zip(points,points[1:])) and math.isclose(track["comprimento_px"],length,rel_tol=1e-9,abs_tol=1e-9) and math.isclose(track["duracao_s"],duration,abs_tol=1e-9)
                boolean("formulas","continuidade e distância das trajetórias",valid,"Sem identidade semântica; comprimento em pixels da grade reduzida")
            for row in rows:
                mv=row.get("movimento")
                if mv and mv["estado"]=="estimado":
                    n=mv["pontos_validos"];k=mv["pontos_consenso"]
                    boolean("metricas","consenso do fluxo local",12<=n<=120 and 10<=k<=n and len(mv["vetores"])==n and math.isclose(mv["fracao_consenso"],k/n,abs_tol=1e-12) and mv["fracao_consenso"]>=.6 and 0<=mv["fracao_residual_maior_2px"]<=1 and .5<=mv["escala"]<=2,"transformação dominante não prova movimento de câmera")
    elif op=="protocolo_permutacao":
        q=result.get("p_permutacao");adjusted=result.get("p_ajustado")
        boolean("metricas","permutação e família", (q is None and adjusted is None) or (result["independencia_declarada"] and 1/(spec["permutacoes"]+1)<=q<=1 and math.isclose(adjusted,min(1,q*spec["familia"]),abs_tol=1e-12)),"Reteste exploratório, sem confirmação de independência")
    elif op=="cruzar_entidades":
        x=result["descoberta"];y=result["reserva"]
        boolean("hipoteses","separação por entidade",not set(result["entidades_descoberta"])&set(result["entidades_reserva"]) and x["n"]+y["n"]==result["pares"],"sem entidade repetida nas duas partições")
        boolean("metricas","suporte e faixa",all(z["r"] is None or (z["n"]>=10 and -1<=z["r"]<=1) for z in (x,y)),"correlação descritiva; independência real não comprovada")
    elif op=="cruzar_audiovisual" and result.get("operacao")=="estimativa_alinhamento_audiovisual":
        for ch in result.get("canais",[]):
            if ch["estado"]=="candidato_replicado":
                boolean("metricas","criterios congelados de alinhamento",ch["n_treino"]>=10 and ch["n_teste"]>=10 and ch["r_treino"]>=.55 and ch["r_teste"]>=.50 and ch["margem"]>=.10 and abs(ch["offset_candidato_s"])<=5,"critério heurístico, não certificação de relógio")
            else:add("padroes","alinhamento","pendente","Sem candidato suficientemente discriminado; não aplicar deslocamento automaticamente.")
    elif op=="cruzar_audiovisual":
        for ch in result.get("canais",[]):
            for stage in ("primeira_metade","segunda_metade"):
                x=ch[stage];r=x["r"]
                boolean("metricas","suporte e faixa audiovisual "+stage,(r is None or (x["n"]>=10 and -1<=r<=1)),"correlação exploratória; relógio nominal e offset precisam de validação")
    elif op=="cruzar_fontes":
        total=result.get("pares_testados",0)
        for x in result.get("correlacoes",[])[:10]:
            q=x.get("p",-1);r=x.get("r",2);adjust=x.get("p_bonferroni",-1)
            boolean("metricas","correcao e suporte",total>0 and 0<=q<=1 and -1<=r<=1 and x.get("n",0)>=10 and math.isclose(adjust,min(1,q*total),abs_tol=1e-12),{"a":x.get("coluna_a"),"b":x.get("coluna_b"),"pares":total})
        add("padroes","chave e independência","pendente","Confirmar alinhamento real e dependência entre observações; p corrigido não prova causalidade.")
    else:
        add("formulas","oráculo especializado","pendente","Não existe adaptador independente nesta rodada para "+str(op))
    return {"operacao":op,"checks":checks,"estado":"falha_detectada" if any(c["estado"]=="falhou" for c in checks) else "auditoria_parcial"}

def evidence_proposals(job,task,spec,result,audit):
    """Generate competing, falsifiable follow-ups from actual saved observations."""
    op=spec.get("operacao");out=[]
    def proposal(key,statement,null,test,observation,related):
        ident="evidencia:"+hashlib.sha256(json.dumps([op,key],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        out.append({"id":ident,"dominio":"resultado","hipotese":statement,"nula":null,"teste":test,"estado":"proposta",
                    "origem":"resultado persistido; hipótese derivada, não confirmação","referencia":{"job":job,"task":task},
                    "observacao":observation,"contrapontos":related,"capacidade":"requer confirmação independente"})
    if audit["estado"]=="falha_detectada":
        for check in audit["checks"]:
            if check["estado"]=="falhou":
                proposal(["falha",check["check"]],"A inconsistência em "+check["check"]+" pode ser reproduzida",
                         "o erro não se reproduz em fixture independente",
                         "congelar entrada e resultado; reproduzir com oráculo separado; não sobrescrever cálculo",check,["codigo:regressao","codigo:invariancia"])
    tables=[]
    if op=="cruzar_fontes":tables=[("cruzamento",result)]
    if op=="analise_fonte":
        sub=result.get("resultados",{})
        if isinstance(sub.get("valores"),dict):tables.append(("valores",sub["valores"]))
        tables.extend((str(k),v) for k,v in sub.get("planilhas",{}).items())
    if op=="analise_fonte":
        sub=result.get("resultados",{})
        if "audio" in sub:
            a=sub["audio"]
            for ch in a["medidas"]:
                if ch["pico_hz"] is not None:
                    proposal(["audio",spec["digest"],ch["canal"]],"O pico espectral do canal se repete em outras janelas","pico não é estável após controle de ruído e ganho","comparar espectros de janelas independentes; não confundir pico com identidade sonora",{"pico_hz":ch["pico_hz"],"canal":ch["canal"]},["audios:ruido","audios:harmonia","geral:robustez"])
        if "video" in sub:
            v=sub["video"];rows=v["medidas"];changes=[x["mudanca_visual"] for x in rows if x["mudanca_visual"] is not None]
            if changes:
                proposal(["video",spec["digest"]],"Mudanças visuais têm recorrência temporal","mudanças decorrem de câmera, iluminação ou compressão","comparar trechos reservados e controlar movimento de câmera",{"max_mudanca":max(changes),"quadros":len(rows)},["videos:movimento","videos:quadros","geral:robustez"])
    if op=="analise_fonte" and "video" in result.get("resultados",{}):
        motions=[r["movimento"] for r in result["resultados"]["video"]["medidas"] if r.get("movimento") and r["movimento"]["estado"]=="estimado"]
        if motions and any(x["fracao_residual_maior_2px"]>.1 for x in motions):
            proposal(["video-residual",spec["digest"]],"Vetores residuais podem indicar movimento local além da transformação dominante","resíduo explicado por oclusão, perspectiva, erro de rastreamento ou deformação","repetir em outros trechos e verificar correspondências com anotação independente",{"pares_estimados":len(motions),"fracao_residual_max":max(x["fracao_residual_maior_2px"] for x in motions)},["videos:movimento","videos:oclusao","videos:trajetoria"])
    if op=="analise_fonte" and "video" in result.get("resultados",{}):
        tr=result["resultados"]["video"].get("trajetorias",{})
        if tr.get("total_persistentes",0)>0:
            proposal(["video-trajetorias",spec["digest"]],"Trajetórias locais podem compartilhar um padrão de movimento recorrente","sem recorrência além da transformação dominante ou da seleção de pontos","comparar trajetórias em trechos independentes; controlar resolução, câmera, oclusão e duração",{"persistentes":tr["total_persistentes"],"interrupcoes":tr["interrupcoes"]},["videos:trajetoria","videos:oclusao","geral:robustez"])
    if op=="periodos_astrais_mega" and spec["grupo"]==6 and result.get("casos_seis"):
        proposal(["seis_contexto",spec["astro"],spec["periodo"],spec["microperiodo"]],"Fechamentos de seis devem ser comparados com contextos sem fechamento e receitas vizinhas","sem replicação além do acaso","consultar mapa de concursos, congelar parâmetros e testar concursos futuros",{"concursos":result["casos_seis"],"astro":spec["astro"],"periodo":spec["periodo"],"microperiodo":spec["microperiodo"]},["mega:periodos:seis_evento","mega:periodos:mapa_negativos","mega:periodos:redundancia"])
    for label,table in tables[:5]:
        for x in table.get("correlacoes",[])[:3]:
            if x.get("n",0)<10:continue
            key=[spec.get("digest"),spec.get("fontes"),label,x.get("fonte_a"),x.get("fonte_b"),x.get("a",x.get("coluna_a")),x.get("b",x.get("coluna_b"))]
            a=str(x.get("a",x.get("coluna_a")));b=str(x.get("b",x.get("coluna_b")))
            proposal(key,"A associação observada entre "+a+" e "+b+" é replicável",
                     "a associação desaparece após controle de fonte, tendência ou seleção",
                     "congelar par e direção; avaliar amostra independente e controles de confundimento",x,
                     ["geral:confundimento","geral:comparacoes","geral:integridade","geral:transferencia"])
    if op=="padrao_condicional" and result.get("teste",{}).get("ganho_brier",0)>0:
        proposal(["condicional",spec["ordem"]],"O contexto de ordem "+str(spec["ordem"])+" melhora a previsão fora da amostra de descoberta",
                 "ganho Brier não positivo em sequência independente","congelar parâmetros e validar em eventos posteriores",result["teste"],
                 ["geral:vazamento","geral:baseline","geral:comparacoes"])
    if op=="perfis_mega" and result.get("acertos",0)>result.get("acertos_controle",0):
        # Group by recipe family, not millions of identical follow-up questions.
        proposal(["mega",spec["peso"]//10,spec["grupo"]],"O ganho retrospectivo de uma família de perfis merece teste independente",
                 "não há ganho sobre conjunto de mesma cardinalidade em eventos posteriores",
                 "congelar família, tamanho e regra de seleção; comparar com referência uniforme e histórica",
                 {k:result.get(k) for k in ("n","acertos","acertos_controle","ganhos","perdas")},["mega:ganho","mega:cobertura","mega:futuro","geral:comparacoes"])
    return out

def observe_pass(e,job):
    j=e.status(job)
    if j.get("kind")=="ideias":return 0
    with contextlib.closing(db_open(e)) as db,db:
        db.execute("BEGIN IMMEDIATE")
        old=db.execute("SELECT last FROM cursors WHERE job=?",(job,)).fetchone()
        rows=e.aprendizado.read_batch(e,j,old[0] if old else 0)[:MAX_PER_PASS]
        count=db.execute("SELECT COUNT(*) FROM proposals WHERE project=? AND id LIKE 'evidencia:%'",(j["project"],)).fetchone()[0]
        for i,spec,result in rows:
            audit=audit_result(e,spec,result)
            if count<300:
                for item in evidence_proposals(job,i,spec,result,audit):
                    if count>=300:break
                    cur=db.execute("INSERT OR IGNORE INTO proposals VALUES (?,?,?)",(j["project"],item["id"],json.dumps(item,ensure_ascii=False,allow_nan=False)))
                    count+=cur.rowcount
            db.execute("INSERT OR IGNORE INTO audits VALUES (?,?,?,?)",(j["project"],job,i,json.dumps(audit,ensure_ascii=False,allow_nan=False)))
        if rows:db.execute("INSERT OR REPLACE INTO cursors VALUES (?,?)",(job,rows[-1][0]))
        return len(rows)

def refresh(e,project,domains=None):
    planned=plan(e,project,domains)
    audited=0
    for j in e.jobs(project)[:12]:
        audited+=observe_pass(e,j["id"])
    return {**planned,"amostras_auditadas_nesta_rodada":audited}

def report(e,project):
    info=e.projetos.require(e,project)
    with contextlib.closing(db_open(e)) as db:
        if project=="mega":
            with db:
                for h in periodos.HYPOTHESES:
                    db.execute("INSERT OR IGNORE INTO proposals VALUES (?,?,?)",(project,h["id"],json.dumps(h,ensure_ascii=False)))
        proposals=[json.loads(r[0]) for r in db.execute("SELECT payload FROM proposals WHERE project=? ORDER BY id",(project,))]
        total=db.execute("SELECT COUNT(*) FROM audits WHERE project=?",(project,)).fetchone()[0]
        failures=db.execute("SELECT COUNT(*) FROM audits WHERE project=? AND json_extract(payload,'$.estado')='falha_detectada'",(project,)).fetchone()[0]
        recent=[{"job":r["job"],"task":r["task"],**json.loads(r["payload"])} for r in db.execute("SELECT job,task,payload FROM audits WHERE project=? ORDER BY rowid DESC LIMIT 20",(project,))]
    # Simple lexical relevance only; scientific merit is not inferred from keywords.
    import re
    import unicodedata
    def terms(text):
        normalized="".join(c for c in unicodedata.normalize("NFKD",text.casefold()) if not unicodedata.combining(c))
        return set(re.findall(r"[a-z0-9]{4,}",normalized))-{"para","sobre","dados","pesquisa","padrao","padroes","procurar","investigar","projeto"}
    goal=terms(info["objective"])
    for h in proposals:
        h["relevancia_lexical"]=len(goal & terms(h["hipotese"]+" "+h["teste"]+" "+h["nula"]))
    proposals.sort(key=lambda x:(-x["relevancia_lexical"],0 if x.get("referencia") else 1,x["id"]))
    ids={h["id"] for h in proposals}
    relations=[{"de":h["id"],"para":k,"tipo":"contraponto a testar"} for h in proposals for k in h.get("contrapontos",[]) if k in ids]
    return {"propostas":proposals,"relacoes":relations,"total_auditado":total,"falhas_detectadas":failures,"auditorias_recentes":recent,"perguntas_base":BASE["autoquestionamento"],"referencias":BASE["referencias"],"escopo":"Amostragem limitada, verificações de fórmula e métrica; propostas não executadas automaticamente. Sem previsão garantida, sem alteração de resultados."}
