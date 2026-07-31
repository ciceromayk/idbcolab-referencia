"""Lógica de cálculo e persistência do cronograma macro de lançamento."""
import datetime

import pandas as pd
from tinydb import Query, TinyDB

TAREFAS_ORDENADAS = [
    "CONCEPÇÃO DO PRODUTO", "INCORPORAÇÃO", "ANTEPROJETOS", "PROJETOS EXECUTIVOS",
    "ORÇAMENTO", "PLANEJAMENTO", "LANÇAMENTO", "PRÉ-OBRA",
]

# Offsets em dias, relativos ao "dia zero" do projeto (início da concepção).
DEFAULT_OFFSETS = {
    "CONCEPÇÃO DO PRODUTO": (0, 180),
    "INCORPORAÇÃO": (180, 420),
    "ANTEPROJETOS": (240, 390),
    "PROJETOS EXECUTIVOS": (330, 660),
    "ORÇAMENTO": (390, 690),
    "PLANEJAMENTO": (435, 720),
    "LANÇAMENTO": (240, 540),
    "PRÉ-OBRA": (420, 720),
}

STATUS_OPCOES = ["Pendente", "Em andamento", "Concluído", "Atrasado"]

DB_PATH = "cronogramas.json"


def calcular_cronograma_macro(
    data_lancamento: datetime.date,
    offsets: dict | None = None,
    additional_info: dict | None = None,
) -> tuple[pd.DataFrame, datetime.date]:
    """Calcula as datas de início/término de cada fase a partir da data de lançamento.

    O "dia zero" é ancorado no fim do offset de LANÇAMENTO, de forma que
    `data_lancamento` corresponda de fato ao término da fase LANÇAMENTO.
    """
    offsets = offsets or DEFAULT_OFFSETS
    day_zero = data_lancamento - datetime.timedelta(days=offsets["LANÇAMENTO"][1])
    records = []

    for tarefa, (i0, i1) in offsets.items():
        start = day_zero + datetime.timedelta(days=i0)
        end = day_zero + datetime.timedelta(days=i1)
        record = {"Tarefa": tarefa.upper(), "Início": start, "Término": end}
        if additional_info and tarefa.upper() in additional_info:
            record.update(additional_info[tarefa.upper()])
        else:
            record.update({"Responsável": "N/A", "Status": "Pendente", "Notas": ""})
        records.append(record)

    df = pd.DataFrame(records)
    df["Início"] = pd.to_datetime(df["Início"])
    df["Término"] = pd.to_datetime(df["Término"])
    df["Tarefa"] = pd.Categorical(df["Tarefa"], categories=TAREFAS_ORDENADAS, ordered=True)
    df = df.sort_values("Tarefa").reset_index(drop=True)
    df["Tarefa"] = df["Tarefa"].astype(str)

    return df, day_zero


def salvar_projeto(nome: str, data_lancamento: datetime.date, offsets: dict, df: pd.DataFrame, db_path: str = DB_PATH) -> None:
    """Salva (ou atualiza) um projeto no banco local, incluindo edições manuais."""
    db = TinyDB(db_path)
    Projeto = Query()
    tarefas = df.assign(
        Início=df["Início"].dt.strftime("%Y-%m-%d"),
        Término=df["Término"].dt.strftime("%Y-%m-%d"),
    ).to_dict(orient="records")

    registro = {
        "nome": nome,
        "data_lancamento": data_lancamento.isoformat(),
        "offsets": {tarefa: list(valor) for tarefa, valor in offsets.items()},
        "tarefas": tarefas,
    }
    db.upsert(registro, Projeto.nome == nome)


def carregar_projeto(nome: str, db_path: str = DB_PATH) -> dict | None:
    db = TinyDB(db_path)
    Projeto = Query()
    return db.get(Projeto.nome == nome)


def listar_projetos(db_path: str = DB_PATH) -> list[str]:
    db = TinyDB(db_path)
    return sorted(p["nome"] for p in db.all())


def excluir_projeto(nome: str, db_path: str = DB_PATH) -> None:
    db = TinyDB(db_path)
    Projeto = Query()
    db.remove(Projeto.nome == nome)
