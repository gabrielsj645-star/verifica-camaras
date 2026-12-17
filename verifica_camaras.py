import csv
import time
import requests


def verificar_url(url, timeout=10, tentativas=2):
    for tentativa in range(1, tentativas + 1):
        try:
            resposta = requests.get(url, timeout=timeout)
            return f"HTTP {resposta.status_code}"
        except requests.exceptions.Timeout:
            erro = "TIMEOUT"
        except requests.exceptions.SSLError:
            erro = "ERRO SSL"
        except requests.exceptions.ConnectionError:
            erro = "ERRO DE CONEXAO"
        except requests.exceptions.RequestException as e:
            erro = f"ERRO ({type(e).__name__})"

        if tentativa < tentativas:
            time.sleep(1)

    return erro


if __name__ == "__main__":
    with open("camaras.csv", mode="r", encoding="utf-8") as arquivo:
        leitor = csv.DictReader(arquivo)
        for linha in leitor:
            nome = linha["nome"]
            site = linha["site"]
            portal = linha["portal"]

            status_site = verificar_url(site)
            status_portal = verificar_url(portal)

            print(f"{nome} | site: {status_site} | portal: {status_portal}")
