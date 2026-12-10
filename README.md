# PRISMA — Dashboard

Plataforma de Priorização de Risco Integrada em Saúde na Atenção Básica.
Hipertensão e diabetes nas capitais brasileiras (Vigitel 2016–2023), com foco em Recife.

## Estrutura
```
app.py                 # dashboard Streamlit
prisma_utils.py        # funções de cálculo (as mesmas do notebook)
requirements.txt
.streamlit/config.toml # tema
data/                  # camada Ouro exportada pelo notebook
  cubo_indicadores.parquet
  modelo_hipertensao.json
```

## Rodar localmente
```
pip install -r requirements.txt
streamlit run app.py
```

## Fonte
Vigitel — Ministério da Saúde. Prevalências de diagnóstico médico autorreferido, ponderadas por `pesorake`.
