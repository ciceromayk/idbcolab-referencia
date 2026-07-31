# IDBCOLAB - Cronograma de Lançamento

Aplicativo Streamlit para gerar e acompanhar o cronograma macro de lançamento
de terrenos/incorporações (Concepção do Produto → Incorporação → Anteprojetos
→ Projetos Executivos → Orçamento → Planejamento → Lançamento → Pré-Obra).

A partir de uma data de lançamento, o app calcula automaticamente as datas de
cada fase, exibe um gráfico de Gantt interativo com marcos (hoje, início do
projeto, lançamento, início de obras) e permite editar responsáveis, status e
notas de cada fase.

## Funcionalidades

- Cálculo automático do cronograma macro a partir da data de lançamento.
- Gráfico de Gantt (Plotly) com marcos temporais e paletas de cores customizáveis.
- Duração de cada fase (offsets em dias) editável pela interface.
- Edição de Responsável / Status / Notas por fase, direto na tabela.
- Indicador de progresso (% decorrido) por fase.
- Salvar, carregar e excluir projetos (persistidos localmente via TinyDB).
- Exportação do cronograma em CSV e Excel.

## Instalação

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Executando

```bash
streamlit run app.py
```

Acesse `http://localhost:8501`. No GitHub Codespaces, o `.devcontainer` já
sobe o app automaticamente na porta 8501.

## Testes

```bash
pip install -r requirements-dev.txt
pytest
```

## Estrutura do projeto

```
app.py              # Interface Streamlit (orquestração da UI)
cronograma.py        # Cálculo do cronograma e persistência (TinyDB)
grafico.py            # Construção do gráfico de Gantt (Plotly)
tests/                # Testes automatizados (pytest)
.devcontainer/        # Configuração do GitHub Codespaces
```

## Persistência de dados

Os projetos salvos ficam em `cronogramas.json` (TinyDB), na raiz do projeto.
Esse arquivo não é versionado (`.gitignore`). Em plataformas com sistema de
arquivos efêmero (ex.: Streamlit Community Cloud), os dados salvos não
persistem entre deploys — para isso, seria necessário um banco externo.

## Deploy

O app pode ser publicado gratuitamente no
[Streamlit Community Cloud](https://streamlit.io/cloud): conecte o
repositório, aponte para `app.py` e defina `requirements.txt` como arquivo de
dependências.
