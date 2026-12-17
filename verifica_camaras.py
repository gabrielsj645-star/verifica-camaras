import csv
import time
from datetime import datetime
import requests

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


def verificar_url(url, timeout=10, tentativas=2):
    for tentativa in range(1, tentativas + 1):
        try:
            resposta = requests.get(url, headers=HEADERS, timeout=timeout)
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


def executar_verificacao(arquivo_entrada="camaras.csv", arquivo_saida="relatorio.csv"):
    resultados = []

    with open(arquivo_entrada, mode="r", encoding="utf-8") as arquivo:
        leitor = csv.DictReader(arquivo)
        for linha in leitor:
            nome = linha["nome"]
            site = linha["site"]
            portal = linha["portal"]

            status_site = verificar_url(site)
            status_portal = verificar_url(portal)
            agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            print(f"{nome} | site: {status_site} | portal: {status_portal}")

            resultados.append({
                "nome": nome,
                "site": site,
                "status_site": status_site,
                "portal": portal,
                "status_portal": status_portal,
                "verificado_em": agora,
            })

    colunas = ["nome", "site", "status_site", "portal", "status_portal", "verificado_em"]
    with open(arquivo_saida, mode="w", encoding="utf-8", newline="") as saida:
        escritor = csv.DictWriter(saida, fieldnames=colunas)
        escritor.writeheader()
        escritor.writerows(resultados)

    print(f"\nRelatorio salvo em '{arquivo_saida}' ({len(resultados)} Camaras verificadas).")


if __name__ == "__main__":
    executar_verificacao()

