import sqlite3
from pathlib import Path

from config import carregar_configuracao


def obter_caminho_banco(caminho_banco=None):
    """Retorna o caminho do banco SQLite, lendo do .env se não for informado."""
    if caminho_banco is not None:
        return Path(caminho_banco)
    config = carregar_configuracao()
    return Path(config["CAMINHO_DO_BANCO"])


def conectar(caminho_banco=None):
    """Abre conexão com o SQLite garantindo a pasta e foreign_keys ligadas."""
    caminho = obter_caminho_banco(caminho_banco)
    if caminho.parent != Path("."):
        caminho.parent.mkdir(parents=True, exist_ok=True)
    conexao = sqlite3.connect(caminho)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


def criar_tabelas(caminho_banco=None):
    """Cria as tabelas camaras, documentos e paginas caso ainda não existam."""
    conexao = conectar(caminho_banco)
    try:
        with conexao:
            conexao.execute(
                """
                CREATE TABLE IF NOT EXISTS camaras (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT NOT NULL UNIQUE,
                    site_abriu TEXT NOT NULL DEFAULT '',
                    portal_abriu TEXT NOT NULL DEFAULT '',
                    motivo_da_falha TEXT NOT NULL DEFAULT '',
                    data_verificacao TEXT NOT NULL DEFAULT '',
                    lei_organica TEXT NOT NULL DEFAULT '',
                    link_lei_organica TEXT NOT NULL DEFAULT '',
                    regimento TEXT NOT NULL DEFAULT '',
                    link_regimento TEXT NOT NULL DEFAULT '',
                    observacao_documentos TEXT NOT NULL DEFAULT '',
                    data_documentos TEXT NOT NULL DEFAULT ''
                )
                """
            )
            conexao.execute(
                """
                CREATE TABLE IF NOT EXISTS documentos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    camara_id INTEGER NOT NULL,
                    tipo TEXT NOT NULL,
                    link_pdf TEXT NOT NULL DEFAULT '',
                    arquivo TEXT NOT NULL DEFAULT '',
                    megabytes REAL NOT NULL DEFAULT 0.0,
                    paginas INTEGER NOT NULL DEFAULT 0,
                    tem_texto TEXT NOT NULL DEFAULT '',
                    paginas_com_texto INTEGER NOT NULL DEFAULT 0,
                    observacao TEXT NOT NULL DEFAULT '',
                    data TEXT NOT NULL DEFAULT '',
                    FOREIGN KEY (camara_id) REFERENCES camaras(id),
                    UNIQUE (camara_id, tipo)
                )
                """
            )
            conexao.execute(
                """
                CREATE TABLE IF NOT EXISTS paginas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    documento_id INTEGER NOT NULL,
                    numero_pagina INTEGER NOT NULL,
                    texto TEXT NOT NULL DEFAULT '',
                    origem TEXT NOT NULL CHECK (origem IN ('pdf', 'ocr')),
                    FOREIGN KEY (documento_id) REFERENCES documentos(id),
                    UNIQUE (documento_id, numero_pagina)
                )
                """
            )
    finally:
        conexao.close()


if __name__ == "__main__":
    criar_tabelas()
    print(f"Banco criado com sucesso em: {obter_caminho_banco()}")
