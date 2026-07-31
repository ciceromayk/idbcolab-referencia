import datetime

import pandas as pd

from cronograma import (
    DEFAULT_OFFSETS,
    TAREFAS_ORDENADAS,
    calcular_cronograma_macro,
    carregar_projeto,
    excluir_projeto,
    listar_projetos,
    salvar_projeto,
)


def test_dia_zero_ancorado_no_fim_do_offset_de_lancamento():
    data_lancamento = datetime.date(2026, 1, 1)
    _, day_zero = calcular_cronograma_macro(data_lancamento)
    assert day_zero == data_lancamento - datetime.timedelta(days=DEFAULT_OFFSETS["LANÇAMENTO"][1])


def test_lancamento_termina_na_data_informada():
    data_lancamento = datetime.date(2026, 1, 1)
    df, _ = calcular_cronograma_macro(data_lancamento)
    linha_lancamento = df[df["Tarefa"] == "LANÇAMENTO"].iloc[0]
    assert linha_lancamento["Término"] == pd.Timestamp(data_lancamento)


def test_ordem_das_tarefas_segue_ordem_cronologica_definida():
    df, _ = calcular_cronograma_macro(datetime.date(2026, 1, 1))
    assert list(df["Tarefa"]) == TAREFAS_ORDENADAS


def test_todas_as_fases_tem_termino_apos_inicio():
    df, _ = calcular_cronograma_macro(datetime.date(2026, 1, 1))
    assert (df["Término"] > df["Início"]).all()


def test_colunas_padrao_quando_sem_additional_info():
    df, _ = calcular_cronograma_macro(datetime.date(2026, 1, 1))
    assert (df["Responsável"] == "N/A").all()
    assert (df["Status"] == "Pendente").all()
    assert (df["Notas"] == "").all()


def test_additional_info_sobrescreve_colunas_padrao():
    info = {"LANÇAMENTO": {"Responsável": "Fulano", "Status": "Em andamento", "Notas": "ok"}}
    df, _ = calcular_cronograma_macro(datetime.date(2026, 1, 1), additional_info=info)
    linha = df[df["Tarefa"] == "LANÇAMENTO"].iloc[0]
    assert linha["Responsável"] == "Fulano"
    assert linha["Status"] == "Em andamento"
    assert linha["Notas"] == "ok"


def test_offsets_customizados_sao_respeitados():
    offsets_customizados = dict(DEFAULT_OFFSETS)
    offsets_customizados["CONCEPÇÃO DO PRODUTO"] = (0, 30)
    df, day_zero = calcular_cronograma_macro(datetime.date(2026, 1, 1), offsets=offsets_customizados)
    linha = df[df["Tarefa"] == "CONCEPÇÃO DO PRODUTO"].iloc[0]
    assert linha["Início"] == pd.Timestamp(day_zero)
    assert linha["Término"] == pd.Timestamp(day_zero + datetime.timedelta(days=30))


def test_salvar_e_carregar_projeto(tmp_path):
    db_path = str(tmp_path / "cronogramas_teste.json")
    data_lancamento = datetime.date(2026, 1, 1)
    df, _ = calcular_cronograma_macro(data_lancamento)

    salvar_projeto("Projeto Teste", data_lancamento, DEFAULT_OFFSETS, df, db_path=db_path)

    assert "Projeto Teste" in listar_projetos(db_path=db_path)

    registro = carregar_projeto("Projeto Teste", db_path=db_path)
    assert registro["nome"] == "Projeto Teste"
    assert registro["data_lancamento"] == data_lancamento.isoformat()
    assert len(registro["tarefas"]) == len(TAREFAS_ORDENADAS)


def test_salvar_projeto_sobrescreve_quando_mesmo_nome(tmp_path):
    db_path = str(tmp_path / "cronogramas_teste.json")
    data_lancamento = datetime.date(2026, 1, 1)
    df, _ = calcular_cronograma_macro(data_lancamento)

    salvar_projeto("Projeto Teste", data_lancamento, DEFAULT_OFFSETS, df, db_path=db_path)
    salvar_projeto("Projeto Teste", data_lancamento, DEFAULT_OFFSETS, df, db_path=db_path)

    assert listar_projetos(db_path=db_path).count("Projeto Teste") == 1


def test_excluir_projeto(tmp_path):
    db_path = str(tmp_path / "cronogramas_teste.json")
    data_lancamento = datetime.date(2026, 1, 1)
    df, _ = calcular_cronograma_macro(data_lancamento)

    salvar_projeto("Projeto Teste", data_lancamento, DEFAULT_OFFSETS, df, db_path=db_path)
    excluir_projeto("Projeto Teste", db_path=db_path)

    assert "Projeto Teste" not in listar_projetos(db_path=db_path)
