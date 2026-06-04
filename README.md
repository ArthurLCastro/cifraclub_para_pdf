# Download Automático de Cifras do CifraClub em PDF

## Objetivo
Baixar automaticamente todas as cifras de um repertório do CifraClub no formato PDF e juntá-las em um único arquivo PDF ao final.

---

## Lista de músicas
URL da lista: https://www.cifraclub.com.br/musico/21286305/repertorio/51111501/

As músicas são acessíveis por URLs individuais. Exemplos reais da lista:
- https://www.cifraclub.com.br/comunidade-gerados-pela-imaculada/odres-novos/
- https://www.cifraclub.com.br/catolicas/vem-espirito/
- https://www.cifraclub.com.br/pe-fabio-de-melo/incendei-minha-alma/

---

## Como o site funciona

### Página da cifra
Cada música tem uma página com a cifra e acordes. O link para impressão segue o padrão:
```
https://www.cifraclub.com.br/<artista>/<musica>/imprimir.html
```

### Página de impressão
- Renderiza a cifra formatada para impressão (HTML com CSS limpo, sem navegação)
- Tem um painel lateral com opções: colunas, tablaturas, diagramas, capotraste, etc.
- O script abre o painel clicando em **"exibir"** e configura as opções conforme os argumentos passados na execução

---

## O que o script faz

1. **Ler a lista de músicas** acessando a URL do repertório com Playwright e extraindo todos os links das cifras
2. **Para cada música da lista:**
   - Abrir a página de impressão com Playwright e aguardar o conteúdo carregar
   - Configurar as opções de impressão via clique nos controles do painel (colunas, tablaturas, diagramas)
   - Salvar como PDF em `./cifras_pdf/`
   - Nomear o arquivo de forma ordenada (ex: `01_odres_novos.pdf`, `02_vem_espirito.pdf`)
3. **Juntar todos os PDFs** em um único arquivo final (`repertorio_completo.pdf`)
4. **Exibir progresso** no terminal a cada música processada
5. **Listar falhas** no final, caso alguma música não tenha sido baixada

---

## Stack

- **Python 3.10+**
- **Playwright** (`playwright install chromium`) — automação do browser e geração de PDF via `page.pdf()`
- **BeautifulSoup4** — para parsear o HTML da lista e extrair os links
- **pypdf** — para juntar os PDFs individuais no arquivo final

---

## Como usar

```bash
# Instalar dependências
pip install -r requirements.txt
playwright install chromium

# Executar com a lista padrão
python main.py

# Executar com uma lista específica
python main.py https://www.cifraclub.com.br/musico/<id>/repertorio/<id>/

# Opções disponíveis (todas desativadas por padrão, exceto onde indicado)
python main.py --colunas        # ativa cifra em duas colunas
python main.py --tabs           # inclui tablaturas
python main.py --diagramas      # inclui diagramas no fim da cifra

# Exemplo combinado
python main.py https://.../ --colunas --tabs
```

---

## Observações

- O site pode ter rate limiting — há um delay de 1,5 segundos entre cada música
- A lista de repertório é pública, não é necessário login
- A página de impressão carrega JavaScript — por isso usamos Playwright em vez de `requests`
- Erros por música são tratados individualmente: se uma falhar, o script continua com as demais

---

## Estrutura do projeto

```
cifraclub_to_pdf/
├── main.py                  # Script principal
├── requirements.txt         # Dependências
├── README.md                # Este arquivo
├── cifras_pdf/              # Pasta criada automaticamente com os PDFs individuais
│   ├── 01_odres_novos.pdf
│   ├── 02_vem_espirito.pdf
│   └── ...
└── repertorio_completo.pdf  # PDF final gerado na raiz
```
