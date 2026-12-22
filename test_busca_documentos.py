import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import requests

import busca_documentos


class TestFiltrosEmenta(unittest.TestCase):
    def test_eh_consolidacao_aceita_texto_completo_e_rejeita_trecho(self):
        consolidacao = busca_documentos.limpar_texto(
            "Altera, consolida e compila as modificações realizadas na Resolução nº 16, de 1990 - Regimento Interno."
        )
        alteracao_artigo = busca_documentos.limpar_texto(
            "Consolida o art. 12 e o parágrafo único da Lei Orgânica."
        )

        self.assertTrue(busca_documentos.eh_consolidacao(consolidacao))
        self.assertFalse(busca_documentos.eh_consolidacao(alteracao_artigo))

    def test_eh_regimento_de_outro_orgao(self):
        banco_alimentos = busca_documentos.limpar_texto(
            "APROVA O REGIMENTO INTERNO DO BANCO DE ALIMENTOS DO MUNICÍPIO DE DIVINÓPOLIS-MG."
        )
        conselho = busca_documentos.limpar_texto(
            "Dispõe sobre o regimento interno do Conselho Municipal de Saúde."
        )
        camara = busca_documentos.limpar_texto(
            "Dispõe sobre o Regimento Interno da Câmara Municipal de Divinópolis."
        )

        self.assertTrue(busca_documentos.eh_regimento_de_outro_orgao(banco_alimentos))
        self.assertTrue(busca_documentos.eh_regimento_de_outro_orgao(conselho))
        self.assertFalse(busca_documentos.eh_regimento_de_outro_orgao(camara))

    def test_combina_expressao_principal_ignora_citacao_no_meio(self):
        citacao = busca_documentos.limpar_texto(
            "Regulamenta o Título VII da Resolução nº 392, de 2008, que dispõe sobre o Regimento Interno da Câmara."
        )
        principal = busca_documentos.limpar_texto(
            "Resolução nº 01, de 2016 - Dispõe sobre o Regimento Interno da Câmara Municipal."
        )

        self.assertFalse(
            busca_documentos.combina_expressao_principal(
                citacao, busca_documentos.EXPRESSOES_REGIMENTO
            )
        )
        self.assertTrue(
            busca_documentos.combina_expressao_principal(
                principal, busca_documentos.EXPRESSOES_REGIMENTO
            )
        )


class TestBuscaDocumentos(unittest.TestCase):
    @patch("busca_documentos.time.sleep", return_value=None)
    @patch("busca_documentos.verificar_texto_integral", return_value=(True, ""))
    @patch("busca_documentos.pedir_json")
    def test_buscar_lei_organica_por_tipo(self, mock_pedir_json, _mock_texto, _mock_sleep):
        tipos = [{"id": 7, "descricao": "Lei Orgânica"}]
        mock_pedir_json.return_value = {
            "results": [
                {
                    "id": 1865,
                    "__str__": "Lei Orgânica nº 1, de 1998",
                    "ementa": "LEI ORGÂNICA DO MUNICÍPIO DE DIVINÓPOLIS",
                    "texto_integral": "https://sapl.divinopolis.mg.leg.br/media/lo.pdf",
                }
            ]
        }

        encontrou, link, _ = busca_documentos.buscar_lei_organica(
            "https://sapl.divinopolis.mg.leg.br", tipos
        )

        self.assertEqual(encontrou, "sim")
        self.assertEqual(link, "https://sapl.divinopolis.mg.leg.br/norma/1865")

    @patch("busca_documentos.time.sleep", return_value=None)
    @patch("busca_documentos.pedir_json")
    def test_buscar_lei_organica_rejeita_cadastro_sem_arquivo(self, mock_pedir_json, _mock_sleep):
        tipos = [{"id": 7, "descricao": "Lei Orgânica"}]
        mock_pedir_json.side_effect = [
            {
                "results": [
                    {
                        "id": 99,
                        "__str__": "Lei Orgânica nº 1",
                        "ementa": "Lei Orgânica Municipal",
                        "texto_integral": None,
                    }
                ]
            },
            {"results": [], "pagination": {"links": {"next": None}}},
            {"results": [], "pagination": {"links": {"next": None}}},
        ]

        encontrou, link, motivo = busca_documentos.buscar_lei_organica(
            "https://sapl.exemplo.mg.leg.br", tipos
        )

        self.assertEqual(encontrou, "não")
        self.assertEqual(link, "")
        self.assertEqual(motivo, "norma cadastrada sem arquivo de texto")

    @patch("busca_documentos.time.sleep", return_value=None)
    @patch("busca_documentos.verificar_texto_integral", return_value=(True, ""))
    @patch("busca_documentos.pedir_json")
    def test_buscar_lei_organica_tipo_vazio_recorre_a_ementa(
        self, mock_pedir_json, _mock_texto, _mock_sleep
    ):
        tipos = [{"id": 4, "descricao": "Lei Orgânica Municipal"}]
        mock_pedir_json.side_effect = [
            {"results": []},
            {
                "results": [
                    {
                        "id": 10,
                        "__str__": "Emenda nº 5",
                        "ementa": "Altera o art. 10 da Lei Orgânica do Município.",
                    },
                    {
                        "id": 20,
                        "__str__": "Lei nº 1",
                        "ementa": "Promulga a Lei Orgânica do Município.",
                    },
                ],
                "pagination": {"links": {"next": None}},
            },
        ]

        encontrou, link, _ = busca_documentos.buscar_lei_organica(
            "https://sapl.exemplo.mg.leg.br", tipos
        )

        self.assertEqual(encontrou, "sim")
        self.assertEqual(link, "https://sapl.exemplo.mg.leg.br/norma/20")

    @patch("busca_documentos.time.sleep", return_value=None)
    @patch("busca_documentos.verificar_texto_integral", return_value=(True, ""))
    @patch("busca_documentos.pedir_json")
    def test_buscar_regimento_interno_ignora_falsos_positivos_divinopolis(
        self, mock_pedir_json, _mock_texto, _mock_sleep
    ):
        tipos = [
            {"id": 1, "descricao": "Decreto do Executivo"},
            {"id": 10, "descricao": "Regimento Interno da Câmara"},
            {"id": 11, "descricao": "Resolução"},
        ]
        mock_pedir_json.side_effect = [
            {"results": []},
            {
                "results": [
                    {
                        "id": 20173,
                        "tipo": 11,
                        "__str__": "Resolução nº 568, de 2024",
                        "ementa": "Dispõe sobre processos eletrônicos e regulamenta a Resolução nº 392, que dispõe sobre o Regimento Interno da Câmara Municipal de Divinópolis.",
                    },
                    {
                        "id": 14669,
                        "tipo": 1,
                        "__str__": "Decreto do Executivo nº 12.967",
                        "ementa": "APROVA O REGIMENTO INTERNO DO BANCO DE ALIMENTOS DO MUNICÍPIO DE DIVINÓPOLIS-MG.",
                    },
                    {
                        "id": 9262,
                        "tipo": 11,
                        "__str__": "Resolução nº 392, de 2008",
                        "ementa": "Regimento Interno da Câmara Municipal de Divinópolis.",
                    },
                ],
                "pagination": {"links": {"next": None}},
            },
        ]

        encontrou, link, _ = busca_documentos.buscar_regimento_interno(
            "https://sapl.divinopolis.mg.leg.br", tipos
        )

        self.assertEqual(encontrou, "sim")
        self.assertEqual(link, "https://sapl.divinopolis.mg.leg.br/norma/9262")

    @patch("busca_documentos.time.sleep", return_value=None)
    @patch("busca_documentos.verificar_texto_integral", return_value=(True, ""))
    @patch("busca_documentos.pedir_json")
    def test_buscar_regimento_interno_aceita_consolidacao_itabirito(
        self, mock_pedir_json, _mock_texto, _mock_sleep
    ):
        tipos = [{"id": 5, "descricao": "Resolução"}]
        mock_pedir_json.return_value = {
            "results": [
                {
                    "id": 3051,
                    "tipo": 5,
                    "__str__": "Resolução nº 20, de 2024",
                    "ementa": "Altera, consolida e compila as modificações realizadas na Resolução n.º 16, de 1990 - Regimento Interno da Câmara Municipal de Itabirito até o término da legislatura 2021-2024.",
                }
            ],
            "pagination": {"links": {"next": None}},
        }

        encontrou, link, _ = busca_documentos.buscar_regimento_interno(
            "https://sapl.itabirito.mg.leg.br", tipos
        )

        self.assertEqual(encontrou, "sim")
        self.assertEqual(link, "https://sapl.itabirito.mg.leg.br/norma/3051")

    @patch("busca_documentos.time.sleep", return_value=None)
    @patch("busca_documentos.buscar_regimento_interno")
    @patch("busca_documentos.buscar_lei_organica")
    @patch("busca_documentos.obter_tipos_norma")
    def test_gerar_documentos_csv_so_inclui_portais_abertos_e_anota_nao(
        self, mock_tipos, mock_lo, mock_ri, _mock_sleep
    ):
        mock_tipos.return_value = []
        mock_lo.return_value = ("sim", "https://sapl.piumhi.mg.leg.br/norma/834", "LO")
        mock_ri.return_value = ("não", "", "nada encontrado")

        with tempfile.TemporaryDirectory() as pasta_temp:
            pasta = Path(pasta_temp)
            caminho_camaras = pasta / "camaras.csv"
            caminho_resultado = pasta / "resultado.csv"
            caminho_saida = pasta / "documentos.csv"

            caminho_camaras.write_text(
                "nome,site,portal\n"
                "Betim,https://www.camarabetim.mg.gov.br,https://sapl.betim.mg.leg.br\n"
                "Piumhi,https://www.piumhi.mg.leg.br,https://sapl.piumhi.mg.leg.br\n",
                encoding="utf-8",
            )
            caminho_resultado.write_text(
                "nome,site_abriu,portal_abriu,motivo_da_falha,data\n"
                "Betim,sim,não,erro de DNS,18/12/2026 16:37\n"
                "Piumhi,sim,sim,,18/12/2026 16:38\n",
                encoding="utf-8",
            )

            busca_documentos.gerar_documentos_csv(
                str(caminho_camaras), str(caminho_resultado), str(caminho_saida)
            )

            with open(caminho_saida, mode="r", encoding="utf-8", newline="") as arquivo:
                linhas = list(csv.DictReader(arquivo))

        mock_tipos.assert_called_once_with("https://sapl.piumhi.mg.leg.br")
        self.assertEqual(len(linhas), 1)
        self.assertEqual(linhas[0]["nome"], "Piumhi")
        self.assertEqual(linhas[0]["lei_organica"], "sim")
        self.assertEqual(linhas[0]["regimento"], "não")
        self.assertEqual(linhas[0]["observacao"], "regimento: nada encontrado")
        self.assertTrue(linhas[0]["data"])

    @patch("busca_documentos.time.sleep", return_value=None)
    @patch("busca_documentos.buscar_regimento_interno")
    @patch("busca_documentos.buscar_lei_organica")
    @patch("busca_documentos.obter_tipos_norma")
    def test_gerar_documentos_csv_trata_falha_no_meio_da_busca(
        self, mock_tipos, mock_lo, mock_ri, _mock_sleep
    ):
        mock_tipos.return_value = []
        mock_lo.return_value = ("sim", "https://sapl.divinopolis.mg.leg.br/norma/1865", "LO")
        mock_ri.side_effect = requests.Timeout()

        with tempfile.TemporaryDirectory() as pasta_temp:
            pasta = Path(pasta_temp)
            caminho_camaras = pasta / "camaras.csv"
            caminho_resultado = pasta / "resultado.csv"
            caminho_saida = pasta / "documentos.csv"

            caminho_camaras.write_text(
                "nome,site,portal\n"
                "Divinópolis,https://www.divinopolis.mg.leg.br,https://sapl.divinopolis.mg.leg.br\n",
                encoding="utf-8",
            )
            caminho_resultado.write_text(
                "nome,site_abriu,portal_abriu,motivo_da_falha,data\n"
                "Divinópolis,sim,sim,,18/12/2026 16:38\n",
                encoding="utf-8",
            )

            busca_documentos.gerar_documentos_csv(
                str(caminho_camaras), str(caminho_resultado), str(caminho_saida)
            )

            with open(caminho_saida, mode="r", encoding="utf-8", newline="") as arquivo:
                linhas = list(csv.DictReader(arquivo))

        self.assertEqual(linhas[0]["lei_organica"], "sim")
        self.assertEqual(linhas[0]["regimento"], "não deu para saber")
        self.assertEqual(linhas[0]["observacao"], "regimento: tempo limite esgotado")

    @patch("busca_documentos.time.sleep", return_value=None)
    @patch("busca_documentos.buscar_regimento_interno")
    @patch("busca_documentos.buscar_lei_organica")
    @patch("busca_documentos.obter_tipos_norma")
    def test_erro1_camara_com_503_nao_derruba_a_proxima(
        self, mock_tipos, mock_lo, mock_ri, _mock_sleep
    ):
        resposta_503 = requests.Response()
        resposta_503.status_code = 503
        erro_503 = requests.HTTPError("503 Server Error", response=resposta_503)

        mock_tipos.side_effect = [[], erro_503, []]
        mock_lo.return_value = ("sim", "https://sapl.exemplo.mg.leg.br/norma/1", "LO")
        mock_ri.return_value = ("sim", "https://sapl.exemplo.mg.leg.br/norma/2", "RI")

        with tempfile.TemporaryDirectory() as pasta_temp:
            pasta = Path(pasta_temp)
            caminho_camaras = pasta / "camaras.csv"
            caminho_resultado = pasta / "resultado.csv"
            caminho_saida = pasta / "documentos.csv"

            caminho_camaras.write_text(
                "nome,site,portal\n"
                "Bom Despacho,https://www.bomdespacho.mg.leg.br,https://sapl.bomdespacho.mg.leg.br\n"
                "Divinópolis,https://www.divinopolis.mg.leg.br,https://sapl.divinopolis.mg.leg.br\n"
                "Piumhi,https://www.piumhi.mg.leg.br,https://sapl.piumhi.mg.leg.br\n",
                encoding="utf-8",
            )
            caminho_resultado.write_text(
                "nome,site_abriu,portal_abriu,motivo_da_falha,data\n"
                "Bom Despacho,sim,sim,,22/12/2026 12:00\n"
                "Divinópolis,sim,sim,,22/12/2026 12:00\n"
                "Piumhi,sim,sim,,22/12/2026 12:00\n",
                encoding="utf-8",
            )

            busca_documentos.gerar_documentos_csv(
                str(caminho_camaras), str(caminho_resultado), str(caminho_saida)
            )

            with open(caminho_saida, mode="r", encoding="utf-8", newline="") as arquivo:
                linhas = list(csv.DictReader(arquivo))

        self.assertEqual(mock_tipos.call_count, 3)
        self.assertEqual(len(linhas), 3)
        self.assertEqual(linhas[1]["nome"], "Divinópolis")
        self.assertEqual(linhas[1]["lei_organica"], "não deu para saber")
        self.assertEqual(linhas[1]["regimento"], "não deu para saber")
        self.assertIn("503", linhas[1]["observacao"])
        self.assertEqual(linhas[2]["nome"], "Piumhi")
        self.assertEqual(linhas[2]["lei_organica"], "sim")
        self.assertEqual(linhas[2]["regimento"], "sim")

    @patch("busca_documentos.time.sleep", return_value=None)
    @patch("busca_documentos.buscar_regimento_interno")
    @patch("busca_documentos.buscar_lei_organica")
    @patch("busca_documentos.obter_tipos_norma")
    def test_erro2_rodada_interrompida_mantem_camaras_ja_lidas_no_arquivo(
        self, mock_tipos, mock_lo, mock_ri, _mock_sleep
    ):
        mock_tipos.side_effect = [[], [], KeyboardInterrupt()]
        mock_lo.return_value = ("sim", "https://sapl.exemplo.mg.leg.br/norma/1", "LO")
        mock_ri.return_value = ("sim", "https://sapl.exemplo.mg.leg.br/norma/2", "RI")

        with tempfile.TemporaryDirectory() as pasta_temp:
            pasta = Path(pasta_temp)
            caminho_camaras = pasta / "camaras.csv"
            caminho_resultado = pasta / "resultado.csv"
            caminho_saida = pasta / "documentos.csv"

            caminho_camaras.write_text(
                "nome,site,portal\n"
                "Bom Despacho,https://www.bomdespacho.mg.leg.br,https://sapl.bomdespacho.mg.leg.br\n"
                "Divinópolis,https://www.divinopolis.mg.leg.br,https://sapl.divinopolis.mg.leg.br\n"
                "Piumhi,https://www.piumhi.mg.leg.br,https://sapl.piumhi.mg.leg.br\n",
                encoding="utf-8",
            )
            caminho_resultado.write_text(
                "nome,site_abriu,portal_abriu,motivo_da_falha,data\n"
                "Bom Despacho,sim,sim,,22/12/2026 12:00\n"
                "Divinópolis,sim,sim,,22/12/2026 12:00\n"
                "Piumhi,sim,sim,,22/12/2026 12:00\n",
                encoding="utf-8",
            )

            with self.assertRaises(KeyboardInterrupt):
                busca_documentos.gerar_documentos_csv(
                    str(caminho_camaras), str(caminho_resultado), str(caminho_saida)
                )

            self.assertTrue(caminho_saida.exists())
            with open(caminho_saida, mode="r", encoding="utf-8", newline="") as arquivo:
                linhas = list(csv.DictReader(arquivo))

        self.assertEqual([linha["nome"] for linha in linhas], ["Bom Despacho", "Divinópolis"])

    @patch("busca_documentos.time.sleep", return_value=None)
    @patch("busca_documentos.requests.get")
    @patch("busca_documentos.pedir_json")
    def test_erro3_arquivo_de_texto_com_503_vira_nao_deu_para_saber(
        self, mock_pedir_json, mock_get, _mock_sleep
    ):
        tipos = [{"id": 7, "descricao": "Lei Orgânica"}]
        mock_pedir_json.side_effect = [
            {
                "results": [
                    {
                        "id": 1865,
                        "__str__": "Lei Orgânica nº 1, de 1998",
                        "ementa": "Lei Orgânica Municipal",
                        "texto_integral": "https://sapl.exemplo.mg.leg.br/media/lo.pdf",
                    }
                ]
            },
            {"results": [], "pagination": {"links": {"next": None}}},
            {"results": [], "pagination": {"links": {"next": None}}},
        ]

        resposta_503 = MagicMock()
        resposta_503.status_code = 503
        resposta_503.__enter__.return_value = resposta_503
        mock_get.return_value = resposta_503

        encontrou, link, motivo = busca_documentos.buscar_lei_organica(
            "https://sapl.exemplo.mg.leg.br", tipos
        )

        self.assertEqual(encontrou, "não deu para saber")
        self.assertEqual(link, "")
        self.assertIn("503", motivo)


if __name__ == "__main__":
    unittest.main()
