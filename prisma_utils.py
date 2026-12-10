import numpy as np
import pandas as pd


def prevalencia_cubo(cubo, por=None, desfecho="has"):
    """Prevalência ponderada (%) e IC 95% a partir do cubo de indicadores."""
    g = cubo.groupby(por, observed=True) if por else cubo.assign(_t=1).groupby("_t")
    s = g[[f"w_{desfecho}_num", f"w_{desfecho}_den", f"w2_{desfecho}", "n"]].sum()
    p = s[f"w_{desfecho}_num"] / s[f"w_{desfecho}_den"]
    n_ef = s[f"w_{desfecho}_den"] ** 2 / s[f"w2_{desfecho}"]
    ep = np.sqrt(p * (1 - p) / n_ef)
    return pd.DataFrame({"prevalencia_%": p * 100, "ic_inf": (p - 1.96 * ep) * 100,
                         "ic_sup": (p + 1.96 * ep) * 100, "n": s["n"]}).reset_index()


def risco_hipertensao(modelo, idade, imc, feminino, escolaridade):
    """Probabilidade de hipertensão pelo modelo logístico. escolaridade: '0a8', '9a11' ou '12+'."""
    b = modelo["variaveis"]
    z = (b["const"] + b["idade_10anos"] * idade / 10 + b["imc_5kg"] * imc / 5
         + b["sexo_feminino"] * feminino
         + b["esc_0a8"] * (escolaridade == "0a8") + b["esc_9a11"] * (escolaridade == "9a11"))
    p = 1 / (1 + np.exp(-z))
    return p, p >= modelo["limiar_youden"]
