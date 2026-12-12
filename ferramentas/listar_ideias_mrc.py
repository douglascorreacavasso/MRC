"""Gera propostas de experimentos combinando seis decisões independentes."""
import argparse
from itertools import product
from math import prod
from pathlib import Path


SINAIS = (
    "tempo desde a última inclusão da dezena por cada motor",
    "frequência com que a dezena fica imediatamente abaixo do corte",
    "ganho exclusivo da dezena no último bloco avaliado de cada motor",
    "variação da posição da dezena entre versões consecutivas de um motor",
    "persistência da dezena no grupo após retirar uma família de sinais",
    "mudança na coocorrência da dezena com o sorteio anterior entre janelas",
    "erro de calibração histórico da dezena fora do grupo de 36",
    "diferença de posição da dezena entre calendário real e calendário deslocado",
    "estabilidade da posição da dezena sob pequenas mudanças no horário astral",
    "divergência entre posição prevista e posição reconstituída para a dezena",
)
TRATAMENTOS = (
    "converter o sinal em percentis com distribuição estimada só no passado",
    "estimar o sinal com encolhimento em direção à média global",
    "usar a diferença do sinal entre janelas recente e longa",
    "remover a componente do sinal explicada pela frequência recente",
    "ponderar o sinal pela consistência entre blocos anteriores",
    "limitar extremos do sinal por quantis calculados no passado",
    "usar o limite inferior do sinal obtido por reamostragem em blocos",
    "separar o sinal em faixas e calibrar com suavização monotônica",
    "normalizar o sinal dentro de faixas de concordância entre motores",
    "subtrair do sinal a média de versões com calendário desalinhado",
)
APLICACOES = (
    "reordenar as 60 dezenas e selecionar seis",
    "desempatar a fronteira entre a sexta e a sétima colocadas",
    "montar o grupo de 20 diretamente do universo de 60",
    "reduzir o grupo de 36 para 20 protegendo o núcleo de consenso",
    "redistribuir vagas do grupo de 20 entre consenso e divergência",
    "propor até duas trocas no grupo de 36 com custo para expulsões",
    "montar um grupo de 36 com limite de vagas para motores redundantes",
    "acrescentar quatro candidatas externas ao grupo de 36",
    "montar um grupo de 40 que reserva vagas para dezenas sem apoio dos motores",
    "escolher entre dois grupos candidatos pela soma das notas nas dezenas divergentes",
)
CONTROLES = (
    "grupo uniforme do mesmo tamanho",
    "grupo original do mesmo tamanho com desempate rotativo",
    "frequência dos 60 concursos anteriores",
    "frequência dos 240 concursos anteriores",
    "escolha aleatória restrita às vagas que a regra pode alterar",
    "versão que usa o mesmo sinal sem transformação",
    "comitê de motores com pesos iguais",
    "comitê de motores com pesos congelados no primeiro bloco",
    "mesma regra com o sinal permutado dentro do concurso",
    "mesma regra com notas deslocadas em um bloco temporal",
)
ESTRESSES = (
    "retirada de uma família inteira de motores",
    "atraso de um concurso na chegada da fonte",
    "supressão intermitente de uma variável disponível",
    "mudança entre períodos de dois e três sorteios semanais",
    "redução pela metade da janela de ajuste",
    "introdução de empates artificiais nas pontuações de fronteira",
    "filtragem das variantes que produzem grupos idênticos",
    "separação dos concursos especiais em uma série à parte",
    "troca do índice de concurso por data como chave de junção",
    "reexecução com uma versão anterior dos motores e dos dados",
)
PLACARES = (
    "saldo de fechamentos ganhos e perdidos por concurso",
    "ganho de acertos por vaga alterada e custo de expulsões corretas",
    "estabilidade do ganho entre blocos cronológicos sem sobreposição",
    "taxa de inclusão das dezenas sorteadas separada por faixa de posição original",
    "tempo até acumular ganho líquido em previsões congeladas",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("saida", type=Path)
    args = parser.parse_args()
    eixos = (SINAIS, TRATAMENTOS, APLICACOES, CONTROLES, ESTRESSES, PLACARES)
    assert prod(map(len, eixos)) == 500_000
    assert all(len(set(eixo)) == len(eixo) for eixo in eixos)
    # Interlevar as aplicações e os sinais para diversificar as primeiras páginas.
    with args.saida.open("x", encoding="utf-8", newline="\n") as arquivo:
        for i, (controle, estresse, placar, tratamento, sinal, aplicacao) in enumerate(
            product(CONTROLES, ESTRESSES, PLACARES, TRATAMENTOS, SINAIS, APLICACOES), 1
        ):
            arquivo.write(
                f"{i:06d}. Usar {sinal}. Tratamento — {tratamento}. "
                f"Aplicação — {aplicacao}. Comparar com {controle}. "
                f"Testar sob {estresse}. Medir {placar}.\n"
            )


if __name__ == "__main__":
    main()
