import csv
import io
from unittest.mock import patch

import requests
from pypdf import PdfReader, PdfWriter
from pypdf.errors import DependencyError, PyPdfError

from baixa_pdfs import baixar_pdfs_do_csv
from verifica_pdfs import gerar_pdfs_csv, inspecionar_pdf


def criar_bytes_pdf_valido():
    escritor = PdfWriter()
    escritor.add_blank_page(width=200, height=200)
    buffer = io.BytesIO()
    escritor.write(buffer)
    return buffer.getvalue()


class RespostaFake:
    def __init__(self, status_code, conteudo=b""):
        self.status_code = status_code
        self._conteudo = conteudo

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(response=self)

    def iter_content(self, chunk_size=65536):
        if self._conteudo:
            yield self._conteudo


def test_download_que_falha_vira_nao_deu_para_saber_e_segue(tmp_path):
    arquivo_docs = tmp_path / "documentos.csv"
    pasta_pdfs = tmp_path / "pdfs"
    arquivo_saida = tmp_path / "pdfs.csv"

    with open(arquivo_docs, mode="w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(
            f,
            fieldnames=[
                "nome",
                "lei_organica",
                "link_lei_organica",
                "regimento",
                "link_regimento",
            ],
        )
        escritor.writeheader()
        escritor.writerow(
            {
                "nome": "Cidade Falha",
                "lei_organica": "sim",
                "link_lei_organica": "https://a.leg.br/norma/1",
                "regimento": "não",
                "link_regimento": "",
            }
        )
        escritor.writerow(
            {
                "nome": "Cidade Ok",
                "lei_organica": "sim",
                "link_lei_organica": "https://b.leg.br/norma/2",
                "regimento": "não",
                "link_regimento": "",
            }
        )

    pdf_valido = criar_bytes_pdf_valido()

    def fake_descobrir_link(link_norma):
        if "a.leg.br" in link_norma:
            return "https://a.leg.br/media/falha.pdf"
        return "https://b.leg.br/media/ok.pdf"

    def fake_get(url, **kwargs):
        if "falha.pdf" in url:
            return RespostaFake(503)
        return RespostaFake(200, pdf_valido)

    with (
        patch("baixa_pdfs.descobrir_link_pdf", side_effect=fake_descobrir_link),
        patch("baixa_pdfs.requests.get", side_effect=fake_get),
        patch("baixa_pdfs.time.sleep"),
    ):
        itens = baixar_pdfs_do_csv(
            caminho_documentos=str(arquivo_docs),
            pasta_pdfs=str(pasta_pdfs),
            pausa_segundos=0,
        )

    gerar_pdfs_csv(
        pasta_pdfs=str(pasta_pdfs),
        arquivo_documentos=str(arquivo_docs),
        arquivo_saida=str(arquivo_saida),
        itens_baixados=itens,
    )

    with open(arquivo_saida, mode="r", encoding="utf-8", newline="") as f:
        linhas = list(csv.DictReader(f))

    assert len(linhas) == 2
    assert linhas[0]["nome"] == "Cidade Falha"
    assert linhas[0]["tem_texto"] == "não deu para saber"
    assert "503" in linhas[0]["observacao"]
    assert linhas[1]["nome"] == "Cidade Ok"
    assert linhas[1]["paginas"] == "1"
    assert linhas[1]["tem_texto"] != "não deu para saber"


def test_pdf_que_nao_abre_vira_nao_deu_para_saber_e_segue(tmp_path):
    pasta_pdfs = tmp_path / "pdfs"
    pasta_pdfs.mkdir()
    arquivo_saida = tmp_path / "pdfs.csv"

    (pasta_pdfs / "01_corrompido_lei_organica.pdf").write_bytes(
        b"isso nao e um pdf valido"
    )
    (pasta_pdfs / "02_valido_lei_organica.pdf").write_bytes(
        criar_bytes_pdf_valido()
    )

    gerar_pdfs_csv(
        pasta_pdfs=str(pasta_pdfs),
        arquivo_documentos=str(tmp_path / "nao_existe.csv"),
        arquivo_saida=str(arquivo_saida),
    )

    with open(arquivo_saida, mode="r", encoding="utf-8", newline="") as f:
        linhas = list(csv.DictReader(f))

    assert len(linhas) == 2
    assert linhas[0]["arquivo"] == "01_corrompido_lei_organica.pdf"
    assert linhas[0]["tem_texto"] == "não deu para saber"
    assert "erro ao abrir PDF" in linhas[0]["observacao"]
    assert linhas[1]["arquivo"] == "02_valido_lei_organica.pdf"
    assert linhas[1]["paginas"] == "1"
    assert linhas[1]["tem_texto"] != "não deu para saber"


def test_pdf_cifrado_com_dependency_error_nao_derruba_os_proximos(tmp_path):
    pasta_pdfs = tmp_path / "pdfs"
    pasta_pdfs.mkdir()
    arquivo_saida = tmp_path / "pdfs.csv"

    pdf_valido = criar_bytes_pdf_valido()
    (pasta_pdfs / "01_cifrado_lei_organica.pdf").write_bytes(pdf_valido)
    (pasta_pdfs / "02_valido_lei_organica.pdf").write_bytes(pdf_valido)

    class LeitorCifradoFake:
        is_encrypted = True

        def decrypt(self, senha):
            raise DependencyError("cryptography>=3.1 is required for AES algorithm")

    def fake_pdf_reader(caminho):
        if "01_cifrado" in str(caminho):
            return LeitorCifradoFake()
        return PdfReader(caminho)

    with patch("verifica_pdfs.PdfReader", side_effect=fake_pdf_reader):
        gerar_pdfs_csv(
            pasta_pdfs=str(pasta_pdfs),
            arquivo_documentos=str(tmp_path / "nao_existe.csv"),
            arquivo_saida=str(arquivo_saida),
        )

    with open(arquivo_saida, mode="r", encoding="utf-8", newline="") as f:
        linhas = list(csv.DictReader(f))

    assert len(linhas) == 2
    assert linhas[0]["arquivo"] == "01_cifrado_lei_organica.pdf"
    assert linhas[0]["tem_texto"] == "não deu para saber"
    assert "DependencyError" in linhas[0]["observacao"]
    assert linhas[1]["arquivo"] == "02_valido_lei_organica.pdf"
    assert linhas[1]["paginas"] == "1"
    assert linhas[1]["tem_texto"] != "não deu para saber"


def test_falha_na_leitura_das_paginas_vira_nao_deu_para_saber(tmp_path):
    caminho_pdf = tmp_path / "pagina_com_erro.pdf"
    caminho_pdf.write_bytes(criar_bytes_pdf_valido())

    class PaginaComErroFake:
        def extract_text(self):
            raise PyPdfError("erro ao ler pagina")

    class LeitorComErroFake:
        is_encrypted = False

        def __init__(self):
            self.pages = [PaginaComErroFake(), PaginaComErroFake()]

    with patch("verifica_pdfs.PdfReader", return_value=LeitorComErroFake()):
        resultado = inspecionar_pdf(caminho_pdf)

    assert resultado["tem_texto"] == "não deu para saber"
    assert "falharam na leitura" in resultado["observacao"]
    assert "imagem escaneada" not in resultado["observacao"]

