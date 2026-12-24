import os

from dotenv import load_dotenv

VARIAVEIS_OBRIGATORIAS = (
    "CAMINHO_DO_BANCO",
    "CAMINHO_DO_TESSERACT",
    "CHAVE_DE_TREINO",
)


def carregar_configuracao(caminho_env=None):
    """Lê as variáveis obrigatórias do .env e para se alguma faltar."""
    if caminho_env is not None:
        load_dotenv(dotenv_path=caminho_env, override=True)
    else:
        load_dotenv()

    config = {}
    for nome in VARIAVEIS_OBRIGATORIAS:
        valor = os.getenv(nome, "").strip()
        if not valor:
            raise ValueError(
                f"Variável obrigatória ausente ou vazia no .env: {nome}"
            )
        config[nome] = valor

    return config


if __name__ == "__main__":
    configuracao = carregar_configuracao()
    print("Configuração carregada com sucesso:")
    print(f"CAMINHO_DO_BANCO = {configuracao['CAMINHO_DO_BANCO']}")
    print(f"CAMINHO_DO_TESSERACT = {configuracao['CAMINHO_DO_TESSERACT']}")
    print("CHAVE_DE_TREINO = [carregada]")
