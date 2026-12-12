# Fantasmas por subcenário

{
  "casos": {
    "total": 586,
    "treino": 430,
    "validacao": 154,
    "holdout": 2
  },
  "esperado": {
    "treino": 17.916666666666668,
    "validacao": 6.416666666666667,
    "holdout": 0.08333333333333333
  },
  "elite": [
    {
      "formula": {
        "tipo": "par",
        "x": "relacional__tensos",
        "y": "auto__asp_ven_jup",
        "a": -5,
        "b": 3,
        "offset": 21
      },
      "familias": [
        "auto",
        "relacional"
      ],
      "treino": {
        "n": 430,
        "acertos": 18
      },
      "validacao": {
        "n": 154,
        "acertos": 9
      },
      "holdout": {
        "n": 2,
        "acertos": 0,
        "detalhes": [
          {
            "concurso": 3092,
            "missing": 39,
            "pred": 33,
            "acertou": false
          },
          {
            "concurso": 3094,
            "missing": 17,
            "pred": 43,
            "acertou": false
          }
        ]
      }
    },
    {
      "formula": {
        "tipo": "par",
        "x": "eventos__ceu_tens",
        "y": "auto__asp_lua_sat",
        "a": 2,
        "b": -1,
        "offset": 39
      },
      "familias": [
        "auto",
        "eventos"
      ],
      "treino": {
        "n": 430,
        "acertos": 16
      },
      "validacao": {
        "n": 154,
        "acertos": 9
      },
      "holdout": {
        "n": 2,
        "acertos": 0,
        "detalhes": [
          {
            "concurso": 3092,
            "missing": 39,
            "pred": 2,
            "acertou": false
          },
          {
            "concurso": 3094,
            "missing": 17,
            "pred": 53,
            "acertou": false
          }
        ]
      }
    },
    {
      "formula": {
        "tipo": "par",
        "x": "auto__ano_pessoal_mega",
        "y": "evolutiva__sat_nodo",
        "a": 2,
        "b": 1,
        "offset": 43
      },
      "familias": [
        "auto",
        "evolutiva"
      ],
      "treino": {
        "n": 430,
        "acertos": 16
      },
      "validacao": {
        "n": 154,
        "acertos": 9
      },
      "holdout": {
        "n": 2,
        "acertos": 0,
        "detalhes": [
          {
            "concurso": 3092,
            "missing": 39,
            "pred": 40,
            "acertou": false
          },
          {
            "concurso": 3094,
            "missing": 17,
            "pred": 40,
            "acertou": false
          }
        ]
      }
    },
    {
      "formula": {
        "tipo": "trio",
        "x": "auto__lua_dign",
        "y": "sombras__tensao",
        "z": "auto__plu_signo",
        "a": 3,
        "b": -3,
        "c": -5,
        "offset": 48
      },
      "familias": [
        "auto",
        "sombras"
      ],
      "treino": {
        "n": 430,
        "acertos": 16
      },
      "validacao": {
        "n": 154,
        "acertos": 9
      },
      "holdout": {
        "n": 2,
        "acertos": 0,
        "detalhes": [
          {
            "concurso": 3092,
            "missing": 39,
            "pred": 26,
            "acertou": false
          },
          {
            "concurso": 3094,
            "missing": 17,
            "pred": 32,
            "acertou": false
          }
        ]
      }
    },
    {
      "formula": {
        "tipo": "trio",
        "x": "auto__asp_lua_ven",
        "y": "geografica__asc_signo",
        "z": "auto__asp_ura_plu",
        "a": -5,
        "b": 1,
        "c": -2,
        "offset": 53
      },
      "familias": [
        "auto",
        "geografica"
      ],
      "treino": {
        "n": 430,
        "acertos": 15
      },
      "validacao": {
        "n": 154,
        "acertos": 9
      },
      "holdout": {
        "n": 2,
        "acertos": 0,
        "detalhes": [
          {
            "concurso": 3092,
            "missing": 39,
            "pred": 48,
            "acertou": false
          },
          {
            "concurso": 3094,
            "missing": 17,
            "pred": 49,
            "acertou": false
          }
        ]
      }
    },
    {
      "formula": {
        "tipo": "trio",
        "x": "auto__natal_opos",
        "y": "geografica__nodo_asc",
        "z": "auto__asp_mer_jup",
        "a": -3,
        "b": -5,
        "c": 3,
        "offset": 34
      },
      "familias": [
        "auto",
        "geografica"
      ],
      "treino": {
        "n": 430,
        "acertos": 18
      },
      "validacao": {
        "n": 154,
        "acertos": 8
      },
      "holdout": {
        "n": 2,
        "acertos": 0,
        "detalhes": [
          {
            "concurso": 3092,
            "missing": 39,
            "pred": 26,
            "acertou": false
          },
          {
            "concurso": 3094,
            "missing": 17,
            "pred": 11,
            "acertou": false
          }
        ]
      }
    },
    {
      "formula": {
        "tipo": "par",
        "x": "auto__plu_retro",
        "y": "auto__lua_retro",
        "a": 1,
        "b": 3,
        "offset": 41
      },
      "familias": [
        "auto"
      ],
      "treino": {
        "n": 430,
        "acertos": 17
      },
      "validacao": {
        "n": 154,
        "acertos": 8
      },
      "holdout": {
        "n": 2,
        "acertos": 0,
        "detalhes": [
          {
            "concurso": 3092,
            "missing": 39,
            "pred": 42,
            "acertou": false
          },
          {
            "concurso": 3094,
            "missing": 17,
            "pred": 42,
            "acertou": false
          }
        ]
      }
    },
    {
      "formula": {
        "tipo": "par",
        "x": "auto__asp_net_plu",
        "y": "auto__asp_mer_ura",
        "a": 2,
        "b": 5,
        "offset": 38
      },
      "familias": [
        "auto"
      ],
      "treino": {
        "n": 430,
        "acertos": 16
      },
      "validacao": {
        "n": 154,
        "acertos": 8
      },
      "holdout": {
        "n": 2,
        "acertos": 0,
        "detalhes": [
          {
            "concurso": 3092,
            "missing": 39,
            "pred": 43,
            "acertou": false
          },
          {
            "concurso": 3094,
            "missing": 17,
            "pred": 8,
            "acertou": false
          }
        ]
      }
    },
    {
      "formula": {
        "tipo": "par",
        "x": "auto__lua_mansao",
        "y": "auto__asp_lua_sat",
        "a": 5,
        "b": 3,
        "offset": 11
      },
      "familias": [
        "auto"
      ],
      "treino": {
        "n": 430,
        "acertos": 16
      },
      "validacao": {
        "n": 154,
        "acertos": 8
      },
      "holdout": {
        "n": 2,
        "acertos": 0,
        "detalhes": [
          {
            "concurso": 3092,
            "missing": 39,
            "pred": 57,
            "acertou": false
          },
          {
            "concurso": 3094,
            "missing": 17,
            "pred": 32,
            "acertou": false
          }
        ]
      }
    },
    {
      "formula": {
        "tipo": "par",
        "x": "auto__natal_total",
        "y": "auto__ven_dign",
        "a": 1,
        "b": -3,
        "offset": 37
      },
      "familias": [
        "auto"
      ],
      "treino": {
        "n": 430,
        "acertos": 15
      },
      "validacao": {
        "n": 154,
        "acertos": 8
      },
      "holdout": {
        "n": 2,
        "acertos": 0,
        "detalhes": [
          {
            "concurso": 3092,
            "missing": 39,
            "pred": 44,
            "acertou": false
          },
          {
            "concurso": 3094,
            "missing": 17,
            "pred": 42,
            "acertou": false
          }
        ]
      }
    }
  ],
  "comite": [
    {
      "concurso": 3092,
      "missing": 39,
      "top5": [
        42,
        57,
        13,
        19,
        35
      ],
      "rank": 6
    },
    {
      "concurso": 3094,
      "missing": 17,
      "top5": [
        42,
        41,
        44,
        47,
        52
      ],
      "rank": 22
    }
  ]
}