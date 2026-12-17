import csv
from unittest.mock import MagicMock, patch
import requests

from verifica_camaras import executar_verificacao, verificar_url


def test_verificar_url_sucesso():
    resposta_falsa = MagicMock()
    resposta_falsa.status_code = 200

    with patch("verifica_camaras.requests.get", return_value=resposta_falsa):
        resultado = verificar_url("https://exemplo.mg.leg.br")

    assert resultado == "HTTP 200"


def test_verificar_url_erro_conexao():
    with patch("verifica_camaras.requests.get", side_effect=requests.exceptions.ConnectionError):
        with patch("verifica_camaras.time.sleep"):
            resultado = verificar_url("https://site-inexistente.mg.leg.br", tentativas=2)

    assert resultado == "ERRO DE CONEXAO"


def test_verificar_url_timeout():
    with patch("verifica_camaras.requests.get", side_effect=requests.exceptions.Timeout):
        with patch("verifica_camaras.time.sleep"):
            resultado = verificar_url("https://site-lento.mg.leg.br", tentativas=2)

    assert resultado == "TIMEOUT"


def test_verificar_url_erro_ssl():
    with patch("verifica_camaras.requests.get", side_effect=requests.exceptions.SSLError):
        with patch("verifica_camaras.time.sleep"):
            resultado = verificar_url("https://ssl-invalido.mg.leg.br", tentativas=2)

    assert resultado == "ERRO SSL"


def test_executar_verificacao_gera_csv(tmp_path):
    entrada = tmp_path / "camaras_teste.csv"
    saida = tmp_path / "relatorio_teste.csv"

    entrada.write_text(
        "nome,site,portal\nItabirito,https://site.test,https://portal.test\n",
        encoding="utf-8",
    )

    with patch("verifica_camaras.verificar_url", side_effect=["HTTP 200", "ERRO DE CONEXAO"]):
        executar_verificacao(arquivo_entrada=str(entrada), arquivo_saida=str(saida))

    assert saida.exists()

    with open(saida, mode="r", encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))

    assert len(linhas) == 1
    assert linhas[0]["nome"] == "Itabirito"
    assert linhas[0]["status_site"] == "HTTP 200"
    assert linhas[0]["status_portal"] == "ERRO DE CONEXAO"
    assert linhas[0]["verificado_em"] != ""
