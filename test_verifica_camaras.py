import csv
from unittest.mock import MagicMock, patch

import requests

from verifica_camaras import executar_verificacao, verificar_url


def test_itabirito_abre():
    resposta_falsa = MagicMock()
    resposta_falsa.status_code = 200

    with patch("verifica_camaras.requests.get", return_value=resposta_falsa):
        abriu, motivo = verificar_url("https://www.itabirito.mg.leg.br")

    assert abriu == "sim"
    assert motivo == ""


def test_portal_betim_falha_porque_a_conexao_nao_abre():
    with (
        patch(
            "verifica_camaras.requests.get",
            side_effect=requests.exceptions.ConnectionError,
        ),
        patch("verifica_camaras.time.sleep"),
    ):
        abriu, motivo = verificar_url("https://sapl.betim.mg.leg.br", tentativas=2)

    assert abriu == "não"
    assert "conexão" in motivo


def test_endereco_que_nao_existe_falha_com_erro_dns():
    erro_dns = requests.exceptions.ConnectionError(
        "Failed to resolve 'sapl.betim.mg.leg.br' (NameResolutionError)"
    )

    with (
        patch("verifica_camaras.requests.get", side_effect=erro_dns) as mock_get,
        patch("verifica_camaras.time.sleep") as mock_sleep,
    ):
        abriu, motivo = verificar_url("https://sapl.betim.mg.leg.br", tentativas=2)

    assert abriu == "não"
    assert "DNS" in motivo
    assert mock_get.call_count == 1
    assert mock_sleep.call_count == 0


def test_pagina_que_nao_existe_falha_com_404():
    resposta_falsa = MagicMock()
    resposta_falsa.status_code = 404

    with patch("verifica_camaras.requests.get", return_value=resposta_falsa):
        abriu, motivo = verificar_url(
            "https://www.itabirito.mg.leg.br/pagina-que-nao-existe"
        )

    assert abriu == "não"
    assert "404" in motivo


def test_verificar_url_timeout():
    with (
        patch(
            "verifica_camaras.requests.get",
            side_effect=requests.exceptions.Timeout,
        ),
        patch("verifica_camaras.time.sleep"),
    ):
        abriu, motivo = verificar_url("https://site-lento.mg.leg.br", tentativas=2)

    assert abriu == "não"
    assert "tempo limite" in motivo


def test_verificar_url_erro_ssl():
    with (
        patch(
            "verifica_camaras.requests.get",
            side_effect=requests.exceptions.SSLError,
        ),
        patch("verifica_camaras.time.sleep"),
    ):
        abriu, motivo = verificar_url("https://ssl-invalido.mg.leg.br", tentativas=2)

    assert abriu == "não"
    assert "SSL" in motivo


def test_servidor_que_recusa_nao_conta_como_aberto():
    resposta_falsa = MagicMock()
    resposta_falsa.status_code = 403

    with patch("verifica_camaras.requests.get", return_value=resposta_falsa) as mock_get:
        abriu, motivo = verificar_url("https://www.cmrn.mg.gov.br", tentativas=2)

    assert abriu == "não"
    assert "403" in motivo
    assert mock_get.call_count == 1


def test_erro_500_tenta_novamente_e_falha():
    resposta_falsa = MagicMock()
    resposta_falsa.status_code = 500

    with (
        patch("verifica_camaras.requests.get", return_value=resposta_falsa) as mock_get,
        patch("verifica_camaras.time.sleep") as mock_sleep,
    ):
        abriu, motivo = verificar_url("https://site-instavel.mg.leg.br", tentativas=2)

    assert abriu == "não"
    assert "500" in motivo
    assert mock_get.call_count == 2
    assert mock_sleep.call_count == 1


def test_erro_500_na_primeira_e_abre_na_segunda():
    resposta_500 = MagicMock()
    resposta_500.status_code = 500
    resposta_200 = MagicMock()
    resposta_200.status_code = 200

    with (
        patch(
            "verifica_camaras.requests.get",
            side_effect=[resposta_500, resposta_200],
        ) as mock_get,
        patch("verifica_camaras.time.sleep") as mock_sleep,
    ):
        abriu, motivo = verificar_url("https://site-instavel.mg.leg.br", tentativas=2)

    assert abriu == "sim"
    assert motivo == ""
    assert mock_get.call_count == 2
    assert mock_sleep.call_count == 1


def test_executar_verificacao_gera_csv(tmp_path):
    entrada = tmp_path / "camaras_teste.csv"
    saida = tmp_path / "resultado_teste.csv"

    entrada.write_text(
        "nome,site,portal\nItabirito,https://site.test,https://portal.test\n",
        encoding="utf-8",
    )

    with patch(
        "verifica_camaras.verificar_url",
        side_effect=[("sim", ""), ("não", "erro de conexão")],
    ):
        executar_verificacao(
            arquivo_entrada=str(entrada),
            arquivo_saida=str(saida),
            pausa_entre_camaras=0,
        )

    with open(saida, mode="r", encoding="utf-8") as arquivo:
        linhas = list(csv.DictReader(arquivo))

    assert len(linhas) == 1
    assert linhas[0]["nome"] == "Itabirito"
    assert linhas[0]["site_abriu"] == "sim"
    assert linhas[0]["portal_abriu"] == "não"
    assert linhas[0]["motivo_da_falha"] == "portal: erro de conexão"
    assert linhas[0]["data"] != ""

