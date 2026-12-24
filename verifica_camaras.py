import csv
import time
from datetime import datetime

import requests

from baixa_pdfs import baixar_pdfs_do_csv
from busca_documentos import gerar_documentos_csv
from verifica_pdfs import gerar_pdfs_csv

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


def motivo_http(codigo):
    if codigo == 404:
        return "a página não existe (404)"
    if codigo == 403:
        return "o servidor recusou o pedido (403)"
    if codigo == 500:
        return "erro interno no servidor (500)"
    return f"respondeu com o código {codigo}"


def eh_erro_dns(erro):
    texto = str(erro).lower()
    sinais_dns = (
        "nameresolutionerror",
        "failed to resolve",
        "getaddrinfo failed",
        "name or service not known",
        "nodename nor servname provided",
    )
    return any(sinal in texto for sinal in sinais_dns)


def verificar_url(url, timeout=10, tentativas=2):
    """Tenta abrir um endereço. Devolve ('sim', '') ou ('não', motivo)."""
    motivo = "erro desconhecido"

    for tentativa in range(1, tentativas + 1):
        try:
            resposta = requests.get(url, headers=HEADERS, timeout=timeout)
            if resposta.status_code == 200:
                return "sim", ""
            if resposta.status_code >= 500:
                motivo = motivo_http(resposta.status_code)
            else:
                return "não", motivo_http(resposta.status_code)
        except requests.exceptions.Timeout:
            motivo = "o servidor não respondeu no tempo limite"
        except requests.exceptions.SSLError:
            motivo = "erro de certificado SSL"
        except requests.exceptions.ConnectionError as erro:
            if eh_erro_dns(erro):
                return "não", "endereço não existe (erro de DNS)"
            motivo = "erro de conexão"
        except requests.exceptions.RequestException as erro:
            motivo = f"erro inesperado ({type(erro).__name__})"

        if tentativa < tentativas:
            time.sleep(1)

    return "não", motivo


def executar_verificacao(
    arquivo_entrada="camaras.csv",
    arquivo_saida="resultado.csv",
    pausa_entre_camaras=1,
):
    with open(arquivo_entrada, mode="r", encoding="utf-8") as arquivo:
        camaras = list(csv.DictReader(arquivo))

    colunas = ["nome", "site_abriu", "portal_abriu", "motivo_da_falha", "data"]
    total_salvo = 0

    with open(arquivo_saida, mode="w", encoding="utf-8", newline="") as saida:
        escritor = csv.DictWriter(saida, fieldnames=colunas)
        escritor.writeheader()
        saida.flush()

        for indice, linha in enumerate(camaras):
            if indice > 0 and pausa_entre_camaras:
                time.sleep(pausa_entre_camaras)

            nome = linha["nome"]
            site_abriu, motivo_site = verificar_url(linha["site"])
            portal_abriu, motivo_portal = verificar_url(linha["portal"])

            partes = []
            if site_abriu != "sim":
                partes.append(f"site: {motivo_site}")
            if portal_abriu != "sim":
                partes.append(f"portal: {motivo_portal}")
            motivo_da_falha = "; ".join(partes)

            data = datetime.now().strftime("%d/%m/%Y %H:%M")
            print(
                f"{nome} | site: {site_abriu} | portal: {portal_abriu}"
                f" | {motivo_da_falha or 'ok'}"
            )

            escritor.writerow(
                {
                    "nome": nome,
                    "site_abriu": site_abriu,
                    "portal_abriu": portal_abriu,
                    "motivo_da_falha": motivo_da_falha,
                    "data": data,
                }
            )
            saida.flush()
            total_salvo += 1

    print(f"\nResultado salvo em '{arquivo_saida}' ({total_salvo} Câmaras).")


if __name__ == "__main__":
    executar_verificacao()
    gerar_documentos_csv("camaras.csv", "resultado.csv", "documentos.csv")
    itens_baixados = baixar_pdfs_do_csv("documentos.csv", "pdfs")
    gerar_pdfs_csv(
        pasta_pdfs="pdfs",
        arquivo_documentos="documentos.csv",
        arquivo_saida="pdfs.csv",
        itens_baixados=itens_baixados,
    )
