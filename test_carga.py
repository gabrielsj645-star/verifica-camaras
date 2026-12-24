import csv
import sqlite3

import pytest

import carga
from config import carregar_configuracao


def _escrever_csv(caminho, colunas, linhas):
    with caminho.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas)
        escritor.writeheader()
        escritor.writerows(linhas)


def _criar_cenario_teste(tmp_path):
    """Cria CSVs e arquivos de OCR pequenos em tmp_path com 3 Câmaras."""
    caminho_resultado = tmp_path / "resultado.csv"
    caminho_documentos = tmp_path / "documentos.csv"
    caminho_pdfs = tmp_path / "pdfs.csv"
    pasta_pdfs = tmp_path / "pdfs"
    pasta_ocr = tmp_path / "ocr"
    pasta_pdfs.mkdir()
    pasta_ocr.mkdir()

    _escrever_csv(
        caminho_resultado,
        ["nome", "site_abriu", "portal_abriu", "motivo_da_falha", "data"],
        [
            {
                "nome": "Camara 1",
                "site_abriu": "sim",
                "portal_abriu": "sim",
                "motivo_da_falha": "",
                "data": "2026-12-20",
            },
            {
                "nome": "Camara 2",
                "site_abriu": "sim",
                "portal_abriu": "sim",
                "motivo_da_falha": "",
                "data": "2026-12-20",
            },
            {
                "nome": "Camara 3",
                "site_abriu": "sim",
                "portal_abriu": "sim",
                "motivo_da_falha": "",
                "data": "2026-12-20",
            },
        ],
    )

    _escrever_csv(
        caminho_documentos,
        [
            "nome",
            "lei_organica",
            "link_lei_organica",
            "regimento",
            "link_regimento",
            "observacao",
            "data",
        ],
        [
            {
                "nome": "Camara 1",
                "lei_organica": "sim",
                "link_lei_organica": "https://exemplo.test/c1-lei.pdf",
                "regimento": "não",
                "link_regimento": "",
                "observacao": "",
                "data": "2026-12-20",
            },
            {
                "nome": "Camara 2",
                "lei_organica": "sim",
                "link_lei_organica": "https://exemplo.test/c2-lei.pdf",
                "regimento": "não",
                "link_regimento": "",
                "observacao": "",
                "data": "2026-12-20",
            },
            {
                "nome": "Camara 3",
                "lei_organica": "sim",
                "link_lei_organica": "https://exemplo.test/c3-lei.pdf",
                "regimento": "sim",
                "link_regimento": "https://exemplo.test/c3-reg.pdf",
                "observacao": "",
                "data": "2026-12-20",
            },
        ],
    )

    _escrever_csv(
        caminho_pdfs,
        [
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
        ],
        [
            {
                "nome": "Camara 1",
                "documento": "Lei Orgânica",
                "link_pdf": "https://exemplo.test/c1-lei.pdf",
                "arquivo": "c1_lei.pdf",
                "megabytes": "0.1",
                "paginas": "2",
                "tem_texto": "não",
                "paginas_com_texto": "0",
                "observacao": "",
                "data": "2026-12-20",
            },
            {
                "nome": "Camara 2",
                "documento": "Lei Orgânica",
                "link_pdf": "https://exemplo.test/c2-lei.pdf",
                "arquivo": "c2_lei.pdf",
                "megabytes": "0.1",
                "paginas": "2",
                "tem_texto": "não",
                "paginas_com_texto": "0",
                "observacao": "",
                "data": "2026-12-20",
            },
            {
                "nome": "Camara 3",
                "documento": "Lei Orgânica",
                "link_pdf": "https://exemplo.test/c3-lei.pdf",
                "arquivo": "c3_lei.pdf",
                "megabytes": "0.1",
                "paginas": "2",
                "tem_texto": "não",
                "paginas_com_texto": "0",
                "observacao": "",
                "data": "2026-12-20",
            },
            {
                "nome": "Camara 3",
                "documento": "Regimento Interno",
                "link_pdf": "https://exemplo.test/c3-reg.pdf",
                "arquivo": "c3_reg.pdf",
                "megabytes": "0.1",
                "paginas": "2",
                "tem_texto": "não",
                "paginas_com_texto": "0",
                "observacao": "",
                "data": "2026-12-20",
            },
        ],
    )

    for prefixo in ("c1_lei", "c2_lei", "c3_lei", "c3_reg"):
        for num in (1, 2):
            arquivo_txt = pasta_ocr / f"{prefixo}_pagina_{num:03d}.txt"
            arquivo_txt.write_text(
                f"Texto inventado de {prefixo} pagina {num}.",
                encoding="utf-8",
            )

    return {
        "caminho_banco": tmp_path / "teste.db",
        "caminho_resultado": caminho_resultado,
        "caminho_documentos": caminho_documentos,
        "caminho_pdfs": caminho_pdfs,
        "pasta_pdfs": pasta_pdfs,
        "pasta_ocr": pasta_ocr,
    }


def test_falha_no_segundo_documento_da_terceira_camara(tmp_path, monkeypatch):
    cenario = _criar_cenario_teste(tmp_path)
    extrair_original = carga.extrair_paginas_documento

    def extrair_com_falha(documento, pasta_pdfs="pdfs", pasta_ocr="ocr"):
        if documento["arquivo"] == "c3_reg.pdf":
            raise RuntimeError("Falha simulada no segundo documento")
        return extrair_original(
            documento, pasta_pdfs=pasta_pdfs, pasta_ocr=pasta_ocr
        )

    monkeypatch.setattr(carga, "extrair_paginas_documento", extrair_com_falha)

    with pytest.raises(RuntimeError, match="Falha simulada"):
        carga.carregar_camaras_e_documentos(**cenario)

    conexao = sqlite3.connect(cenario["caminho_banco"])
    try:
        nomes_camaras = {
            linha[0]
            for linha in conexao.execute("SELECT nome FROM camaras").fetchall()
        }
        paginas_por_camara = dict(
            conexao.execute(
                """
                SELECT c.nome, COUNT(p.id)
                FROM camaras c
                LEFT JOIN documentos d ON d.camara_id = c.id
                LEFT JOIN paginas p ON p.documento_id = d.id
                GROUP BY c.nome
                """
            ).fetchall()
        )
    finally:
        conexao.close()

    assert nomes_camaras == {"Camara 1", "Camara 2"}
    assert paginas_por_camara.get("Camara 1") == 2
    assert paginas_por_camara.get("Camara 2") == 2
    assert paginas_por_camara.get("Camara 3", 0) == 0


def test_carga_duas_vezes_mantem_mesmas_contagens(tmp_path):
    cenario = _criar_cenario_teste(tmp_path)

    primeira = carga.carregar_camaras_e_documentos(**cenario)
    segunda = carga.carregar_camaras_e_documentos(**cenario)

    assert primeira == (3, 4, 8)
    assert segunda == primeira


def test_env_sem_valor_para_com_mensagem(tmp_path, monkeypatch):
    for var in (
        "CAMINHO_DO_BANCO",
        "CAMINHO_DO_TESSERACT",
        "CHAVE_DE_TREINO",
    ):
        monkeypatch.delenv(var, raising=False)

    arquivo_env = tmp_path / ".env"
    arquivo_env.write_text(
        "CAMINHO_DO_BANCO=dados/camaras.db\n"
        "CAMINHO_DO_TESSERACT=C:\\Tesseract\\tesseract.exe\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="CHAVE_DE_TREINO"):
        carregar_configuracao(caminho_env=arquivo_env)
