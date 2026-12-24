import re

from banco import conectar

PADROES = {
    "cpf": re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b"),
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "telefone": re.compile(
        r"(?:\(\s*0?\d{2}\s*\)\s*|\b0?\d{2}\s+)9?\d{4}[-.\s]\d{4}\b"
        r"|\b(?:[3-9]\d{3}|9\d{4})-\d{4}\b"
    ),
}


def buscar_dados_pessoais(caminho_banco=None):
    """Percorre a tabela paginas buscando CPF, e-mail e telefone."""
    conexao = conectar(caminho_banco)
    try:
        linhas = conexao.execute(
            """
            SELECT
                c.nome AS camara,
                d.tipo AS documento,
                p.numero_pagina,
                p.texto
            FROM paginas p
            JOIN documentos d ON d.id = p.documento_id
            JOIN camaras c ON c.id = d.camara_id
            ORDER BY c.nome, d.tipo, p.numero_pagina
            """
        ).fetchall()
    finally:
        conexao.close()

    ocorrencias = []
    for linha in linhas:
        texto = linha["texto"] or ""
        for tipo_dado, padrao in PADROES.items():
            for match in padrao.finditer(texto):
                ocorrencias.append(
                    {
                        "camara": linha["camara"],
                        "documento": linha["documento"],
                        "pagina": linha["numero_pagina"],
                        "tipo": tipo_dado,
                        "valor": match.group(0),
                    }
                )
    return ocorrencias


if __name__ == "__main__":
    achados = buscar_dados_pessoais()
    if not achados:
        print("Nenhum CPF, e-mail ou telefone encontrado na tabela paginas.")
    else:
        print(f"Total de ocorrências encontradas: {len(achados)}\n")
        for item in achados:
            print(
                f"[{item['tipo'].upper()}] {item['camara']} - "
                f"{item['documento']} (pág. {item['pagina']}): "
                f"{item['valor']}"
            )
