"""Horários fixos da pista (reaproveitados do projeto Firebase)."""

HORARIOS_FIXOS = [
    ("10:30", "11:30"),
    ("11:30", "12:30"),
    ("12:30", "13:30"),
    ("14:00", "15:00"),
    ("15:00", "16:00"),
    ("16:00", "17:00"),
    ("17:00", "18:00"),
    ("18:00", "19:00"),
    ("19:00", "20:00"),
    ("20:30", "21:30"),
]

NOME_ATIVIDADE = "Patinação em pista de madeira"

# Faixas de numeração — planilha AGENDAMENTO PATINS
TAMANHOS_PATINS = [
    "30-32",
    "33-34",
    "35-36",
    "36-37",
    "37-38",
    "38-39",
    "39-40",
    "41-42",
    "43",
    "44",
]

# Estoque físico: tamanho -> números de identificação do patins
ESTOQUE_PATINS = {
    "30-32": [1, 2, 3, 4],
    "33-34": [5, 6, 7, 8],
    "35-36": [9, 10, 11],
    "36-37": [12, 13, 14, 15],
    "37-38": [16, 17, 18, 19],
    "38-39": [20, 21, 22, 23, 24],
    "39-40": [25, 26, 27, 28],
    "41-42": [29, 30],
    "43": [31, 32],
    "44": [33, 34],
}

CAPACIDADE_PADRAO = sum(len(v) for v in ESTOQUE_PATINS.values())  # 34 patins
