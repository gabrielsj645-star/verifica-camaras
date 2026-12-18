# # Verifica Câmaras (MG)

Script em Python para verificar a disponibilidade dos sites oficiais e portais legislativos (SAPL) de 20 Câmaras Municipais de Minas Gerais e exportar o resultado em CSV.

## Como executar

1. Instale as dependências:

   ```powershell

   python -m pip install -r requirements.txt

   ```

2. Execute a verificação das 20 Câmaras:

   ```powershell

   python verifica_[camaras.py](http://camaras.py)

   ```

3. Execute os testes automatizados:

   ```powershell

   python -m pytest -v

   ```

## Arquivos do projeto

* `camaras.csv`: lista das 20 Câmaras Municipais (nome, site e portal).

* `verifica_camaras.py`: script principal com tratamento de erros, timeout, retentativas, cabeçalho `User-Agent` e exportação para CSV.

* `relatorio.csv`: resultado da última execução com status HTTP, tipo de erro e data/hora.

 **`test_verifica_camaras.py`*: 5 testes automatizados com* `pytest` *usando* mocks* `unittest.mock`).

## Decisões técnicas

* **Timeout de 10 segundos `timeout=10`):** evita que servidores lentos ou sem resposta travem a execução indefinidamente.

* **Retentativas com pausa `tentativas=2` e `time.sleep(1)`):** reduz falhas causadas por oscilações rápidas de rede antes de registrar o endereço como indisponível.

* **Tratamento específico de exceções:** separa `Timeout`, `SSLError`, `ConnectionError` e outros erros do `requests`, garantindo que uma URL fora do ar não interrompa a verificação das demais Câmaras.

* **Cabeçalho `User-Agent`:** simula um navegador comum para evitar bloqueios simples contra scripts. Na prática, essa mudança destravou o site da Câmara de Ibirité (que passou de `HTTP 406` para `HTTP 200`).

* **Testes isolados com *mocks*:** os testes automatizados simulam as respostas HTTP e pulam o `time.sleep`, garantindo execução rápida e independente da internet.

## Conferência manual no navegador (amostra de 5 Câmaras)

Para validar a confiabilidade do script, 5 Câmaras foram conferidas manualmente no navegador:

| Câmara | Site (script) | Site (navegador) | Portal (script) | Portal (navegador) |

| :--- | :--- | :--- | :--- | :--- |

| Betim | Respondeu | Abriu | `ERRO DE CONEXAO` | Não abriu |

| Ibirité | `HTTP 200` | Abriu | `ERRO DE CONEXAO` | Não abriu |

| Ouro Preto | `HTTP 200` | Abriu | `ERRO DE CONEXAO` | Abriu |

| Ribeirão das Neves | `HTTP 403` | Abriu | `ERRO DE CONEXAO` | Não abriu |

| Santa Luzia | `HTTP 200` | Abriu | `ERRO DE CONEXAO` | Abriu |

### Limitações observadas na validação

* **Bloqueio anti-bot** `HTTP 403`): o site de Ribeirão das Neves abre normalmente no navegador, indicando proteção WAF/anti-robô que bloqueia clientes HTTP simples como o `requests`.

* **Falsos negativos em portais** `ERRO DE CONEXAO`): os portais de Ouro Preto e Santa Luzia falharam no script, mas abriram no navegador — possível efeito de bloqueio de firewall contra scripts, redirecionamento/fallback entre HTTPS e HTTP feito automaticamente pelo navegador ou instabilidade momentânea.

* **Melhorias futuras:** registrar a mensagem detalhada da exceção nos logs para diagnosticar a causa exata dos erros de conexão e avaliar ferramentas de navegação automatizada (como Playwright) para endereços protegidos por WAF.