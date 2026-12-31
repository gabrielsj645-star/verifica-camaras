import csv
from pathlib import Path

from pypdf import PdfReader

from banco import conectar, criar_tabelas


def _para_int(valor):
    texto = (valor or "").strip()
    if not texto:
        return 0
    return int(texto)


def _para_float(valor):
    texto = (valor or "").strip().replace(",", ".")
    if not texto:
        return 0.0
    return float(texto)


def ler_csv(caminho):
    """Lê um CSV em UTF-8 (com ou sem BOM) e devolve lista de dicionários."""
    with Path(caminho).open("r", encoding="utf-8-sig", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def extrair_paginas_documento(documento, pasta_pdfs="pdfs", pasta_ocr="ocr"):
    """Lê as páginas de um documento via pypdf ('pdf') ou pasta ocr ('ocr')."""
    tem_texto = (documento.get("tem_texto") or "").strip().lower()
    nome_arquivo = (documento.get("arquivo") or "").strip()
    if not nome_arquivo:
        return []

    paginas = []
    if tem_texto == "sim":
        caminho_pdf = Path(pasta_pdfs) / nome_arquivo
        leitor = PdfReader(caminho_pdf)
        for numero_pagina, pagina in enumerate(leitor.pages, start=1):
            texto = (pagina.extract_text() or "").strip()
            if not texto:
                continue
            paginas.append((numero_pagina, texto, "pdf"))
    elif tem_texto in {"não", "nao"}:
        prefixo = Path(nome_arquivo).stem
        arquivos_ocr = sorted(Path(pasta_ocr).glob(f"{prefixo}_pagina_*.txt"))
        for caminho_txt in arquivos_ocr:
            sufixo = caminho_txt.stem.rsplit("_pagina_", 1)[1]
            numero_pagina = int(sufixo)
            texto = caminho_txt.read_text(encoding="utf-8").strip()
            paginas.append((numero_pagina, texto, "ocr"))

    return paginas


def _gravar_camara_completa(
    conexao,
    linha_resultado,
    doc_info,
    linhas_pdfs_camara,
    pasta_pdfs,
    pasta_ocr,
):
    """Grava uma Câmara, seus documentos e suas páginas na mesma transação."""
    nome = linha_resultado["nome"].strip()
    conexao.execute(
        """
        INSERT INTO camaras (
            nome,
            site_abriu,
            portal_abriu,
            motivo_da_falha,
            data_verificacao,
            lei_organica,
            link_lei_organica,
            regimento,
            link_regimento,
            observacao_documentos,
            data_documentos
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(nome) DO UPDATE SET
            site_abriu = excluded.site_abriu,
            portal_abriu = excluded.portal_abriu,
            motivo_da_falha = excluded.motivo_da_falha,
            data_verificacao = excluded.data_verificacao,
            lei_organica = excluded.lei_organica,
            link_lei_organica = excluded.link_lei_organica,
            regimento = excluded.regimento,
            link_regimento = excluded.link_regimento,
            observacao_documentos = excluded.observacao_documentos,
            data_documentos = excluded.data_documentos
        """,
        (
            nome,
            linha_resultado.get("site_abriu", "").strip(),
            linha_resultado.get("portal_abriu", "").strip(),
            linha_resultado.get("motivo_da_falha", "").strip(),
            linha_resultado.get("data", "").strip(),
            doc_info.get("lei_organica", "").strip(),
            doc_info.get("link_lei_organica", "").strip(),
            doc_info.get("regimento", "").strip(),
            doc_info.get("link_regimento", "").strip(),
            doc_info.get("observacao", "").strip(),
            doc_info.get("data", "").strip(),
        ),
    )

    camara_id = conexao.execute(
        "SELECT id FROM camaras WHERE nome = ?",
        (nome,),
    ).fetchone()["id"]

    for linha_pdf in linhas_pdfs_camara:
        tipo = linha_pdf.get("documento", "").strip()
        conexao.execute(
            """
            INSERT INTO documentos (
                camara_id,
                tipo,
                link_pdf,
                arquivo,
                megabytes,
                paginas,
                tem_texto,
                paginas_com_texto,
                observacao,
                data
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(camara_id, tipo) DO UPDATE SET
                link_pdf = excluded.link_pdf,
                arquivo = excluded.arquivo,
                megabytes = excluded.megabytes,
                paginas = excluded.paginas,
                tem_texto = excluded.tem_texto,
                paginas_com_texto = excluded.paginas_com_texto,
                observacao = excluded.observacao,
                data = excluded.data
            """,
            (
                camara_id,
                tipo,
                linha_pdf.get("link_pdf", "").strip(),
                linha_pdf.get("arquivo", "").strip(),
                _para_float(linha_pdf.get("megabytes")),
                _para_int(linha_pdf.get("paginas")),
                linha_pdf.get("tem_texto", "").strip(),
                _para_int(linha_pdf.get("paginas_com_texto")),
                linha_pdf.get("observacao", "").strip(),
                linha_pdf.get("data", "").strip(),
            ),
        )

        documento_id = conexao.execute(
            """
            SELECT id FROM documentos
            WHERE camara_id = ? AND tipo = ?
            """,
            (camara_id, tipo),
        ).fetchone()["id"]

        paginas = extrair_paginas_documento(
            linha_pdf,
            pasta_pdfs=pasta_pdfs,
            pasta_ocr=pasta_ocr,
        )
        for numero_pagina, texto, origem in paginas:
            conexao.execute(
                """
                INSERT INTO paginas (
                    documento_id,
                    numero_pagina,
                    texto,
                    origem
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(documento_id, numero_pagina) DO UPDATE SET
                    texto = excluded.texto,
                    origem = excluded.origem
                """,
                (documento_id, numero_pagina, texto, origem),
            )


def carregar_camaras_e_documentos(
    caminho_banco=None,
    caminho_resultado="resultado.csv",
    caminho_documentos="documentos.csv",
    caminho_pdfs="pdfs.csv",
    pasta_pdfs="pdfs",
    pasta_ocr="ocr",
):
    """Lê os CSVs, PDFs e OCR e confirma cada Câmara em sua própria transação."""
    criar_tabelas(caminho_banco)

    linhas_resultado = ler_csv(caminho_resultado)
    linhas_documentos = ler_csv(caminho_documentos)
    linhas_pdfs = ler_csv(caminho_pdfs)

    docs_por_camara = {
        linha["nome"].strip(): linha for linha in linhas_documentos
    }
    pdfs_por_camara = {}
    for linha in linhas_pdfs:
        nome = linha["nome"].strip()
        pdfs_por_camara.setdefault(nome, []).append(linha)

    nomes_resultado = {linha["nome"].strip() for linha in linhas_resultado}
    for nome in pdfs_por_camara:
        if nome not in nomes_resultado:
            raise ValueError(
                f"Câmara '{nome}' do pdfs.csv "
                "não encontrada no resultado.csv"
            )

    conexao = conectar(caminho_banco)
    try:
        for linha in linhas_resultado:
            nome = linha["nome"].strip()
            with conexao:
                _gravar_camara_completa(
                    conexao=conexao,
                    linha_resultado=linha,
                    doc_info=docs_por_camara.get(nome, {}),
                    linhas_pdfs_camara=pdfs_por_camara.get(nome, []),
                    pasta_pdfs=pasta_pdfs,
                    pasta_ocr=pasta_ocr,
                )

        total_camaras = conexao.execute(
            "SELECT COUNT(*) FROM camaras"
        ).fetchone()[0]
        total_documentos = conexao.execute(
            "SELECT COUNT(*) FROM documentos"
        ).fetchone()[0]
        total_paginas = conexao.execute(
            "SELECT COUNT(*) FROM paginas"
        ).fetchone()[0]

        return total_camaras, total_documentos, total_paginas
    finally:
        conexao.close()


if __name__ == "__main__":
    camaras, documentos, paginas = carregar_camaras_e_documentos()
    print(
        f"Carga concluída: {camaras} câmaras, "
        f"{documentos} documentos e {paginas} páginas."
    )
