import csv
from pathlib import Path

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


def carregar_camaras_e_documentos(
    caminho_banco=None,
    caminho_resultado="resultado.csv",
    caminho_documentos="documentos.csv",
    caminho_pdfs="pdfs.csv",
):
    """Lê os três CSVs e grava as tabelas camaras e documentos sem duplicar."""
    criar_tabelas(caminho_banco)

    linhas_resultado = ler_csv(caminho_resultado)
    linhas_documentos = ler_csv(caminho_documentos)
    linhas_pdfs = ler_csv(caminho_pdfs)

    docs_por_camara = {
        linha["nome"].strip(): linha for linha in linhas_documentos
    }

    conexao = conectar(caminho_banco)
    try:
        with conexao:
            for linha in linhas_resultado:
                nome = linha["nome"].strip()
                doc_info = docs_por_camara.get(nome, {})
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
                        linha.get("site_abriu", "").strip(),
                        linha.get("portal_abriu", "").strip(),
                        linha.get("motivo_da_falha", "").strip(),
                        linha.get("data", "").strip(),
                        doc_info.get("lei_organica", "").strip(),
                        doc_info.get("link_lei_organica", "").strip(),
                        doc_info.get("regimento", "").strip(),
                        doc_info.get("link_regimento", "").strip(),
                        doc_info.get("observacao", "").strip(),
                        doc_info.get("data", "").strip(),
                    ),
                )

            cursor = conexao.execute("SELECT id, nome FROM camaras")
            ids_por_nome = {linha["nome"]: linha["id"] for linha in cursor}

            for linha in linhas_pdfs:
                nome = linha["nome"].strip()
                camara_id = ids_por_nome.get(nome)
                if camara_id is None:
                    raise ValueError(
                        f"Câmara '{nome}' do pdfs.csv "
                        "não encontrada no resultado.csv"
                    )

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
                        linha.get("documento", "").strip(),
                        linha.get("link_pdf", "").strip(),
                        linha.get("arquivo", "").strip(),
                        _para_float(linha.get("megabytes")),
                        _para_int(linha.get("paginas")),
                        linha.get("tem_texto", "").strip(),
                        _para_int(linha.get("paginas_com_texto")),
                        linha.get("observacao", "").strip(),
                        linha.get("data", "").strip(),
                    ),
                )

            total_camaras = conexao.execute(
                "SELECT COUNT(*) FROM camaras"
            ).fetchone()[0]
            total_documentos = conexao.execute(
                "SELECT COUNT(*) FROM documentos"
            ).fetchone()[0]

        return total_camaras, total_documentos
    finally:
        conexao.close()


if __name__ == "__main__":
    camaras, documentos = carregar_camaras_e_documentos()
    print(f"Carga concluída: {camaras} câmaras e {documentos} documentos.")
