"""Abre o dashboard num navegador headless para evitar que ele durma por inatividade.

Se o app já estiver dormindo, clica no botão de acordar e espera ele voltar.
Sai com erro se o dashboard não carregar, para o GitHub avisar por e-mail.
"""
import sys

from playwright.sync_api import TimeoutError as PWTimeout
from playwright.sync_api import sync_playwright

URL = sys.argv[1]
TEXTO_APP = "PRISMA"  # texto que aparece na barra lateral quando o app carrega

with sync_playwright() as p:
    navegador = p.chromium.launch()
    pagina = navegador.new_page()
    pagina.goto(URL, wait_until="domcontentloaded", timeout=120_000)

    botao = pagina.get_by_role("button", name="get this app back up")
    try:
        botao.wait_for(timeout=15_000)
        print("App estava dormindo: clicando para acordar.")
        botao.click()
    except PWTimeout:
        print("App acordado.")

    app = pagina.frame_locator("iframe[title='streamlitApp']").get_by_text(TEXTO_APP).first
    try:
        app.wait_for(timeout=300_000)
        print("Dashboard carregado com sucesso.")
    except PWTimeout:
        pagina.screenshot(path="falha.png", full_page=True)
        print("ERRO: o dashboard não carregou em 5 minutos.")
        sys.exit(1)
    finally:
        navegador.close()
