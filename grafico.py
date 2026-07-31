"""Geração do gráfico de Gantt (timeline) do cronograma macro."""
import datetime

import pandas as pd
import plotly.express as px


def criar_grafico_macro(df: pd.DataFrame, data_lanc: datetime.date, color_sequence=None) -> px.timeline:
    hoje = datetime.date.today()
    lancamento = data_lanc
    inicio_projeto = df["Início"].min()
    max_date = df["Término"].max()

    # Definir o fim do período ao final do último Término + um mês
    if max_date.day != 1:
        next_month = (max_date.replace(day=1) + pd.Timedelta(days=32)).replace(day=1)
    else:
        next_month = max_date
    total_months = (next_month.year - inicio_projeto.year) * 12 + (next_month.month - inicio_projeto.month) + 1
    end_period = (inicio_projeto + pd.DateOffset(months=total_months))

    # Montar lista de ticks com datas no formato MMM-YY
    tickvals = []
    ticktext = []
    current_month = inicio_projeto.replace(day=1)
    for _ in range(total_months):
        tickvals.append(current_month)
        ticktext.append(current_month.strftime("%b-%y").capitalize())  # Ex: 'Ago-25'
        year = current_month.year + ((current_month.month) // 12)
        month = ((current_month.month) % 12) + 1
        current_month = current_month.replace(year=year, month=month)

    fig = px.timeline(
        df,
        x_start="Início",
        x_end="Término",
        y="Tarefa",
        color="Tarefa",
        height=650,
        color_discrete_sequence=color_sequence,
        hover_data=["Responsável", "Status", "Notas"],
    )

    # Marcos verticais
    for data, cor, texto in [
        (inicio_projeto, "green", "INÍCIO DO PROJETO"),
        (hoje, "red", "HOJE"),
        (lancamento, "blue", "LANÇAMENTO"),
        (lancamento + datetime.timedelta(days=120), "purple", "INÍCIO DE OBRAS"),
    ]:
        fig.add_shape(
            type="line",
            x0=data,
            x1=data,
            y0=0,
            y1=1,
            xref="x",
            yref="paper",
            line=dict(color=cor, width=2, dash="dot"),
        )
        fig.add_annotation(
            x=data,
            y=1,
            xref="x",
            yref="paper",
            text=texto,
            font=dict(color=cor, size=12),
            showarrow=False,
            xanchor="center",
            yanchor="bottom",
        )

    # Eixo x com datas Month-Year no formato desejado
    fig.update_xaxes(
        tickvals=tickvals,
        ticktext=ticktext,
        range=[inicio_projeto, end_period],
        showgrid=True,
        gridcolor="lightgray",
        dtick="M1",
    )

    fig.update_yaxes(showgrid=True, gridcolor="lightgray", title_text=None, title_font={'size': 16})

    # Linhas de fundo alternadas
    n = len(df)
    for i in range(n):
        if i % 2 == 0:
            y0 = 1 - (i + 1) / n
            y1 = 1 - i / n
            fig.add_shape(
                type="rect",
                xref="paper",
                yref="paper",
                x0=0,
                x1=1,
                y0=y0,
                y1=y1,
                fillcolor="lightgray",
                opacity=0.2,
                line_width=0,
                layer="below",
            )

    # Datas visíveis, deslocadas
    deslocamento = pd.Timedelta(days=3)
    annotations = []
    for _, row in df.iterrows():
        ini = row["Início"]
        ter = row["Término"]
        if pd.notnull(ini):
            annotations.append(dict(
                x=ini - deslocamento,
                y=row["Tarefa"],
                text=f"<b>{ini:%d-%m-%Y}</b>",
                showarrow=False,
                font=dict(color="black", size=12),
                xanchor="right",
                yanchor="middle",
            ))
        if pd.notnull(ter):
            annotations.append(dict(
                x=ter + deslocamento,
                y=row["Tarefa"],
                text=f"<b>{ter:%d-%m-%Y}</b>",
                showarrow=False,
                font=dict(color="black", size=12),
                xanchor="left",
                yanchor="middle",
            ))

    fig.update_layout(
        annotations=annotations,
        margin=dict(l=250, r=40, t=20, b=40),
        showlegend=False,
    )

    return fig
