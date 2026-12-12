# Fusão prospectiva de regimes

{
  "medias": {
    "astral": 2.4,
    "continuo": 1.7,
    "uniao": 3.6,
    "tamanho_uniao": 33.8
  },
  "fechamentos_holdout": 1,
  "3095": {
    "resultado": [
      33,
      36,
      44,
      46,
      47,
      60
    ],
    "astral": {
      "grupo": [
        1,
        5,
        10,
        11,
        19,
        23,
        28,
        30,
        32,
        33,
        34,
        35,
        36,
        40,
        41,
        45,
        46,
        47,
        49,
        56
      ],
      "acertos": [
        33,
        36,
        46,
        47
      ]
    },
    "continuo": {
      "grupo": [
        2,
        7,
        9,
        11,
        13,
        15,
        21,
        23,
        25,
        33,
        35,
        42,
        44,
        45,
        46,
        49,
        53,
        55,
        56,
        60
      ],
      "acertos": [
        33,
        44,
        46,
        60
      ]
    },
    "uniao": {
      "grupo": [
        1,
        2,
        5,
        7,
        9,
        10,
        11,
        13,
        15,
        19,
        21,
        23,
        25,
        28,
        30,
        32,
        33,
        34,
        35,
        36,
        40,
        41,
        42,
        44,
        45,
        46,
        47,
        49,
        53,
        55,
        56,
        60
      ],
      "tamanho": 32,
      "acertos": [
        33,
        36,
        44,
        46,
        47,
        60
      ],
      "n_acertos": 6
    },
    "classificacao": "componentes prospectivos congelados; regra de união identificada após o resultado, portanto confirmação retrospectiva da fusão"
  },
  "regra": "usar união astral20 + contínuo20 quando tiver até 36 números; acima disso, usar o grupo com melhor média móvel causal de 60 concursos",
  "limite": "3095 valida os componentes; a fusão foi percebida depois do resultado e precisa ser congelada para 3096"
}