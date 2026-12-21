# # Verifica Câmaras MG

Programa em Python que lê a lista de 20 Câmaras Municipais de Minas Gerais `camaras.csv`), verifica se o site e o portal SAPL de cada uma abrem `resultado.csv`) e, nos portais que abriram, consulta a API do SAPL para checar se a Lei Orgânica e o Regimento Interno estão publicados `documentos.csv`).

## Arquivos do projeto

- `camaras.csv`: lista das 20 Câmaras com nome, site e portal.




- `verifica_camaras.py`: programa principal que testa os endereços e chama a busca de documentos.

- `busca_documentos.py`: consulta a API do SAPL nos portais abertos e gera o `documentos.csv`.


- `resultado.csv`: resultado da verificação dos 20 sites e portais.

- `documentos.csv`: resultado da busca da Lei Orgânica e do Regimento Interno nos portais abertos.



- `test_verifica_camaras.py` e `test_busca_documentos.py`: 20 testes automatizados que rodam sem internet.

## Como rodar


Instale as dependências:

```powershell

pip install requests pytest

```

Na pasta do projeto, rode o programa inteiro com um comando só:

```powershell

python verifica_[camaras.py](http://camaras.py)

```

Ele grava o `resultado.csv` e o `documentos.csv` na mesma pasta.

Para rodar os testes:

```powershell








python -m pytest

```

## Decisões que eu tomei



### Verificação dos sites e portais

- **Contei como aberto só o código HTTP 200:** eu decidi marcar `sim` apenas quando o servidor devolve 200, porque códigos como 403, 404 ou 500 indicam bloqueio ou erro, e não a página funcionando. O que fica de fora são sites que bloqueiam acesso por script, como Ribeirão das Neves (403).



- **Anoto o motivo e sigo para a próxima Câmara:** eu decidi esperar até 10 segundos por pedido, pausar 1 segundo entre pedidos e tentar uma segunda vez só em falhas que podem ser momentâneas (timeout, erro de conexão, SSL ou 5xx), sem repetir em 403, 404 ou erro de DNS. Quando falha, eu gravo o motivo no CSV e o programa continua. O que fica de fora são sites lentos que demorem mais de 10 segundos para responder.

- **Enviei cabeçalho de navegador `User-Agent`):** eu decidi simular um navegador comum nas requisições porque alguns sites bloqueiam o identificador padrão do `requests` (isso fez o site de Ibirité abrir normalmente). O que fica de fora são sites com bloqueio mais forte, como Ribeirão das Neves (403).



### Busca da Lei Orgânica e do Regimento Interno

- **O que conta como publicado:** eu decidi só marcar `sim` quando a norma tem arquivo no campo `texto_integral` e esse arquivo abre com código 200. Fiz isso porque só existir o cadastro no portal não adianta se a pessoa não conseguir abrir o texto para ler. O que fica de fora são normas cadastradas sem arquivo anexado ou com o arquivo fora do ar.

- **Quando a busca traz várias normas ou nenhuma:** eu decidi buscar primeiro pelo tipo da norma (pulando emendas). Se vier vazio ou sem arquivo abrindo, o programa faz uma busca pela ementa (priorizando Resoluções no Regimento Interno), filtrando alterações pontuais, citações no meio da frase e regimentos de outros órgãos, mas aceitando consolidações completas. Se aparecer mais de uma versão válida, eu fico com a primeira que abre; se não encontrar nada, marco `não` com o motivo em `observacao` (e `não deu para saber` se a API falhar no meio). O que fica de fora são documentos cadastrados com outro nome ou sem essas expressões na ementa.

## Conferência manual

Eu conferi 3 Câmaras à mão no navegador (Divinópolis, Bom Despacho e Nova Lima) e os resultados bateram com o `documentos.csv`.
