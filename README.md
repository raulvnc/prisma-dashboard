# PRISMA — Dashboard

Plataforma de Priorização de Risco Integrada em Saúde na Atenção Básica.
Hipertensão e diabetes nas capitais brasileiras (Vigitel 2016–2023), com foco em Recife.

**Acesse o dashboard:** https://prisma-dashboard-8txtbhjpfb3psc2hbucssp.streamlit.app/

> Se aparecer a mensagem *"This app has gone to sleep due to inactivity"*, clique em
> **"Yes, get this app back up!"** e aguarde cerca de 1 minuto: o app volta normalmente.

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
