import re
import time
from pathlib import Path

from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
from pypdf import PdfWriter

BASE_URL = "https://www.cifraclub.com.br"
LISTA_URL = "https://www.cifraclub.com.br/musico/21286305/repertorio/51111501/"
OUTPUT_DIR = Path("cifras_pdf")
FINAL_PDF = Path("repertorio_completo.pdf")
DELAY_SECONDS = 1.5


def extrair_links_lista(page, url: str) -> list[str]:
    page.goto(url, wait_until="domcontentloaded")
    html = page.content()
    soup = BeautifulSoup(html, "html.parser")

    links = []
    for a in soup.find_all("a", href=True):
        href = a["href"].split("#")[0]  # remove fragmento #key=...
        # Links de cifras: dois segmentos com letras/hífens seguidos de /
        if re.match(r"^/[a-z][a-z0-9-]+/[a-z][a-z0-9-]+/$", href):
            full_url = BASE_URL + href
            if full_url not in links:
                links.append(full_url)

    return links


def slug_para_nome(url: str) -> str:
    partes = url.rstrip("/").split("/")
    return partes[-1].replace("-", "_")


def baixar_cifra_pdf(page, url_cifra: str, caminho_saida: Path) -> None:
    url_impressao = url_cifra.rstrip("/") + "/imprimir.html#tabs=false&columns=true"
    page.goto(url_impressao, wait_until="domcontentloaded")
    # Aguarda o conteúdo da cifra estar presente no DOM
    page.wait_for_selector("pre, .cifra_cnt, #cifra_de_print", timeout=15000)
    page.pdf(path=str(caminho_saida), format="A4", print_background=True)


def juntar_pdfs(pasta: Path, saida: Path) -> None:
    writer = PdfWriter()
    arquivos = sorted(pasta.glob("*.pdf"))

    for arquivo in arquivos:
        writer.append(str(arquivo))

    with open(saida, "wb") as f:
        writer.write(f)

    print(f"\nPDF final gerado: {saida} ({len(arquivos)} músicas)")


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)
    falhas = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()

        print("Buscando lista de músicas...")
        links = extrair_links_lista(page, LISTA_URL)

        if not links:
            print("Nenhum link encontrado. Verifique a URL da lista.")
            browser.close()
            return

        print(f"{len(links)} músicas encontradas.\n")

        for i, url in enumerate(links, start=1):
            nome = slug_para_nome(url)
            nome_arquivo = f"{i:02d}_{nome}.pdf"
            caminho = OUTPUT_DIR / nome_arquivo

            print(f"[{i:02d}/{len(links)}] {nome}...", end=" ", flush=True)

            try:
                baixar_cifra_pdf(page, url, caminho)
                print("OK")
            except Exception as e:
                print(f"ERRO: {e}")
                falhas.append((i, url, str(e)))

            time.sleep(DELAY_SECONDS)

        browser.close()

    if falhas:
        print(f"\n{len(falhas)} música(s) com falha:")
        for i, url, erro in falhas:
            print(f"  [{i:02d}] {url} — {erro}")

    pdfs_gerados = sorted(OUTPUT_DIR.glob("*.pdf"))
    if pdfs_gerados:
        juntar_pdfs(OUTPUT_DIR, FINAL_PDF)
    else:
        print("Nenhum PDF gerado, abortando junção.")


if __name__ == "__main__":
    main()
