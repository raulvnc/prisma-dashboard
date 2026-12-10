"""PRISMA — Dashboard de hipertensão e diabetes nas capitais brasileiras (Vigitel 2016–2023)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from prisma_utils import prevalencia_cubo, risco_hipertensao

st.set_page_config(page_title="PRISMA · Hipertensão e Diabetes", page_icon="🩺", layout="wide")

DATA = Path(__file__).parent / "data"
COR = {"has": "#C0392B", "dm": "#2E86C1"}
ESCALA = {"has": "Reds", "dm": "Blues"}
COR_FOCO = "#E67E22"
COR_NEUTRA = "#9E9E9E"
ANOS = [2016, 2017, 2018, 2019, 2020, 2021, 2023]
ORDEM_FAIXA = ["18–24", "25–34", "35–44", "45–54", "55–64", "65+"]
ORDEM_ESC = ["0 a 8 anos", "9 a 11 anos", "12 anos ou mais"]
ORDEM_IMC = ["Baixo peso", "Eutrofia", "Sobrepeso", "Obesidade"]
LAYOUT = dict(template="plotly_white", margin=dict(l=10, r=10, t=50, b=10),
              font=dict(size=13), hoverlabel=dict(font_size=13))


@st.cache_data
def carregar():
    cubo = pd.read_parquet(DATA / "cubo_indicadores.parquet")
    modelo = json.loads((DATA / "modelo_hipertensao.json").read_text(encoding="utf-8"))
    return cubo, modelo


cubo, modelo = carregar()
CIDADES = sorted(cubo["cidade"].unique())

# ------------------------------------------------------------------ filtros
with st.sidebar:
    st.title("🩺 PRISMA")
    st.caption("Plataforma de Priorização de Risco Integrada em Saúde na Atenção Básica")

    nome_desf = st.radio("Desfecho", ["Hipertensão", "Diabetes"], horizontal=True)
    d = "has" if nome_desf == "Hipertensão" else "dm"
    cor = COR[d]

    foco = st.selectbox("Capital em foco", CIDADES, index=CIDADES.index("Recife") if "Recife" in CIDADES else 0)

    st.divider()
    st.markdown("**Filtros da população**")
    anos = st.select_slider("Período", options=ANOS, value=(ANOS[0], ANOS[-1]))
    sexos = st.multiselect("Sexo", ["Feminino", "Masculino"], default=["Feminino", "Masculino"])
    faixas = st.multiselect("Faixa etária", ORDEM_FAIXA, default=ORDEM_FAIXA)
    escs = st.multiselect("Escolaridade", ORDEM_ESC, default=ORDEM_ESC)

    st.divider()
    st.caption("Fonte: Vigitel/Ministério da Saúde, 2016–2023 (sem 2022). "
               "Prevalências de diagnóstico médico autorreferido, ponderadas por `pesorake`.")

f = cubo[cubo["ano"].between(*anos) & cubo["sexo"].isin(sexos)
         & cubo["faixa_etaria"].isin(faixas) & cubo["escolaridade"].isin(escs)]
if f.empty or f[f["cidade"] == foco].empty:
    st.warning("Nenhum dado para essa combinação de filtros. Amplie a seleção na barra lateral.")
    st.stop()
f_foco = f[f["cidade"] == foco]


def prev(df, por=None):
    return prevalencia_cubo(df, por, d)


def fmt(v):
    return f"{v:.1f}%".replace(".", ",")


def fpp(v):
    return f"{v:+.1f}".replace(".", ",") + " p.p."


# ------------------------------------------------------------------ cabeçalho
st.title(f"{nome_desf} nas capitais brasileiras")
st.markdown(f"**{foco}** em comparação com o conjunto das 27 capitais · "
            f"{anos[0]}–{anos[1]} · dados do Vigitel")

aba1, aba2, aba3, aba4 = st.tabs(["📈 Visão geral", "🗺️ Capitais", "🎯 Perfis de risco",
                                  "🧮 Calculadora de risco"])

# ================================================================== ABA 1
with aba1:
    geral = prev(f).iloc[0]
    loc = prev(f_foco).iloc[0]
    serie_g = prev(f, "ano").set_index("ano")
    serie_f = prev(f_foco, "ano").set_index("ano")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"Prevalência — {foco}", fmt(loc["prevalencia_%"]),
              fpp(loc['prevalencia_%'] - geral['prevalencia_%']) + " vs. capitais",
              delta_color="inverse")
    c2.metric("Prevalência — capitais", fmt(geral["prevalencia_%"]))
    if len(serie_g) > 1:
        var = serie_g["prevalencia_%"].iloc[-1] - serie_g["prevalencia_%"].iloc[0]
        c3.metric(f"Variação nas capitais ({serie_g.index[0]}→{serie_g.index[-1]})",
                  fpp(var), delta_color="off")
    else:
        c3.metric("Variação nas capitais", "—")
    c4.metric(f"Entrevistas — {foco}", f"{int(loc['n']):,}".replace(",", "."))

    st.markdown(
        f"#### Como a {nome_desf.lower()} evoluiu?\n"
        "As faixas sombreadas são o intervalo de confiança de 95%. Não há dados de 2022: "
        "o trecho 2021→2023 aparece pontilhado. A partir de 2020 a amostra do Vigitel caiu "
        "pela metade, e os intervalos ficam mais largos.")

    fig = go.Figure()
    for s, nome, c, w in [(serie_g, "Conjunto das capitais", cor, 2.5), (serie_f, foco, COR_FOCO, 3)]:
        s = s.reindex(ANOS)
        cont = s.loc[[a for a in ANOS if a <= 2021]]
        banda = s.dropna()
        fig.add_trace(go.Scatter(x=list(banda.index) + list(banda.index[::-1]),
                                 y=list(banda["ic_sup"]) + list(banda["ic_inf"][::-1]),
                                 fill="toself", fillcolor=c, opacity=0.15, mode="lines",
                                 line=dict(width=0), hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(x=cont.index, y=cont["prevalencia_%"], mode="lines+markers",
                                 name=nome, line=dict(color=c, width=w), marker=dict(size=8),
                                 customdata=cont[["ic_inf", "ic_sup"]],
                                 hovertemplate="%{x}: %{y:.1f}% (IC %{customdata[0]:.1f}–%{customdata[1]:.1f})"
                                               "<extra>" + nome + "</extra>"))
        if 2021 in s.dropna().index and 2023 in s.dropna().index:
            fig.add_trace(go.Scatter(x=[2021, 2023], y=s.loc[[2021, 2023], "prevalencia_%"],
                                     mode="lines+markers", line=dict(color=c, width=w, dash="dot"),
                                     marker=dict(size=8), showlegend=False,
                                     customdata=s.loc[[2021, 2023], ["ic_inf", "ic_sup"]],
                                     hovertemplate="%{x}: %{y:.1f}% (IC %{customdata[0]:.1f}–%{customdata[1]:.1f})"
                                                   "<extra>" + nome + "</extra>"))
    fig.add_vrect(x0=2021.6, x1=2022.4, fillcolor="grey", opacity=0.1, line_width=0,
                  annotation_text="sem dados", annotation_position="top")
    fig.update_layout(**LAYOUT, height=430, yaxis_title="Prevalência ponderada (%)",
                      xaxis=dict(tickmode="array", tickvals=list(range(2016, 2024))),
                      legend=dict(orientation="h", y=1.08, x=0))
    st.plotly_chart(fig, width="stretch")

    st.markdown(f"#### Quem é mais afetado em {foco}?")
    col_a, col_b = st.columns(2)
    for col, var, ordem, titulo in [(col_a, "faixa_etaria", ORDEM_FAIXA, "Por faixa etária"),
                                    (col_b, "escolaridade", ORDEM_ESC, "Por escolaridade")]:
        tf = prev(f_foco, var).set_index(var).reindex([o for o in ordem if o in f[var].unique()])
        tg = prev(f, var).set_index(var).reindex(tf.index)
        fg = go.Figure()
        fg.add_trace(go.Bar(x=tf.index, y=tf["prevalencia_%"], name=foco, marker_color=COR_FOCO,
                            text=tf["prevalencia_%"].round(0), textposition="outside",
                            error_y=dict(type="data", symmetric=False, color="#555",
                                         array=tf["ic_sup"] - tf["prevalencia_%"],
                                         arrayminus=tf["prevalencia_%"] - tf["ic_inf"])))
        fg.add_trace(go.Scatter(x=tg.index, y=tg["prevalencia_%"], name="Capitais",
                                mode="markers", marker=dict(symbol="line-ew", size=30, color="black",
                                                            line=dict(width=3))))
        fg.update_layout(**LAYOUT, height=360, title=titulo, yaxis_title="%",
                         legend=dict(orientation="h", y=-0.15))
        col.plotly_chart(fg, width="stretch")
    st.caption("Barras: capital em foco (com IC 95%). Traço preto: conjunto das capitais.")

# ================================================================== ABA 2
with aba2:
    st.markdown(
        f"#### Onde {foco} se posiciona?\n"
        "O ranking usa a **prevalência padronizada por idade**: cada capital é recalculada como se "
        "tivesse a mesma estrutura etária do conjunto das capitais. Sem isso, capitais mais jovens "
        "(Norte) pareceriam ter menos risco, e as mais envelhecidas (Sul e Sudeste), mais. "
        "O círculo vazio mostra a prevalência bruta.")

    bruta = prev(f, "cidade").set_index("cidade")
    por_faixa = prev(f, ["cidade", "faixa_etaria"])
    padrao = f.groupby("faixa_etaria")[f"w_{d}_den"].sum()
    por_faixa["w"] = por_faixa["faixa_etaria"].map(padrao / padrao.sum())
    padron = (por_faixa.assign(pw=por_faixa["prevalencia_%"] * por_faixa["w"])
              .groupby("cidade")[["pw", "w"]].sum())
    rk = bruta.assign(padronizada=padron["pw"] / padron["w"]).sort_values("padronizada")
    mediana = rk["padronizada"].median()
    pos = int((rk["padronizada"].rank(ascending=False))[foco])

    c1, c2, c3 = st.columns(3)
    c1.metric(f"Posição de {foco}", f"{pos}º de {len(rk)}")
    c2.metric(f"{foco} (padronizada)", fmt(rk.loc[foco, "padronizada"]),
              fpp(rk.loc[foco, 'padronizada'] - mediana) + " vs. mediana",
              delta_color="inverse")
    c3.metric("Mediana das capitais", fmt(mediana))

    cores = [COR_FOCO if c == foco else COR_NEUTRA for c in rk.index]
    fig = go.Figure()
    for c, linha in rk.iterrows():
        fig.add_shape(type="line", x0=linha["prevalencia_%"], x1=linha["padronizada"], y0=c, y1=c,
                      line=dict(color="#DDDDDD", width=2))
    fig.add_trace(go.Scatter(x=rk["prevalencia_%"], y=rk.index, mode="markers", name="Bruta",
                             marker=dict(symbol="circle-open", size=9, color="#777"),
                             hovertemplate="%{y}: %{x:.1f}% (bruta)<extra></extra>"))
    fig.add_trace(go.Scatter(x=rk["padronizada"], y=rk.index, mode="markers",
                             name="Padronizada por idade", marker=dict(size=13, color=cores),
                             hovertemplate="%{y}: %{x:.1f}% (padronizada)<extra></extra>"))
    fig.add_vline(x=mediana, line_dash="dash", line_color=cor,
                  annotation_text=f"Mediana {fmt(mediana)}", annotation_position="top")
    fig.update_layout(**LAYOUT, height=780, xaxis_title="Prevalência (%)",
                      legend=dict(orientation="h", y=1.04, x=0))
    fig.update_yaxes(tickfont=dict(size=12))
    st.plotly_chart(fig, width="stretch")

    with st.expander("Ver tabela do ranking"):
        tab = (rk.sort_values("padronizada", ascending=False)
               [["padronizada", "prevalencia_%", "n"]]
               .rename(columns={"padronizada": "Padronizada (%)", "prevalencia_%": "Bruta (%)",
                                "n": "Entrevistas"}))
        tab.index = [f"{i}º {c}" for i, c in enumerate(tab.index, 1)]
        st.dataframe(tab.style.format({"Padronizada (%)": "{:.1f}", "Bruta (%)": "{:.1f}",
                                       "Entrevistas": "{:,.0f}"}), width="stretch")

# ================================================================== ABA 3
with aba3:
    base_nome = st.radio("Base dos perfis", ["Conjunto das capitais", foco], horizontal=True,
                         help="Para uma capital isolada, alguns grupos têm poucos casos. "
                              "Células com menos de 100 entrevistas ficam em branco.")
    b = f if base_nome == "Conjunto das capitais" else f_foco
    b = b[b["imc_cat"] != "Sem informação"]

    st.markdown(
        "#### Idade e peso se somam\n"
        "Cada célula mostra a prevalência para uma combinação de faixa etária e categoria de IMC. "
        "A obesidade antecipa o risco em 10 a 20 anos: um obeso de 45–54 anos tem risco "
        "parecido com o de um idoso com peso normal.")

    col_a, col_b = st.columns([1.1, 1])
    hm = prev(b, ["faixa_etaria", "imc_cat"])
    piv = hm.pivot(index="faixa_etaria", columns="imc_cat", values="prevalencia_%")
    n = hm.pivot(index="faixa_etaria", columns="imc_cat", values="n")
    linhas = [o for o in ORDEM_FAIXA if o in piv.index]
    colunas = [o for o in ORDEM_IMC if o in piv.columns]
    piv = piv.reindex(index=linhas, columns=colunas).where(n.reindex(index=linhas, columns=colunas) >= 100)
    fig = go.Figure(go.Heatmap(z=piv.values, x=colunas, y=linhas, colorscale=ESCALA[d],
                               texttemplate="%{z:.0f}%", hovertemplate="%{y} · %{x}: %{z:.1f}%<extra></extra>",
                               colorbar=dict(title="%")))
    fig.update_layout(**LAYOUT, height=430, title="Faixa etária × categoria de IMC",
                      xaxis_title="Categoria de IMC", yaxis_title="Faixa etária")
    col_a.plotly_chart(fig, width="stretch")

    bf = b.assign(n_fatores=b["faixa_etaria"].isin(["55–64", "65+"]).astype(int)
                  + (b["imc_cat"] == "Obesidade").astype(int)
                  + (b["escolaridade"] == "0 a 8 anos").astype(int))
    ac = prev(bf, "n_fatores").set_index("n_fatores")
    pop = bf.groupby("n_fatores")[f"w_{d}_den"].sum()
    ac["pop_%"] = pop / pop.sum() * 100
    rot = {0: "Nenhum", 1: "1 fator", 2: "2 fatores", 3: "3 fatores"}
    fig = go.Figure()
    fig.add_trace(go.Bar(x=[rot[i] for i in ac.index], y=ac["pop_%"], name="% da população",
                         marker_color="#E0E0E0", yaxis="y2", text=ac["pop_%"].round(0),
                         texttemplate="%{text:.0f}% da pop.", textposition="inside",
                         hovertemplate="%{x}: %{y:.1f}% da população<extra></extra>"))
    fig.add_trace(go.Scatter(x=[rot[i] for i in ac.index], y=ac["prevalencia_%"], name="Prevalência",
                             mode="lines+markers+text", line=dict(color=cor, width=3),
                             marker=dict(size=12), text=ac["prevalencia_%"].round(0),
                             texttemplate="%{text:.0f}%", textposition="top center",
                             hovertemplate="%{x}: %{y:.1f}%<extra></extra>"))
    fig.update_layout(**LAYOUT, height=430, title="Acúmulo de fatores de risco",
                      yaxis=dict(title=f"Prevalência de {nome_desf.lower()} (%)",
                                 range=[0, max(ac["prevalencia_%"].max() * 1.25, 10)]),
                      yaxis2=dict(overlaying="y", side="right", range=[0, 400], showticklabels=False,
                                  showgrid=False),
                      legend=dict(orientation="h", y=-0.15))
    col_b.plotly_chart(fig, width="stretch")

    if 2 in ac.index or 3 in ac.index:
        alto = ac.loc[[i for i in (2, 3) if i in ac.index]]
        casos = ac["pop_%"] * ac["prevalencia_%"]
        st.info(f"**{alto['pop_%'].sum():.0f}% da população** tem 2 ou mais fatores "
                f"(idade ≥ 55, obesidade, 0–8 anos de estudo) e concentra "
                f"**{casos.loc[alto.index].sum() / casos.sum() * 100:.0f}% dos casos de "
                f"{nome_desf.lower()}**. Esse é o grupo que o PRISMA propõe priorizar.")

# ================================================================== ABA 4
with aba4:
    st.markdown(
        "#### Qual a chance de esta pessoa ter hipertensão?\n"
        "Modelo de regressão logística treinado com o Vigitel 2016–2023, usando só dados que a "
        "Atenção Básica já registra. No limiar de prioridade, o modelo identifica "
        "**cerca de 8 em cada 10 hipertensos**.")

    col_in, col_out = st.columns([1, 1.3])
    with col_in:
        idade = st.slider("Idade", 18, 100, 55)
        c_a, c_b = st.columns(2)
        peso = c_a.number_input("Peso (kg)", 30.0, 250.0, 80.0, step=1.0, format="%.0f")
        altura = c_b.number_input("Altura (cm)", 120.0, 220.0, 165.0, step=1.0, format="%.0f")
        imc = peso / (altura / 100) ** 2
        st.caption(f"IMC calculado: **{imc:.1f} kg/m²**".replace(".", ","))
        sexo = st.radio("Sexo", ["Feminino", "Masculino"], horizontal=True)
        esc = st.selectbox("Escolaridade", ORDEM_ESC)

    cod_esc = {"0 a 8 anos": "0a8", "9 a 11 anos": "9a11", "12 anos ou mais": "12+"}[esc]
    p, prioritario = risco_hipertensao(modelo, idade, imc, int(sexo == "Feminino"), cod_esc)
    limiar = modelo["limiar_youden"]

    with col_out:
        fig = go.Figure(go.Indicator(
            mode="gauge+number", value=p * 100, number=dict(suffix="%", valueformat=".0f"),
            title=dict(text="Probabilidade estimada de hipertensão"),
            gauge=dict(axis=dict(range=[0, 100]),
                       bar=dict(color=COR["has"] if prioritario else COR_NEUTRA),
                       steps=[dict(range=[0, limiar * 100], color="#F2F2F2"),
                              dict(range=[limiar * 100, 100], color="#FADBD8")],
                       threshold=dict(line=dict(color="black", width=3), value=limiar * 100))))
        fig.update_layout(**{**LAYOUT, "margin": dict(l=30, r=30, t=60, b=10)}, height=300)
        st.plotly_chart(fig, width="stretch")
        if prioritario:
            st.error(f"**Prioridade alta** — acima do limiar de {limiar * 100:.0f}%. "
                     "Recomenda-se aferir a pressão e incluir no acompanhamento.")
        else:
            st.success(f"**Prioridade habitual** — abaixo do limiar de {limiar * 100:.0f}%.")

    with st.expander("Como o modelo funciona"):
        ors = pd.Series(modelo["odds_ratios"], name="Razão de chances (OR)")
        st.dataframe(ors.to_frame().style.format("{:.2f}"), width="stretch")
        st.markdown(
            f"- AUC no conjunto de teste: **{modelo['auc_teste']:.3f}**.\n"
            "- 5 kg/m² a mais de IMC têm efeito parecido com 10 anos a mais de idade, e o IMC é modificável.\n"
            "- **Limitações:** o desfecho é diagnóstico autorreferido e o modelo não foi calibrado para a "
            "população de Recife. A ferramenta serve para **priorizar acompanhamento, não para diagnosticar**.")
