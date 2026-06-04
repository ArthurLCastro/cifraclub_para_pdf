import argparse
import logging
import re
import sys
import time
from datetime import datetime
from pathlib import Path

from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from pypdf import PdfWriter

BASE_URL = "https://www.cifraclub.com.br"
DEFAULT_LISTA_URL = "https://www.cifraclub.com.br/musico/21286305/repertorio/51111501/"
OUTPUTS_DIR = Path("outputs")
DELAY_SECONDS = 1.5


def criar_pasta_saida() -> Path:
    timestamp = datetime.now().strftime("%Y-%m-%d_%Hh%Mm%Sseg")
    pasta = OUTPUTS_DIR / timestamp
    (pasta / "cifras_pdf").mkdir(parents=True)
    return pasta


def configurar_log(pasta: Path) -> None:
    log_path = pasta / "execucao.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def extrair_lista(page, url: str) -> tuple[str, list[str]]:
    page.goto(url, wait_until="domcontentloaded")
    html = page.content()
    soup = BeautifulSoup(html, "html.parser")

    titulo_tag = soup.find("span", class_="songbook-title")
    titulo = titulo_tag.get_text(strip=True) if titulo_tag else "Repertório"

    links = []
    for a in soup.find_all("a", href=True):
        href = a["href"].split("#")[0]  # remove fragmento #key=...
        # Links de cifras: dois segmentos com letras/hífens seguidos de /
        if re.match(r"^/[a-z][a-z0-9-]+/[a-z][a-z0-9-]+/$", href):
            full_url = BASE_URL + href
            if full_url not in links:
                links.append(full_url)

    return titulo, links


def slug_para_nome(url: str) -> str:
    partes = url.rstrip("/").split("/")
    return partes[-1].replace("-", "_")


def gerar_capa_pdf(page, titulo: str, caminho_saida: Path) -> None:
    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  body {{
    display: flex;
    align-items: center;
    justify-content: center;
    height: 100vh;
    margin: 0;
    font-family: Arial, sans-serif;
  }}
  h1 {{
    font-size: 36px;
    text-align: center;
    color: #000;
  }}
</style>
</head>
<body>
  <h1>{titulo}</h1>
</body>
</html>"""
    page.set_content(html, wait_until="load")
    page.pdf(path=str(caminho_saida), format="A4")


def baixar_cifra_pdf(page, url_cifra: str, caminho_saida: Path, colunas: bool, tabs: bool, diagramas: bool, preto: bool) -> None:
    url_impressao = url_cifra.rstrip("/") + "/imprimir.html"
    page.goto(url_impressao, wait_until="load")
    page.wait_for_selector(".cifra_cnt", timeout=15000)
    page.evaluate("document.querySelector('img.logo')?.remove()")

    # Seleciona cor preta para acordes e artista (letras já vêm pretas por padrão)
    if preto:
        page.locator("#js-color_acorde .t_cor1").click()
        page.wait_for_timeout(200)

    # Abre o painel de opções
    page.click("#side-exibir")
    page.wait_for_selector("#c-exibir", state="visible", timeout=5000)
    page.wait_for_timeout(200)

    # Duas colunas (desmarcado por padrão)
    if colunas and not page.locator("#exib1").is_checked():
        page.locator("label[for='exib1']").click()
    elif not colunas and page.locator("#exib1").is_checked():
        page.locator("label[for='exib1']").click()
    page.wait_for_timeout(200)

    # Tablaturas (marcado por padrão)
    if tabs and not page.locator("#exib4").is_checked():
        page.locator("label[for='exib4']").click()
    elif not tabs and page.locator("#exib4").is_checked():
        page.locator("label[for='exib4']").click()
    page.wait_for_timeout(200)

    # Diagramas no fim da cifra (marcado por padrão)
    if diagramas and not page.locator("#exib3").is_checked():
        page.locator("label[for='exib3']").click()
    elif not diagramas and page.locator("#exib3").is_checked():
        page.locator("label[for='exib3']").click()
    page.wait_for_timeout(1000)

    page.pdf(path=str(caminho_saida), format="A4", print_background=True)


def juntar_pdfs(pasta_cifras: Path, saida: Path, capa: Path | None) -> None:
    writer = PdfWriter()

    if capa and capa.exists():
        writer.append(str(capa))

    for arquivo in sorted(pasta_cifras.glob("*.pdf")):
        writer.append(str(arquivo))

    with open(saida, "wb") as f:
        writer.write(f)

    total = len(list(pasta_cifras.glob("*.pdf")))
    logging.info(f"PDF final gerado: {saida} ({total} música{'s' if total != 1 else ''})")


def parse_args():
    parser = argparse.ArgumentParser(description="Baixa cifras do CifraClub em PDF.")
    parser.add_argument("url", nargs="?", default=DEFAULT_LISTA_URL, help="URL do repertório")
    parser.add_argument("--colunas", action=argparse.BooleanOptionalAction, default=False, help="Cifra em duas colunas (padrão: desativado)")
    parser.add_argument("--tabs", action=argparse.BooleanOptionalAction, default=False, help="Incluir tablaturas (padrão: desativado)")
    parser.add_argument("--diagramas", action=argparse.BooleanOptionalAction, default=False, help="Incluir diagramas no fim da cifra (padrão: desativado)")
    parser.add_argument("--preto", action=argparse.BooleanOptionalAction, default=False, help="Usar cor preta para acordes e artista (padrão: desativado)")
    parser.add_argument("--capa", action=argparse.BooleanOptionalAction, default=True, help="Adicionar página de capa com o título do repertório (padrão: ativado)")
    return parser.parse_args()


def main():
    args = parse_args()

    pasta_saida = criar_pasta_saida()
    pasta_cifras = pasta_saida / "cifras_pdf"
    capa_pdf = pasta_saida / "_capa.pdf" if args.capa else None

    configurar_log(pasta_saida)
    logging.info(f"URL: {args.url}")
    logging.info(f"Parâmetros: colunas={args.colunas}, tabs={args.tabs}, diagramas={args.diagramas}, preto={args.preto}, capa={args.capa}")
    falhas = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        logging.info(f"Buscando lista de músicas em: {args.url}")
        titulo, links = extrair_lista(page, args.url)

        if not links:
            logging.error("Nenhum link encontrado. Verifique a URL da lista.")
            browser.close()
            return

        nome_arquivo = re.sub(r'[\\/*?:"<>|]', "", titulo).strip()
        final_pdf = pasta_saida / f"{nome_arquivo}.pdf"

        logging.info(f"Título: {titulo}")
        logging.info(f"{len(links)} músicas encontradas.")
        logging.info(f"Saída: {pasta_saida}\n")

        if args.capa:
            gerar_capa_pdf(page, titulo, capa_pdf)

        for i, url in enumerate(links, start=1):
            nome = slug_para_nome(url)
            nome_arquivo = f"{i:02d}_{nome}.pdf"
            caminho = pasta_cifras / nome_arquivo

            try:
                baixar_cifra_pdf(page, url, caminho, args.colunas, args.tabs, args.diagramas, args.preto)
                logging.info(f"[{i:02d}/{len(links)}] {nome} OK")
            except Exception as e:
                logging.error(f"[{i:02d}/{len(links)}] {nome} ERRO: {e}")
                falhas.append((i, url, str(e)))

            time.sleep(DELAY_SECONDS)

        browser.close()

    if falhas:
        logging.error(f"{len(falhas)} música(s) com falha:")
        for i, url, erro in falhas:
            logging.error(f"  [{i:02d}] {url} — {erro}")

    pdfs_gerados = list(pasta_cifras.glob("*.pdf"))
    if pdfs_gerados:
        logging.info("")
        juntar_pdfs(pasta_cifras, final_pdf, capa_pdf)
        if capa_pdf and capa_pdf.exists():
            capa_pdf.unlink()
    else:
        logging.error("Nenhum PDF gerado, abortando junção.")


if __name__ == "__main__":
    main()
