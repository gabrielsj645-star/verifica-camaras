import csv
import time
import unicodedata
from datetime import datetime

import requests


HEADERS = {"User-Agent": "Mozilla/5.0"}

PALAVRAS_ALTERACAO = (
    "altera",
    "acrescenta",
    "modifica",
    "revoga",
    "da nova redacao",
    "inclui",
    "suprime",
)

PALAVRAS_OUTRO_ORGAO = (
    "comite",
    "conselho",
    "comissao",
    "escola",
    "ouvidoria",
    "procuradoria",
    "controladoria",
    "parlamento jovem",
    "camara jovem",
    "fundo",
)

EXPRESSOES_REGIMENTO = (
    "dispoe sobre o regimento interno",
    "dispoe sobre o novo regimento interno",
    "institui o regimento interno",
    "institui o novo regimento interno",
    "aprova o regimento interno",
    "estabelece o regimento interno",
    "contem o regimento interno",
    "consolida o regimento interno",
    "reformula o regimento interno",
    "revisa o regimento interno",
    "promulga o regimento interno",
    "adota o regimento interno",
    "novo regimento interno",
)

EXPRESSOES_LEI_ORGANICA = (
    "lei organica do municipio",
    "lei organica municipal",
    "promulga a lei organica",
    "institui a lei organica",
    "dispoe sobre a lei organica",
    "consolida a lei organica",
)


def limpar_texto(texto):
    texto = texto.lower()
    texto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def proxima_pagina(dados):
    paginacao = dados.get("pagination")
    if isinstance(paginacao, dict):
        links = paginacao.get("links")
        if isinstance(links, dict):
            return links.get("next")
    return dados.get("next")


def descrever_erro(erro):
    if isinstance(erro, requests.exceptions.Timeout):
        return "tempo limite esgotado"
    if isinstance(erro, requests.exceptions.SSLError):
        return "erro de certificado SSL"
    if isinstance(erro, requests.exceptions.ConnectionError):
        return "erro de conexão"
    if isinstance(erro, requests.exceptions.HTTPError) and erro.response is not None:
        return f"HTTP {erro.response.status_code}"
    if isinstance(erro, ValueError):
        return "API não retornou JSON válido"
    return erro.__class__.__name__


def pedir_json(url, params=None, tentativas=2):
    for tentativa in range(1, tentativas + 1):
        try:
            resposta = requests.get(url, params=params, headers=HEADERS, timeout=10)
            if resposta.status_code in (429, 500, 502, 503, 504) and tentativa < tentativas:
                time.sleep(1)
                continue
            resposta.raise_for_status()
            return resposta.json()
        except (requests.Timeout, requests.ConnectionError):
            if tentativa < tentativas:
                time.sleep(1)
                continue
            raise


def montar_url_arquivo(url_portal, texto_integral):
    if not texto_integral:
        return ""
    texto = str(texto_integral).strip()
    if texto.startswith(("http://", "https://")):
        return texto
    if not texto.startswith("/"):
        texto = "/" + texto
    return f"{url_portal}{texto}"


def verificar_texto_integral(url_portal, norma):
    url_arquivo = montar_url_arquivo(url_portal, norma.get("texto_integral"))
    if not url_arquivo:
        return False, "norma cadastrada sem arquivo de texto"

    time.sleep(1)
    try:
        with requests.get(url_arquivo, headers=HEADERS, timeout=10, stream=True) as resposta:
            if resposta.status_code == 200:
                return True, ""
            if resposta.status_code in (404, 410):
                return False, f"arquivo de texto não encontrado (HTTP {resposta.status_code})"
            return None, f"arquivo de texto não abriu (HTTP {resposta.status_code})"
    except requests.RequestException as erro:
        return None, f"arquivo de texto não abriu ({descrever_erro(erro)})"


def obter_tipos_norma(url_portal):
    url_tipos = f"{url_portal}/api/norma/tiponormajuridica/"
    todos_tipos = []

    for pagina in range(1, 11):
        if pagina > 1:
            time.sleep(1)
        dados = pedir_json(url_tipos, params={"page": pagina})
        todos_tipos.extend(dados.get("results", []))
        if not proxima_pagina(dados):
            break

    return todos_tipos


def eh_consolidacao(ementa_limpa):
    tem_palavra = "consolida" in ementa_limpa or "compila" in ementa_limpa
    cita_trecho = any(
        termo in ementa_limpa
        for termo in ("art.", "arts.", "artigo", "inciso", "paragrafo")
    )
    return tem_palavra and not cita_trecho


def combina_expressao_principal(ementa_limpa, expressoes):
    for exp in expressoes:
        if ementa_limpa.startswith(exp):
            return True
        for separador in (" - ", ": ", " – ", " — "):
            if f"{separador}{exp}" in ementa_limpa:
                return True
    return False


def eh_regimento_de_outro_orgao(ementa_limpa):
    if any(palavra in ementa_limpa for palavra in PALAVRAS_OUTRO_ORGAO):
        return True

    prefixos_orgao = (
        "regimento interno do ",
        "regimento interno da ",
        "regimento interno dos ",
        "regimento interno das ",
    )
    permitidos = (
        "regimento interno da camara",
        "regimento interno do poder legislativo",
        "regimento interno da casa",
        "regimento interno do legislativo",
    )

    if any(prefixo in ementa_limpa for prefixo in prefixos_orgao):
        return not any(ok in ementa_limpa for ok in permitidos)
    return False


def formatar_norma(norma):
    titulo = (norma.get("__str__") or "").strip()
    ementa = " ".join((norma.get("ementa") or "").split())
    if titulo and ementa:
        return f"{titulo} | {ementa}"
    return titulo or ementa or "(sem título/ementa)"


def buscar_lei_organica(url_portal, tipos):
    id_tipo = None
    for tipo in tipos:
        nome_tipo = limpar_texto(tipo.get("descricao") or "")
        if "lei organica" in nome_tipo and "emenda" not in nome_tipo:
            id_tipo = tipo["id"]
            break

    url_normas = f"{url_portal}/api/norma/normajuridica/"
    motivo_sem_arquivo = None
    motivo_indeterminado = None

    if id_tipo is not None:
        time.sleep(1)
        dados = pedir_json(url_normas, params={"tipo": id_tipo})
        for norma in dados.get("results", []):
            abriu, motivo = verificar_texto_integral(url_portal, norma)
            if abriu is True:
                return "sim", f"{url_portal}/norma/{norma['id']}", formatar_norma(norma)
            if abriu is None:
                if motivo_indeterminado is None:
                    motivo_indeterminado = motivo
            elif motivo_sem_arquivo is None:
                motivo_sem_arquivo = motivo

    for termo in ("lei orgânica", "lei organica"):
        encontrou_no_termo = False
        for pagina in range(1, 16):
            time.sleep(1)
            dados = pedir_json(
                url_normas,
                params={"ementa__icontains": termo, "page": pagina},
            )
            normas = dados.get("results", [])

            if normas:
                encontrou_no_termo = True

            for norma in normas:
                ementa_limpa = " ".join(limpar_texto(norma.get("ementa") or "").split())
                if "emenda" in ementa_limpa and not eh_consolidacao(ementa_limpa):
                    continue
                if ementa_limpa.startswith(PALAVRAS_ALTERACAO) and not eh_consolidacao(ementa_limpa):
                    continue

                e_lei_organica = (
                    eh_consolidacao(ementa_limpa)
                    or ementa_limpa.startswith("lei organica")
                    or combina_expressao_principal(ementa_limpa, EXPRESSOES_LEI_ORGANICA)
                )
                if not e_lei_organica:
                    continue

                abriu, motivo = verificar_texto_integral(url_portal, norma)
                if abriu is True:
                    return "sim", f"{url_portal}/norma/{norma['id']}", formatar_norma(norma)
                if abriu is None:
                    if motivo_indeterminado is None:
                        motivo_indeterminado = motivo
                elif motivo_sem_arquivo is None:
                    motivo_sem_arquivo = motivo

            if not proxima_pagina(dados):
                break

        if encontrou_no_termo:
            break

    if motivo_indeterminado is not None:
        return "não deu para saber", "", motivo_indeterminado
    return "não", "", motivo_sem_arquivo or "nada encontrado"


def buscar_regimento_interno(url_portal, tipos):
    id_tipo = None
    id_resolucao = None
    ids_excluidos = set()

    for tipo in tipos:
        nome_tipo = limpar_texto(tipo.get("descricao") or "").strip()
        if "regimento" in nome_tipo and "emenda" not in nome_tipo:
            id_tipo = tipo["id"]
        if nome_tipo == "resolucao" or ("resolucao" in nome_tipo and "projeto" not in nome_tipo):
            id_resolucao = tipo["id"]
        if (
            nome_tipo == "decreto"
            or "executivo" in nome_tipo
            or "portaria" in nome_tipo
            or "lei ordinaria" in nome_tipo
            or "lei complementar" in nome_tipo
            or "emenda" in nome_tipo
        ):
            ids_excluidos.add(tipo["id"])

    url_normas = f"{url_portal}/api/norma/normajuridica/"
    motivo_sem_arquivo = None
    motivo_indeterminado = None

    if id_tipo is not None:
        time.sleep(1)
        dados = pedir_json(url_normas, params={"tipo": id_tipo})
        for norma in dados.get("results", []):
            abriu, motivo = verificar_texto_integral(url_portal, norma)
            if abriu is True:
                return "sim", f"{url_portal}/norma/{norma['id']}", formatar_norma(norma)
            if abriu is None:
                if motivo_indeterminado is None:
                    motivo_indeterminado = motivo
            elif motivo_sem_arquivo is None:
                motivo_sem_arquivo = motivo

    tentativas = []
    if id_resolucao is not None:
        tentativas.append(({"tipo": id_resolucao, "ementa__icontains": "regimento interno"}, 15))
    tentativas.append(({"ementa__icontains": "regimento interno"}, 10))

    for params_base, max_paginas in tentativas:
        for pagina in range(1, max_paginas + 1):
            time.sleep(1)
            params = dict(params_base)
            params["page"] = pagina

            dados = pedir_json(url_normas, params=params)
            normas = dados.get("results", [])

            for norma in normas:
                if "tipo" not in params_base and norma.get("tipo") in ids_excluidos:
                    continue

                ementa_limpa = " ".join(limpar_texto(norma.get("ementa") or "").split())

                if eh_regimento_de_outro_orgao(ementa_limpa):
                    continue

                consolidada = eh_consolidacao(ementa_limpa)
                if ementa_limpa.startswith(PALAVRAS_ALTERACAO) and not consolidada:
                    continue

                e_regimento = (
                    consolidada
                    or ementa_limpa.startswith("regimento interno")
                    or combina_expressao_principal(ementa_limpa, EXPRESSOES_REGIMENTO)
                )
                if not e_regimento:
                    continue

                abriu, motivo = verificar_texto_integral(url_portal, norma)
                if abriu is True:
                    return "sim", f"{url_portal}/norma/{norma['id']}", formatar_norma(norma)
                if abriu is None:
                    if motivo_indeterminado is None:
                        motivo_indeterminado = motivo
                elif motivo_sem_arquivo is None:
                    motivo_sem_arquivo = motivo

            if not proxima_pagina(dados):
                break

    if motivo_indeterminado is not None:
        return "não deu para saber", "", motivo_indeterminado
    return "não", "", motivo_sem_arquivo or "nada encontrado"


def carregar_status_portais(caminho_resultado):
    status = {}
    with open(caminho_resultado, mode="r", encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        for linha in leitor:
            status[linha["nome"].strip()] = linha["portal_abriu"].strip().lower()
    return status


def gerar_documentos_csv(caminho_camaras, caminho_resultado, caminho_saida):
    status_portais = carregar_status_portais(caminho_resultado)

    with open(caminho_camaras, mode="r", encoding="utf-8-sig", newline="") as arquivo:
        camaras = list(csv.DictReader(arquivo))

    colunas = [
        "nome",
        "lei_organica",
        "link_lei_organica",
        "regimento",
        "link_regimento",
        "observacao",
        "data",
    ]
    total_salvo = 0

    with open(caminho_saida, mode="w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas)
        escritor.writeheader()
        arquivo.flush()

        for camara in camaras:
            nome = camara["nome"].strip()
            portal = camara["portal"].strip().rstrip("/")
            portal_abriu = status_portais.get(nome, "não")

            if portal_abriu != "sim":
                continue

            print(f"\nConsultando {nome}...")
            lei_organica, link_lo, detalhe_lo = "não", "", ""
            regimento, link_ri, detalhe_ri = "não", "", ""
            observacoes = []

            try:
                tipos = obter_tipos_norma(portal)
            except (requests.RequestException, ValueError) as erro:
                lei_organica = "não deu para saber"
                regimento = "não deu para saber"
                observacoes.append(f"erro ao acessar API: {descrever_erro(erro)}")
                tipos = None

            if tipos is not None:
                try:
                    lei_organica, link_lo, detalhe_lo = buscar_lei_organica(portal, tipos)
                    if lei_organica in ("não", "não deu para saber"):
                        observacoes.append(f"lei orgânica: {detalhe_lo}")
                except (requests.RequestException, ValueError, KeyError) as erro:
                    lei_organica = "não deu para saber"
                    observacoes.append(f"lei orgânica: {descrever_erro(erro)}")

                try:
                    regimento, link_ri, detalhe_ri = buscar_regimento_interno(portal, tipos)
                    if regimento in ("não", "não deu para saber"):
                        observacoes.append(f"regimento: {detalhe_ri}")
                except (requests.RequestException, ValueError, KeyError) as erro:
                    regimento = "não deu para saber"
                    observacoes.append(f"regimento: {descrever_erro(erro)}")

            print(f"  Lei Orgânica: {lei_organica} | {link_lo}")
            if detalhe_lo:
                print(f"    -> {detalhe_lo}")
            print(f"  Regimento Interno: {regimento} | {link_ri}")
            if detalhe_ri:
                print(f"    -> {detalhe_ri}")
            if observacoes:
                print(f"  Observação: {'; '.join(observacoes)}")

            escritor.writerow(
                {
                    "nome": nome,
                    "lei_organica": lei_organica,
                    "link_lei_organica": link_lo,
                    "regimento": regimento,
                    "link_regimento": link_ri,
                    "observacao": "; ".join(observacoes),
                    "data": datetime.now().strftime("%d/%m/%Y"),
                }
            )
            arquivo.flush()
            total_salvo += 1

            time.sleep(1)

    print(f"\nArquivo salvo em: {caminho_saida} ({total_salvo} Câmaras).")


if __name__ == "__main__":
    gerar_documentos_csv("camaras.csv", "resultado.csv", "documentos.csv")
