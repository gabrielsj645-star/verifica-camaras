import csv
import io
import time
from pathlib import Path

import pymupdf
import pytesseract
from PIL import Image

from config import carregar_configuracao

ARQUIVO_PDFS = Path("pdfs.csv")
PASTA_PDFS = Path("pdfs")
PASTA_OCR = Path("ocr")
DPI_OCR = 200
IDIOMA_OCR = "por"


def listar_pdfs_sem_texto(caminho_csv=ARQUIVO_PDFS):
    """Retorna os nomes dos arquivos marcados sem texto no pdfs.csv."""
    arquivos = []
    with Path(caminho_csv).open(encoding="utf-8-sig", newline="") as f:
        leitor = csv.DictReader(f)
        for linha in leitor:
            tem_texto = (linha.get("tem_texto") or "").strip().lower()
            arquivo = (linha.get("arquivo") or "").strip()
            if tem_texto in {"não", "nao"} and arquivo:
                arquivos.append(arquivo)
    return arquivos


def caminho_txt_pagina(pasta_ocr, nome_pdf, numero_pagina):
    """Monta o caminho do arquivo .txt de uma página na pasta ocr."""
    prefixo = Path(nome_pdf).stem
    return Path(pasta_ocr) / f"{prefixo}_pagina_{numero_pagina:03d}.txt"


def extrair_texto_pagina(pagina, dpi=DPI_OCR, idioma=IDIOMA_OCR):
    """Converte uma página do PDF em imagem e executa o OCR em português."""
    pixmap = pagina.get_pixmap(dpi=dpi)
    with Image.open(io.BytesIO(pixmap.tobytes("png"))) as imagem:
        return pytesseract.image_to_string(imagem, lang=idioma)


def processar_pdf_ocr(
    caminho_pdf,
    pasta_ocr=PASTA_OCR,
    dpi=DPI_OCR,
    idioma=IDIOMA_OCR,
):
    """Executa OCR página a página, pulando as já prontas e seguindo se falhar."""
    caminho_pdf = Path(caminho_pdf)
    pasta_ocr = Path(pasta_ocr)
    pasta_ocr.mkdir(parents=True, exist_ok=True)

    lidas = 0
    puladas = 0
    falhas = 0
    inicio = time.monotonic()

    with pymupdf.open(caminho_pdf) as doc:
        total = len(doc)
        print(f"Iniciando OCR de {caminho_pdf.name} ({total} páginas)...")

        for indice in range(total):
            numero_pagina = indice + 1
            destino = caminho_txt_pagina(
                pasta_ocr, caminho_pdf.name, numero_pagina
            )

            if destino.exists():
                puladas += 1
                continue

            try:
                texto = extrair_texto_pagina(
                    doc[indice], dpi=dpi, idioma=idioma
                )
                destino.write_text(texto, encoding="utf-8")
                lidas += 1
                decorrido = time.monotonic() - inicio
                print(
                    f"[{numero_pagina}/{total}] salva em {destino.name} "
                    f"({decorrido:.1f}s)"
                )
            except (OSError, RuntimeError, ValueError) as erro:
                falhas += 1
                print(
                    f"[{numero_pagina}/{total}] erro no OCR de "
                    f"{caminho_pdf.name}: {erro}"
                )

    return {
        "arquivo": caminho_pdf.name,
        "lidas": lidas,
        "puladas": puladas,
        "falhas": falhas,
    }


def executar_ocr():
    """Configura o Tesseract pelo .env e processa todos os PDFs sem texto."""
    config = carregar_configuracao()
    caminho_tesseract = config["CAMINHO_DO_TESSERACT"]
    if not Path(caminho_tesseract).is_file():
        raise FileNotFoundError(
            f"Tesseract não encontrado em: {caminho_tesseract}"
        )
    pytesseract.pytesseract.tesseract_cmd = caminho_tesseract

    pdfs_sem_texto = listar_pdfs_sem_texto()
    if not pdfs_sem_texto:
        print("Nenhum PDF marcado como sem texto em pdfs.csv.")
        return []

    resultados = []
    for nome_pdf in pdfs_sem_texto:
        caminho_pdf = PASTA_PDFS / nome_pdf
        if not caminho_pdf.is_file():
            print(f"Arquivo não encontrado, pulando: {caminho_pdf}")
            continue
        resumo = processar_pdf_ocr(caminho_pdf)
        resultados.append(resumo)
        print(
            f"Resumo {resumo['arquivo']}: "
            f"{resumo['lidas']} lidas, "
            f"{resumo['puladas']} puladas, "
            f"{resumo['falhas']} falhas."
        )

    return resultados


if __name__ == "__main__":
    executar_ocr()
