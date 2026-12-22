import csv
import re
import time
import unicodedata
from pathlib import Path

import requests

from busca_documentos import HEADERS, descrever_erro, montar_url_arquivo, pedir_json


def padronizar_nome_arquivo(nome_cidade, sufixo_documento):
    texto = nome_cidade.strip().lower()
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = re.sub(r"[^a-z0-9]+", "_", texto).strip("_")
    return f"{texto}_{sufixo_documento}.pdf"


def extrair_portal_e_api_norma(link_norma):
    link_limpo = link_norma.strip().rstrip("/")
    if "/norma/" not in link_limpo:
        raise ValueError("link da norma em formato inesperado")
    portal, id_norma = link_limpo.rsplit("/norma/", 1)
    if not id_norma.isdigit():
        raise ValueError("número da norma não encontrado no link")
    return portal, f"{portal}/api/norma/normajuridica/{id_norma}/"


def descobrir_link_pdf(link_norma):
    portal, url_api = extrair_portal_e_api_norma(link_norma)
    dados = pedir_json(url_api)
    url_pdf = montar_url_arquivo(portal, dados.get("texto_integral"))
    if not url_pdf:
        raise ValueError("norma sem link de arquivo no campo texto_integral")
    return url_pdf


def descrever_erro_download(erro):
    if isinstance(erro, requests.RequestException):
        return descrever_erro(erro)
    if isinstance(erro, OSError):
        return f"erro ao gravar arquivo ({erro.strerror or erro})"
    return str(erro) or erro.__class__.__name__


def baixar_arquivo_pdf(url_pdf, caminho_destino, timeout=10, tentativas=2):
    caminho_destino = Path(caminho_destino)
    caminho_destino.parent.mkdir(parents=True, exist_ok=True)
    caminho_temp = caminho_destino.with_suffix(caminho_destino.suffix + ".part")

    for tentativa in range(1, tentativas + 1):
        try:
            with requests.get(
                url_pdf, headers=HEADERS, timeout=timeout, stream=True
            ) as resposta:
                if (
                    resposta.status_code in (429, 500, 502, 503, 504)
                    and tentativa < tentativas
                ):
                    time.sleep(1)
                    continue
                resposta.raise_for_status()

                with open(caminho_temp, mode="wb") as arquivo:
                    for pedaco in resposta.iter_content(chunk_size=65536):
                        if pedaco:
                            arquivo.write(pedaco)

            caminho_temp.replace(caminho_destino)
            return caminho_destino
        except (requests.Timeout, requests.ConnectionError):
            if caminho_temp.exists():
                caminho_temp.unlink()
            if tentativa < tentativas:
                time.sleep(1)
                continue
            raise
        except Exception:
            if caminho_temp.exists():
                caminho_temp.unlink()
            raise


def baixar_pdfs_do_csv(
    caminho_documentos="documentos.csv",
    pasta_pdfs="pdfs",
    pausa_segundos=1,
):
    pasta_destino = Path(pasta_pdfs)
    pasta_destino.mkdir(parents=True, exist_ok=True)

    with open(caminho_documentos, mode="r", encoding="utf-8-sig", newline="") as arquivo:
        linhas = list(csv.DictReader(arquivo))

    documentos_por_linha = (
        ("Lei Orgânica", "lei_organica", "link_lei_organica", "lei_organica"),
        ("Regimento Interno", "regimento", "link_regimento", "regimento"),
    )

    resultados = []
    fez_pedido_na_rede = False

    for linha in linhas:
        nome_cidade = linha["nome"].strip()

        for titulo_doc, col_status, col_link, sufixo in documentos_por_linha:
            status = linha.get(col_status, "").strip().lower()
            link_norma = linha.get(col_link, "").strip()

            if status != "sim" or not link_norma:
                continue

            nome_arquivo = padronizar_nome_arquivo(nome_cidade, sufixo)
            caminho_arquivo = pasta_destino / nome_arquivo
            link_pdf = ""
            motivo_erro = ""

            try:
                if fez_pedido_na_rede and pausa_segundos:
                    time.sleep(pausa_segundos)
                link_pdf = descobrir_link_pdf(link_norma)
                fez_pedido_na_rede = True

                if caminho_arquivo.exists() and caminho_arquivo.stat().st_size > 0:
                    tamanho_mb = caminho_arquivo.stat().st_size / (1024 * 1024)
                    print(
                        f"{nome_cidade} | {titulo_doc}: já está na pasta "
                        f"({nome_arquivo}, {tamanho_mb:.2f} MB)"
                    )
                else:
                    if pausa_segundos:
                        time.sleep(pausa_segundos)
                    baixar_arquivo_pdf(link_pdf, caminho_arquivo)
                    tamanho_mb = caminho_arquivo.stat().st_size / (1024 * 1024)
                    print(
                        f"{nome_cidade} | {titulo_doc}: baixado "
                        f"({nome_arquivo}, {tamanho_mb:.2f} MB)"
                    )
            except (requests.RequestException, ValueError, OSError) as erro:
                motivo_erro = descrever_erro_download(erro)
                print(f"{nome_cidade} | {titulo_doc}: erro ao baixar ({motivo_erro})")

            resultados.append(
                {
                    "nome": nome_cidade,
                    "documento": titulo_doc,
                    "link_pdf": link_pdf,
                    "arquivo": nome_arquivo if not motivo_erro else "",
                    "caminho_arquivo": str(caminho_arquivo) if not motivo_erro else "",
                    "motivo_erro": motivo_erro,
                }
            )

    baixados_ok = sum(1 for item in resultados if not item["motivo_erro"])
    print(f"\nConcluído: {baixados_ok} de {len(resultados)} documentos disponíveis em '{pasta_pdfs}'.")
    return resultados


if __name__ == "__main__":
    baixar_pdfs_do_csv()
