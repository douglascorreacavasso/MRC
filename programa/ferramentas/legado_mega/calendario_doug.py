# COPIADO DE: src/formula_mops/Machine_learning_debug_Mega_formula_1Coleta_Valor_lua_signo.py
# sha256 original: 165ed70cccac71e360f347358fa3f7469d4abd92f620ef652feec962920468c2
# Trechos copiados sem mudança: lista de dias especiais, feriados, dia útil, calendar_features e _normalize_key.
# Única mudança: [MRC] a lista de feriados cai para um JSON quando a biblioteca holidays não está instalada.
from datetime import date, timedelta
from typing import Optional, Dict, Any

try:  # [MRC] mesma biblioteca do original quando instalada; senão, lista gerada por ela (1990-2040)
    import holidays as _holidays
    FERIADOS_BR = _holidays.Brazil(years=range(1900, 2100))
except ImportError:  # [MRC]
    import json as _json, os as _os, datetime as _dt
    with open(_os.path.join(_os.path.dirname(__file__), "feriados_br.json"), encoding="utf-8") as _f:
        FERIADOS_BR = {_dt.date.fromisoformat(x) for x in _json.load(_f)}

# ----------------------- Lista completa de dias especiais (CSV fornecido) -----------------------
# Vou armazenar o CSV original em uma string e parsear para um dicionário dia->descrição.
DIAS_ESPECIAIS_CSV = r"""Dia e Mês,Dia Especial / Data Comemorativa
01 de Janeiro,Confraternização Universal (Ano Novo)
02 de Janeiro,Dia do Doador de Sangue
03 de Janeiro,Dia Nacional da Inovação
04 de Janeiro,Dia Mundial do Braille
05 de Janeiro,Dia Nacional da Tipografia
06 de Janeiro,Dia de Reis
07 de Janeiro,Dia da Liberdade de Cultos
08 de Janeiro,Dia do Fotógrafo
09 de Janeiro,Dia do Astronauta
10 de Janeiro,Dia da Criação da Primeira Zona Franca do Brasil (Manaus)
11 de Janeiro,Dia do Controle da Poluição por Agrotóxicos
12 de Janeiro,Dia do Empresário Contábil
13 de Janeiro,Dia Internacional do Chapéu
14 de Janeiro,Dia do Treinador de Futebol
15 de Janeiro,Dia Mundial do Compositor
16 de Janeiro,Dia do Cortador de Cana-de-Açúcar
17 de Janeiro,Dia dos Tribunais de Contas do Brasil
18 de Janeiro,Dia Internacional do Riso
19 de Janeiro,Dia do Cabeleireiro e Dia do Passista
20 de Janeiro,Dia Nacional do Fusca
21 de Janeiro,Dia Nacional de Combate à Intolerância Religiosa
22 de Janeiro,Dia Internacional do Patinador
23 de Janeiro,Dia Internacional da Medicina Integrativa
24 de Janeiro,Dia Nacional do Aposentado e Dia da Previdência Social
25 de Janeiro,Aniversário da Cidade de São Paulo
26 de Janeiro,Dia da Gula
27 de Janeiro,Dia Internacional em Memória das Vítimas do Holocausto
28 de Janeiro,Dia Internacional da Proteção de Dados
29 de Janeiro,Dia Nacional da Visibilidade Trans
30 de Janeiro,Dia da Saudade
31 de Janeiro,Dia do Engenheiro Ambiental
01 de Fevereiro,Dia do Publicitário
02 de Fevereiro,Dia de Iemanjá
03 de Fevereiro,Dia da Navegação no Rio São Francisco
04 de Fevereiro,Dia Mundial do Câncer
05 de Fevereiro,Dia Nacional da Mamografia
06 de Fevereiro,Dia Internacional da Tolerância Zero à Mutilação Genital Feminina
07 de Fevereiro,Dia Nacional do Gráfico
08 de Fevereiro,Dia da Cabeleira
09 de Fevereiro,Dia do Frevo
10 de Fevereiro,Dia Mundial das Leguminosas
11 de Fevereiro,Dia do Zelador
12 de Fevereiro,Dia do Livro Didático
13 de Fevereiro,Dia Mundial do Rádio
14 de Fevereiro,Dia Internacional da Doação de Livros
15 de Fevereiro,Dia Mundial do Hipopótamo
16 de Fevereiro,Dia do Repórter
17 de Fevereiro,Dia Mundial do Gato
18 de Fevereiro,Dia Nacional de Combate ao Alcoolismo
19 de Fevereiro,Dia do Esportista
20 de Fevereiro,Dia Nacional de Combate às Drogas e ao Alcoolismo
21 de Fevereiro,Dia Internacional da Língua Materna
22 de Fevereiro,Dia do Auxiliar de Serviços Gerais
23 de Fevereiro,Dia Nacional do Rotary
24 de Fevereiro,Promulgação da Primeira Constituição Republicana
25 de Fevereiro,Dia da Criação do Ministério das Comunicações
26 de Fevereiro,Dia do Comediante
27 de Fevereiro,Dia Nacional do Livro Didático
28 de Fevereiro,Dia da Ressaca
29 de Fevereiro,Dia do Salto (em anos bissextos)
01 de Março,Aniversário da Cidade do Rio de Janeiro
02 de Março,Dia Nacional do Turismo
03 de Março,Dia Mundial da Vida Selvagem
04 de Março,Dia Mundial da Oração
05 de Março,Dia Nacional da Música Clássica
06 de Março,Dia Internacional do Optometrista
07 de Março,Dia do Fuzileiro Naval
08 de Março,Dia Internacional da Mulher
09 de Março,Dia Mundial do DJ
10 de Março,Dia do Telefone
11 de Março,Dia do Cerealista
12 de Março,Dia do Bibliotecário
13 de Março,Dia Nacional da Luta contra a Endometriose
14 de Março,Dia Nacional dos Animais
15 de Março,Dia Mundial do Consumidor
16 de Março,Dia Nacional do Ouvidor
17 de Março,Dia Internacional de São Patrício (St. Patrick's Day)
18 de Março,Dia Nacional da Imigração Judaica
19 de Março,Dia do Carpinteiro e do Marceneiro / Dia de São José
20 de Março,Início do Outono / Dia Internacional da Felicidade
21 de Março,Dia Internacional Contra a Discriminação Racial
22 de Março,Dia Mundial da Água
23 de Março,Dia Mundial da Meteorologia
24 de Março,Dia Mundial de Combate à Tuberculose
25 de Março,Dia da Constituição
26 de Março,Dia do Mercosul
27 de Março,Dia Mundial do Teatro
28 de Março,Dia do Revisor
29 de Março,Aniversário da Cidade de Salvador
30 de Março,Dia Mundial do Transtorno Bipolar
31 de Março,Dia da Saúde e Nutrição
01 de Abril,Dia da Mentira (Dia Mundial da Diversão)
02 de Abril,Dia Mundial da Conscientização do Autismo
03 de Abril,Dia do Atuário
04 de Abril,Dia Nacional do Parkinsoniano
05 de Abril,Dia dos Filhos
06 de Abril,Dia Mundial da Atividade Física
07 de Abril,Dia Mundial da Saúde
08 de Abril,Dia Mundial de Combate ao Câncer
09 de Abril,Dia Nacional da Biblioteca
10 de Abril,Dia da Engenharia Militar
11 de Abril,Dia do Hino Nacional Brasileiro
12 de Abril,Dia do Cosmonauta / Dia do Voo Espacial Humano
13 de Abril,Dia do Beijo
14 de Abril,Dia Mundial do Café
15 de Abril,Dia Mundial do Desenhista
16 de Abril,Dia Mundial da Voz
17 de Abril,Dia Mundial do Livro Infantil
18 de Abril,Dia Nacional do Livro Infantil
19 de Abril,Dia dos Povos Indígenas (Dia do Índio)
20 de Abril,Dia do Disco
21 de Abril,Dia de Tiradentes
22 de Abril,Dia do Descobrimento do Brasil / Dia da Terra
23 de Abril,Dia Mundial do Livro e do Direito de Autor
24 de Abril,Dia Nacional da Libras (Língua Brasileira de Sinais)
25 de Abril,Dia Mundial do DNA
26 de Abril,Dia Nacional de Prevenção e Combate à Hipertensão
27 de Abril,Dia da Empregada Doméstica
28 de Abril,Dia Mundial da Segurança e Saúde no Trabalho
29 de Abril,Dia Internacional da Dança
30 de Abril,Dia Nacional da Mulher
01 de Maio,Dia Mundial do Trabalho
02 de Maio,Dia Nacional da Ética
03 de Maio,Dia do Sol
04 de Maio,Dia do Star Wars (May the 4th Be With You)
05 de Maio,Dia Nacional das Comunicações
06 de Maio,Dia Nacional da Matemática
07 de Maio,Dia Mundial da Astronomia
08 de Maio,Dia Nacional do Turismo
09 de Maio,Dia da Europa
10 de Maio,Dia da Cozinheira
11 de Maio,"Dia das Mães (Data móvel, mas dia comum é Dia Nacional do Barbeiro)"
12 de Maio,Dia Internacional da Enfermagem
13 de Maio,Dia da Abolição da Escravidão
14 de Maio,Dia Internacional da Família
15 de Maio,Dia Internacional do Gari
16 de Maio,Dia do Gari
17 de Maio,"Dia Internacional Contra a Homofobia, a Transfobia e a Bifobia"
18 de Maio,Dia Nacional da Luta Antimanicomial
19 de Maio,Dia do Físico
20 de Maio,Dia do Pedagogo
21 de Maio,Dia Mundial da Diversidade Cultural para o Diálogo e o Desenvolvimento
22 de Maio,Dia do Abraço
23 de Maio,Dia Mundial da Tartaruga
24 de Maio,Dia Nacional do Café
25 de Maio,Dia da Indústria
26 de Maio,Dia Nacional do Combate ao Glaucoma
27 de Maio,Dia Nacional da Mata Atlântica
28 de Maio,Dia Internacional de Luta pela Saúde da Mulher
29 de Maio,Dia do Geógrafo
30 de Maio,Dia do Decorador
31 de Maio,Dia Mundial Sem Tabaco
01 de Junho,Dia Nacional da Imprensa
02 de Junho,Dia Internacional da Prostituta
03 de Junho,Dia Mundial da Bicicleta
04 de Junho,Dia Internacional das Crianças Vítimas de Agressão
05 de Junho,Dia Mundial do Meio Ambiente
06 de Junho,Dia Nacional do Teste do Pezinho
07 de Junho,Dia Nacional da Liberdade de Imprensa
08 de Junho,Dia Mundial dos Oceanos
09 de Junho,Dia do Porteiro
10 de Junho,Dia da Língua Portuguesa
11 de Junho,Dia da Marinha Brasileira
12 de Junho,Dia dos Namorados
13 de Junho,Dia de Santo Antônio
14 de Junho,Dia Mundial do Doador de Sangue
15 de Junho,Dia Mundial de Conscientização da Violência contra a Pessoa Idosa
16 de Junho,Dia do Pescador
17 de Junho,Dia Mundial de Combate à Desertificação
18 de Junho,Dia da Imigração Japonesa
19 de Junho,Dia do Cinema Brasileiro
20 de Junho,Dia Mundial do Refugiado
21 de Junho,Início do Inverno
22 de Junho,Dia do Aeroporto
23 de Junho,Dia Olímpico
24 de Junho,Dia de São João
25 de Junho,Dia do Imigrante
26 de Junho,Dia Internacional contra o Abuso e o Tráfico Ilícito de Drogas
27 de Junho,Dia Nacional do Desenvolvimento Sustentável
28 de Junho,Dia Internacional do Orgulho LGBTQIA+
29 de Junho,Dia do Pescador
30 de Junho,Dia Nacional do Bumba Meu Boi
01 de Julho,Dia Internacional do Cooperativismo
02 de Julho,Dia do Hospital
03 de Julho,Dia Nacional de Combate à Pobreza
04 de Julho,Dia da Independência dos EUA
05 de Julho,Dia Mundial da Capoeira
06 de Julho,Dia Mundial das Zoonoses
07 de Julho,Dia Mundial do Chocolate
08 de Julho,Dia Nacional do Panificador
09 de Julho,Dia da Revolução Constitucionalista de 1932 (Feriado em SP)
10 de Julho,Dia da Pizza
11 de Julho,Dia Mundial da População
12 de Julho,Dia do Engenheiro Florestal
13 de Julho,Dia Mundial do Rock
14 de Julho,Dia do Propagandista de Laboratório
15 de Julho,Dia Nacional do Homem
16 de Julho,Dia do Comerciante
17 de Julho,Dia de Proteção às Florestas
18 de Julho,Dia Internacional de Nelson Mandela
19 de Julho,Dia Nacional do Futebol
20 de Julho,Dia do Amigo e Internacional da Amizade
21 de Julho,Dia do Garimpeiro
22 de Julho,Dia do Cantor Lírico
23 de Julho,Dia do Guarda Rodoviário
24 de Julho,Dia do Suco
25 de Julho,Dia do Escritor
26 de Julho,Dia dos Avós
27 de Julho,Dia do Pediatra
28 de Julho,Dia do Agricultor
29 de Julho,Dia da Cultura do Nordeste
30 de Julho,Dia Internacional da Amizade (ONU)
31 de Julho,Dia Nacional do Orgasmo
01 de Agosto,Dia Nacional do Selo
02 de Agosto,Dia Nacional do Acampamento
03 de Agosto,Dia do Capoeirista
04 de Agosto,Dia do Sacerdote
05 de Agosto,Dia Nacional da Saúde
06 de Agosto,Dia Nacional dos Profissionais da Educação
07 de Agosto,Dia Nacional do Documentário
08 de Agosto,Dia Nacional de Combate ao Colesterol
09 de Agosto,Dia Internacional dos Povos Indígenas
10 de Agosto,Dia dos Pais (Data móvel)
11 de Agosto,Dia do Advogado e Dia do Estudante
12 de Agosto,Dia Nacional das Artes
13 de Agosto,Dia do Canhoto
14 de Agosto,Dia do Combate à Poluição
15 de Agosto,Assunção de Nossa Senhora (Feriado em algumas cidades)
16 de Agosto,Dia do Filósofo
17 de Agosto,Dia do Patrimônio Histórico Nacional
18 de Agosto,Dia do Estagiário
19 de Agosto,Dia Nacional do Ciclista
20 de Agosto,Dia do Maçom
21 de Agosto,Dia da Habitação
22 de Agosto,Dia do Folclore
23 de Agosto,Dia da Injustiça
24 de Agosto,Dia da Infância
25 de Agosto,Dia do Soldado
26 de Agosto,Dia Internacional da Igualdade da Mulher
27 de Agosto,Dia do Psicólogo
28 de Agosto,Dia Nacional do Voluntariado
29 de Agosto,Dia Nacional da Visibilidade Lésbica
30 de Agosto,Dia Nacional do Perdão
31 de Agosto,Dia do Nutricionista
01 de Setembro,Dia do Profissional de Educação Física
02 de Setembro,Dia do Repórter Fotográfico
03 de Setembro,Dia do Biólogo
04 de Setembro,Dia Internacional do Taekwondo
05 de Setembro,Dia da Amazônia
06 de Setembro,Dia do Alfaiate
07 de Setembro,Independência do Brasil
08 de Setembro,Dia Mundial da Alfabetização
09 de Setembro,Dia do Administrador
10 de Setembro,Dia Mundial de Prevenção ao Suicídio
11 de Setembro,Dia Nacional do Cerrado
12 de Setembro,Dia Nacional da Recreação
13 de Setembro,Dia Nacional da Cachaça
14 de Setembro,Dia da Exposição
15 de Setembro,Dia do Cliente
16 de Setembro,Dia Internacional para a Preservação da Camada de Ozônio
17 de Setembro,Dia Mundial da Segurança do Paciente
18 de Setembro,Dia dos Símbolos Nacionais
19 de Setembro,Dia Nacional do Teatro
20 de Setembro,Dia do Funcionário Municipal
21 de Setembro,Dia da Árvore / Dia Nacional de Luta da Pessoa com Deficiência
22 de Setembro,Dia Mundial Sem Carro
23 de Setembro,Início da Primavera
24 de Setembro,Dia do Mototaxista
25 de Setembro,Dia Nacional do Trânsito
26 de Setembro,Dia Nacional do Surdo
27 de Setembro,Dia Mundial do Turismo
28 de Setembro,Dia Mundial Contra a Raiva
29 de Setembro,Dia Mundial do Coração
30 de Setembro,Dia da Secretária
01 de Outubro,Dia Internacional do Idoso e Dia do Vendedor
02 de Outubro,Dia Internacional da Não-Violência
03 de Outubro,Dia Mundial do Dentista
04 de Outubro,Dia Mundial dos Animais
05 de Outubro,Dia Mundial do Professor
06 de Outubro,Dia do Tecnólogo
07 de Outubro,Dia do Compositor
08 de Outubro,Dia do Nordestino
09 de Outubro,Dia Mundial dos Correios
10 de Outubro,Dia Mundial da Saúde Mental
11 de Outubro,Dia Nacional de Prevenção da Obesidade
12 de Outubro,Nossa Senhora Aparecida / Dia das Crianças
13 de Outubro,Dia do Fisioterapeuta e do Terapeuta Ocupacional
14 de Outubro,Dia Nacional da Pecuária
15 de Outubro,Dia do Professor
16 de Outubro,Dia Mundial da Alimentação
17 de Outubro,Dia Internacional para a Erradicação da Pobreza
18 de Outubro,Dia do Médico
19 de Outubro,Dia Nacional do Guarda-Chuva
20 de Outubro,Dia Internacional do Controlador de Tráfego Aéreo
21 de Outubro,Dia Nacional da Alimentação na Escola
22 de Outubro,Dia do Paraquedista
23 de Outubro,Dia do Aviador
24 de Outubro,Dia das Nações Unidas (ONU)
25 de Outubro,Dia do Sapateiro
26 de Outubro,Dia do Trabalhador da Construção Civil
27 de Outubro,Dia Nacional de Luta pelos Direitos da Pessoa com Deficiência
28 de Outubro,Dia do Funcionário Público
29 de Outubro,Dia Nacional do Livro
30 de Outubro,Dia do Comerciário
31 de Outubro,Dia das Bruxas (Halloween)
01 de Novembro,Dia de Todos os Santos
02 de Novembro,Finados
03 de Novembro,Dia da Instituição do Direito ao Voto da Mulher
04 de Novembro,Dia do Inventor
05 de Novembro,Dia Nacional da Cultura
06 de Novembro,Dia Nacional do Riso
07 de Novembro,Dia do Radialista
08 de Novembro,Dia do Ação de Graças (data móvel)
09 de Novembro,Dia do Hoteleiro
10 de Novembro,Dia Nacional de Prevenção e Combate à Surdez
11 de Novembro,Dia do Armistício
12 de Novembro,Dia Nacional do Supermercado
13 de Novembro,Dia Mundial da Gentileza
14 de Novembro,Dia Mundial do Diabetes
15 de Novembro,Proclamação da República
16 de Novembro,Dia Nacional dos Não-Fumantes
17 de Novembro,Dia Mundial da Prematuridade
18 de Novembro,Dia do Conselheiro Tutelar
19 de Novembro,Dia da Bandeira
20 de Novembro,Dia Nacional da Consciência Negra
21 de Novembro,Dia Mundial da Televisão
22 de Novembro,Dia do Músico
23 de Novembro,Dia Mundial de Ação de Graças (data móvel)
24 de Novembro,Dia do Quadro Auxiliar de Oficiais
25 de Novembro,Dia Internacional da Não Violência Contra a Mulher
26 de Novembro,Dia Nacional de Doar
27 de Novembro,Dia Nacional de Luta contra o Câncer de Mama
28 de Novembro,Dia Mundial de Ação de Graças (data móvel)
29 de Novembro,Dia Internacional de Solidariedade com o Povo Palestino
30 de Novembro,Dia do Estatuto da Terra
01 de Dezembro,Dia Mundial de Luta Contra a AIDS
02 de Dezembro,Dia Nacional do Samba
03 de Dezembro,Dia Internacional da Pessoa com Deficiência
04 de Dezembro,Dia do Perito Criminal
05 de Dezembro,Dia Internacional do Voluntário
06 de Dezembro,Dia Nacional de Mobilização dos Homens Pelo Fim da Violência Contra a Mulher
07 de Dezembro,Dia Nacional da Silvicultura
08 de Dezembro,Dia de Nossa Senhora da Conceição
09 de Dezembro,Dia Internacional Contra a Corrupção
10 de Dezembro,Dia Internacional dos Direitos Humanos
11 de Dezembro,Dia do Engenheiro
12 de Dezembro,Dia Mundial da Cobertura Universal de Saúde
13 de Dezembro,Dia do Marinheiro
14 de Dezembro,Dia Nacional do Ministério Público
15 de Dezembro,Dia do Arquiteto e Urbanista
16 de Dezembro,Dia do Reservista
17 de Dezembro,Dia do Engenheiro de Produção
18 de Dezembro,Dia Internacional dos Migrantes
19 de Dezembro,Dia do Atleta
20 de Dezembro,Dia do Mecânico
21 de Dezembro,Início do Verão
22 de Dezembro,Dia Nacional da Luta dos Povos Indígenas
23 de Dezembro,Dia do Vizinho
24 de Dezembro,Véspera de Natal
25 de Dezembro,Natal
26 de Dezembro,Dia da Lembrança
27 de Dezembro,Dia do Santo Estêvão
28 de Dezembro,Dia do Guarda-Vidas
29 de Dezembro,Dia de São Tomás Becket
30 de Dezembro,Dia do Salva-Vidas
31 de Dezembro,Véspera de Ano Novo
"""

def parse_dias_especiais(csv_text: str) -> Dict[str, str]:
    dias = {}
    lines = [l.strip() for l in csv_text.strip().splitlines() if l.strip()]
    # Skip header if present
    if lines and "Dia e Mês" in lines[0]:
        lines = lines[1:]
    for line in lines:
        # split only on first comma because some entries contain commas
        parts = line.split(",", 1)
        if len(parts) == 2:
            chave = parts[0].strip().lower()  # normalize to lowercase like '01 de janeiro'
            valor = parts[1].strip()
            dias[chave] = valor
    return dias

DIAS_ESPECIAIS_DICT = parse_dias_especiais(DIAS_ESPECIAIS_CSV)

# ----------------------- Funções de features temporais -----------------------
def is_dia_util(d: date) -> bool:
    return d.weekday() < 5 and d not in FERIADOS_BR

def get_nth_dia_util(d: date, n: int) -> Optional[date]:
    dia = d.replace(day=1)
    count = 0
    while dia.month == d.month:
        if is_dia_util(dia):
            count += 1
        if count == n:
            return dia
        dia += timedelta(days=1)
    return None

def get_ultimo_dia_util(d: date) -> date:
    if d.month == 12:
        ultimo = d.replace(year=d.year + 1, month=1, day=1) - timedelta(days=1)
    else:
        ultimo = d.replace(month=d.month + 1, day=1) - timedelta(days=1)
    while not is_dia_util(ultimo):
        ultimo -= timedelta(days=1)
    return ultimo

def calcular_features_data_full(d: date) -> Dict[str, Any]:
    week_number = d.isocalendar()[1]
    dia_do_mes = d.day
    quinto = get_nth_dia_util(d, 5)
    ultimo_util = get_ultimo_dia_util(d)

    # Black Friday / Cyber Monday
    primeiro_nov = date(d.year, 11, 1)
    diff = (4 - primeiro_nov.weekday() + 7) % 7
    primeira_sexta = primeiro_nov + timedelta(days=diff)
    black_friday = primeira_sexta + timedelta(days=21)
    cyber_monday = black_friday + timedelta(days=3)
    semana_black = (black_friday <= d <= cyber_monday)

    features = {
        "ParidadeDaSemana": "Par" if week_number % 2 == 0 else "Ímpar",
        "É5DiaDoMes": dia_do_mes == 5,
        "É10DiaDoMes": dia_do_mes == 10,
        "É20DiaDoMes": dia_do_mes == 20,
        "É5DiaUtil": d == quinto,
        "ÉUltimoDiaUtil": d == ultimo_util,
        "ÉBlackFriday": d == black_friday,
        "ÉCyberMonday": d == cyber_monday,
        "ÉSemanaBlackFriday": semana_black,
        "ÉPeriodo13Salario": d.month in (11, 12),
        "ÉFeriasEscolares": (d.month == 1 and week_number <= 3) or (d.month == 7) or (d.month == 12 and week_number >= 50)
    }
    return features

# [MRC] método EnriquecedorData._normalize_key do original, copiado como função
def _normalize_key(self, d: date) -> str:
    """Transforma 01 de Janeiro -> '01 de janeiro' com meses em português"""
    meses = {
        1: "janeiro", 2: "fevereiro", 3: "março", 4: "abril",
        5: "maio", 6: "junho", 7: "julho", 8: "agosto",
        9: "setembro", 10: "outubro", 11: "novembro", 12: "dezembro"
    }
    return f"{d.day:02d} de {meses[d.month]}"



def normalize_key(d):  # [MRC]
    return _normalize_key(None, d)
