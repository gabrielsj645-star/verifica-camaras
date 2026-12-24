import csv
import unicodedata
from datetime import datetime
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import DependencyError, PyPdfError

MIN_CARACTERES_POR_PAGINA = 50


def normalizar_nome(texto):
    """Converte 'Bom Despacho' ou 'Divinópolis' para 'bom_despacho' / 'divinopolis'."""
    sem_acento = (
        unicodedata.normalize("NFKD", texto)
        .encode("ascii", "ignore")
        .decode("ascii")
    )
    return "_".join(sem_acento.lower().split())


def carregar_metadados(arquivo_documentos="documentos.csv"):
    """Mapeia o nome do arquivo PDF para nome da Câmara, documento e link."""
    mapa = {}
    caminho = Path(arquivo_documentos)
    if not caminho.exists():
        return mapa

    with open(caminho, mode="r", encoding="utf-8", newline="") as f:
        for linha in csv.DictReader(f):
            nome = linha.get("nome", "").strip()
            slug = normalizar_nome(nome)

            if linha.get("lei_organica", "").strip().lower() == "sim":
                mapa[f"{slug}_lei_organica.pdf"] = {
                    "nome": nome,
                    "documento": "Lei Orgânica",
                    "link_pdf": linha.get("link_lei_organica", "").strip(),
                }

            if linha.get("regimento", "").strip().lower() == "sim":
                mapa[f"{slug}_regimento.pdf"] = {
                    "nome": nome,
                    "documento": "Regimento Interno",
                    "link_pdf": linha.get("link_regimento", "").strip(),
                }

    return mapa


def inspecionar_pdf(caminho_pdf, metadados=None):
    """Lê um PDF e devolve os dados no formato pedido para o pdfs.csv."""
    caminho = Path(caminho_pdf)
    info = metadados or {}
    data_hoje = datetime.now().strftime("%d/%m/%Y")

    base = {
        "nome": info.get("nome", ""),
        "documento": info.get("documento", ""),
        "link_pdf": info.get("link_pdf", ""),
        "arquivo": caminho.name,
        "megabytes": 0.0,
        "paginas": 0,
        "tem_texto": "não deu para saber",
        "paginas_com_texto": 0,
        "observacao": "",
        "data": data_hoje,
    }

    try:
        base["megabytes"] = round(caminho.stat().st_size / (1024 * 1024), 2)
        leitor = PdfReader(caminho)
        if leitor.is_encrypted and leitor.decrypt("") == 0:
            base["observacao"] = "PDF protegido por senha"
            return base

        total_paginas = len(leitor.pages)
        base["paginas"] = total_paginas
        if total_paginas == 0:
            base["tem_texto"] = "não"
            base["observacao"] = "PDF sem páginas"
            return base

        total_caracteres = 0
        paginas_com_texto = 0
        paginas_com_erro = 0

        for pagina in leitor.pages:
            try:
                texto = pagina.extract_text() or ""
                qtd = len("".join(texto.split()))
                total_caracteres += qtd
                if qtd >= MIN_CARACTERES_POR_PAGINA:
                    paginas_com_texto += 1
            except (PyPdfError, ValueError, KeyError, TypeError, IndexError):
                paginas_com_erro += 1

        media = total_caracteres / total_paginas
        base["paginas_com_texto"] = paginas_com_texto

        if media >= MIN_CARACTERES_POR_PAGINA and paginas_com_texto >= total_paginas / 2:
            base["tem_texto"] = "sim"
            observacao = ""
        elif paginas_com_erro > 0:
            base["tem_texto"] = "não deu para saber"
            observacao = f"{paginas_com_erro} página(s) falharam na leitura"
        elif paginas_com_texto > 0:
            base["tem_texto"] = "não"
            observacao = (
                f"pouco texto extraível ({paginas_com_texto} de {total_paginas} "
                "páginas têm texto; maioria parece imagem escaneada)"
            )
        else:
            base["tem_texto"] = "não"
            observacao = "sem texto extraível (provavelmente imagem escaneada)"

        if paginas_com_erro > 0 and base["tem_texto"] == "sim":
            aviso = f"{paginas_com_erro} página(s) falharam na leitura"
            observacao = f"{observacao}; {aviso}" if observacao else aviso

        base["observacao"] = observacao
        return base

    except (
        PyPdfError,
        DependencyError,
        OSError,
        ValueError,
        NotImplementedError,
    ) as erro:
        base["observacao"] = f"erro ao abrir PDF ({type(erro).__name__})"
        return base


def registrar_falha_download(item):
    """Monta a linha do pdfs.csv quando o download do documento falha."""
    return {
        "nome": item.get("nome", ""),
        "documento": item.get("documento", ""),
        "link_pdf": item.get("link_pdf", ""),
        "arquivo": "",
        "megabytes": 0.0,
        "paginas": 0,
        "tem_texto": "não deu para saber",
        "paginas_com_texto": 0,
        "observacao": f"falha no download ({item.get('motivo_erro', 'erro desconhecido')})",
        "data": datetime.now().strftime("%d/%m/%Y"),
    }


def gerar_pdfs_csv(
    pasta_pdfs="pdfs",
    arquivo_documentos="documentos.csv",
    arquivo_saida="pdfs.csv",
    itens_baixados=None,
):
    colunas = [
        "nome",
        "documento",
        "link_pdf",
        "arquivo",
        "megabytes",
        "paginas",
        "tem_texto",
        "paginas_com_texto",
        "observacao",
        "data",
    ]

    if itens_baixados is None:
        pasta = Path(pasta_pdfs)
        if not pasta.exists():
            print(f"Pasta '{pasta_pdfs}' não encontrada.")
            return

        arquivos = sorted(pasta.glob("*.pdf"))
        if not arquivos:
            print(f"Nenhum PDF encontrado em '{pasta_pdfs}'.")
            return

        metadados_por_arquivo = carregar_metadados(arquivo_documentos)
        fila = [
            {
                "caminho_arquivo": str(caminho),
                "metadados": metadados_por_arquivo.get(caminho.name),
                "motivo_erro": "",
            }
            for caminho in arquivos
        ]
    else:
        fila = [
            {
                "caminho_arquivo": item.get("caminho_arquivo", ""),
                "metadados": item,
                "motivo_erro": item.get("motivo_erro", ""),
            }
            for item in itens_baixados
        ]

    com_texto = 0
    sem_texto = 0
    com_erro = 0

    with open(arquivo_saida, mode="w", encoding="utf-8", newline="") as saida:
        escritor = csv.DictWriter(saida, fieldnames=colunas)
        escritor.writeheader()
        saida.flush()

        for entrada in fila:
            if entrada["motivo_erro"]:
                resultado = registrar_falha_download(entrada["metadados"])
                rotulo = f"{resultado['nome']} - {resultado['documento']}"
                print(f"Lendo {rotulo}...", end=" ", flush=True)
            else:
                caminho = Path(entrada["caminho_arquivo"])
                print(f"Lendo {caminho.name}...", end=" ", flush=True)
                resultado = inspecionar_pdf(caminho, entrada["metadados"])

            escritor.writerow(resultado)
            saida.flush()

            if resultado["tem_texto"] == "sim":
                com_texto += 1
            elif resultado["tem_texto"] == "não":
                sem_texto += 1
            else:
                com_erro += 1

            detalhe = f" | {resultado['observacao']}" if resultado["observacao"] else ""
            print(
                f"tem_texto: {resultado['tem_texto']} "
                f"({resultado['paginas_com_texto']}/{resultado['paginas']} págs com texto, "
                f"{resultado['megabytes']} MB){detalhe}"
            )

    print(
        f"\nConcluído: {len(fila)} PDFs analisados em '{arquivo_saida}' "
        f"(com texto: {com_texto}, sem texto/imagem: {sem_texto}, erro: {com_erro})."
    )


if __name__ == "__main__":
    gerar_pdfs_csv()
