import datetime
from io import BytesIO

import pandas as pd
import plotly.express as px
import streamlit as st

from cronograma import (
    DEFAULT_OFFSETS,
    STATUS_OPCOES,
    calcular_cronograma_macro,
    carregar_projeto,
    excluir_projeto,
    listar_projetos,
    salvar_projeto,
)
from grafico import criar_grafico_macro

PALETTE_LOOKUP = {
    "Default": None,
    "Viridis": px.colors.sequential.Viridis,
    "Cividis": px.colors.sequential.Cividis,
    "Plotly": px.colors.qualitative.Plotly,
    "Dark2": px.colors.qualitative.Dark2,
}


def _offsets_para_df(offsets: dict) -> pd.DataFrame:
    return pd.DataFrame(
        [{"Tarefa": t, "Início (dias)": v[0], "Término (dias)": v[1]} for t, v in offsets.items()]
    )


def _df_para_offsets(offsets_df: pd.DataFrame) -> dict:
    return {
        row["Tarefa"]: (int(row["Início (dias)"]), int(row["Término (dias)"]))
        for _, row in offsets_df.iterrows()
    }


def _resetar_estado():
    for chave in ["offsets_df", "df", "nome_projeto", "offsets_editor", "tarefas_editor"]:
        st.session_state.pop(chave, None)


def _exportar_excel(df: pd.DataFrame) -> bytes:
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Cronograma")
    return buffer.getvalue()


def main():
    st.set_page_config(page_title="IDBCOLAB - COMITÊ DE PRODUTO", layout="wide")

    st.sidebar.image("LOGO IDBCOLAB.png", use_container_width=True)
    st.sidebar.markdown("## IDIBRA PARTICIPAÇÕES")

    # --- Carregar projeto salvo ---
    with st.sidebar.expander("📂 Projetos salvos"):
        projetos_salvos = listar_projetos()
        if projetos_salvos:
            projeto_escolhido = st.selectbox("Selecione um projeto", projetos_salvos, key="projeto_escolhido")
            col_load, col_del = st.columns(2)
            if col_load.button("Carregar"):
                registro = carregar_projeto(projeto_escolhido)
                if registro:
                    st.session_state.nome_projeto = registro["nome"]
                    st.session_state.data_lancamento = datetime.date.fromisoformat(registro["data_lancamento"])
                    st.session_state.offsets_df = _offsets_para_df(registro["offsets"])
                    df_carregado = pd.DataFrame(registro["tarefas"])
                    df_carregado["Início"] = pd.to_datetime(df_carregado["Início"])
                    df_carregado["Término"] = pd.to_datetime(df_carregado["Término"])
                    st.session_state.df = df_carregado
                    st.session_state.pop("offsets_editor", None)
                    st.session_state.pop("tarefas_editor", None)
                    st.rerun()
            if col_del.button("Excluir"):
                excluir_projeto(projeto_escolhido)
                st.rerun()
        else:
            st.caption("Nenhum projeto salvo ainda.")

    nome = st.sidebar.text_input("📝 Nome do Projeto", key="nome_projeto")
    data_lanc = st.sidebar.date_input(
        "📅 LANÇAMENTO:", value=datetime.date.today(), format="DD-MM-YYYY", key="data_lancamento"
    )

    # --- Duração das fases (offsets editáveis) ---
    with st.sidebar.expander("⚙️ Duração das fases (dias)"):
        if "offsets_df" not in st.session_state:
            st.session_state.offsets_df = _offsets_para_df(DEFAULT_OFFSETS)
        st.session_state.offsets_df = st.data_editor(
            st.session_state.offsets_df,
            hide_index=True,
            use_container_width=True,
            num_rows="fixed",
            disabled=["Tarefa"],
            key="offsets_editor",
        )
        if st.button("🔄 Resetar para padrão"):
            _resetar_estado()
            st.rerun()

    st.sidebar.markdown("## Opções de Personalização")
    selected_palette = st.sidebar.selectbox("Selecione a paleta de cores", list(PALETTE_LOOKUP.keys()))
    color_sequence = PALETTE_LOOKUP[selected_palette]

    gerar = st.sidebar.button("🚀 GERAR CRONOGRAMA")

    st.title("IDBCOLAB - COMITÊ DE PRODUTO")
    st.subheader("Cronograma do Projeto")
    if nome:
        st.markdown(f"**Projeto:** {nome.upper()}")

    if gerar and not nome.strip():
        st.sidebar.error("Informe o nome do projeto antes de gerar o cronograma.")
        gerar = False

    if gerar:
        offsets = _df_para_offsets(st.session_state.offsets_df)
        df, _ = calcular_cronograma_macro(data_lanc, offsets)
        st.session_state.df = df

    if "df" in st.session_state:
        st.markdown("#### Detalhes das fases")
        st.caption("Edite Responsável, Status e Notas diretamente na tabela abaixo.")
        edited_df = st.data_editor(
            st.session_state.df,
            hide_index=True,
            use_container_width=True,
            num_rows="fixed",
            key="tarefas_editor",
            column_config={
                "Tarefa": st.column_config.TextColumn("Tarefa", disabled=True),
                "Início": st.column_config.DateColumn("Início", format="DD/MM/YYYY", disabled=True),
                "Término": st.column_config.DateColumn("Término", format="DD/MM/YYYY", disabled=True),
                "Status": st.column_config.SelectboxColumn("Status", options=STATUS_OPCOES),
            },
        )
        st.session_state.df = edited_df

        hoje = datetime.date.today()
        lancamento = data_lanc
        inicio_projeto = edited_df["Início"].min()
        inicio_obras = lancamento + datetime.timedelta(days=120)

        fig = criar_grafico_macro(edited_df, data_lanc, color_sequence=color_sequence)
        st.plotly_chart(fig, use_container_width=True, config={"locale": "pt-BR"})

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("**INÍCIO DO PROJETO**", inicio_projeto.strftime("%d/%m/%Y"))
        with col2:
            st.metric("**HOJE**", hoje.strftime("%d/%m/%Y"))
        with col3:
            st.metric("**LANÇAMENTO**", lancamento.strftime("%d/%m/%Y"))
        with col4:
            st.metric("**INÍCIO DE OBRAS**", inicio_obras.strftime("%d/%m/%Y"))

        with st.expander("📊 Progresso por fase", expanded=False):
            hoje_ts = pd.Timestamp(hoje)
            for _, row in edited_df.iterrows():
                duracao = (row["Término"] - row["Início"]).days
                decorrido = (hoje_ts - row["Início"]).days
                pct = 0 if duracao <= 0 else max(0, min(100, round(decorrido / duracao * 100)))
                st.progress(pct / 100, text=f"{row['Tarefa']} — {pct}% · {row['Status']}")

        st.sidebar.markdown("## Exportar / Salvar")
        csv_data = edited_df.to_csv(index=False).encode("utf-8-sig")
        st.sidebar.download_button("📥 Baixar CSV", csv_data, "cronograma.csv", "text/csv")
        st.sidebar.download_button(
            "📥 Baixar Excel",
            _exportar_excel(edited_df),
            "cronograma.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        if st.sidebar.button("💾 Salvar projeto"):
            if nome.strip():
                salvar_projeto(nome, data_lanc, _df_para_offsets(st.session_state.offsets_df), edited_df)
                st.sidebar.success(f"Projeto '{nome}' salvo.")
            else:
                st.sidebar.error("Informe o nome do projeto antes de salvar.")
    else:
        st.info("Preencha o nome e a data de lançamento, depois clique em GERAR CRONOGRAMA.")


if __name__ == "__main__":
    main()
