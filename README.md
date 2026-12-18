# Verifica Câmaras MG

Script em Python que verifica se o site oficial e o portal (SAPL/transparência) de 20 Câmaras Municipais de Minas Gerais estão no ar e salva o resultado em uma planilha CSV.

## Arquivos do projeto

- `camaras.csv`: lista das 20 Câmaras com nome, endereço do site e endereço do portal.

- `verifica_camaras.py`: programa principal que faz as requisições, trata os erros e gera o arquivo de saída.

- `resultado.csv`: resultado da última execução, com data/hora, status de cada endereço e o motivo das falhas.

- `test_verifica_camaras.py`: testes automatizados que validam a lógica do programa.

## Como executar

1. Instale as dependências (se ainda não tiver):

   ```powershell

   pip install requests pytest

   ```

2. No PowerShell, dentro da pasta do projeto, execute:

   ```powershell

   python verifica_[camaras.py](http://camaras.py)

   ```

3. Ao final, o programa salva os resultados atualizados em `resultado.csv`.

## Como rodar os testes

No PowerShell, dentro da pasta do projeto, execute:

```powershell

python -m pytest

```

Os **10 testes automatizados** usam simulações `unittest.mock`) para validar se o programa trata corretamente respostas `200`, `403`, `404`, `500`, tempo limite, erro de SSL, erro de conexão, erro de DNS e a geração do arquivo `resultado.csv`, sem depender de acesso real à internet.

## Como o programa classifica os resultados

- *`sim`**: o endereço respondeu com código HTTP `200`.

- *`não` — `endereço não existe (erro de DNS)`**: o domínio não foi encontrado; o programa não repete o pedido.

- *`não` — `erro de conexão`**: o endereço existe, mas a conexão foi recusada ou interrompida (faz segunda tentativa após 1 segundo).

- *`não` — `o servidor não respondeu no tempo limite`**: passou de 10 segundos sem resposta (faz segunda tentativa após 1 segundo).

- *`não` — `erro de certificado SSL`**: problema no certificado HTTPS do site (faz segunda tentativa após 1 segundo).

- *`não` — `o servidor recusou o pedido (403)`**: acesso bloqueado pelo servidor (sem segunda tentativa).

- *`não` — `a página não existe (404)`**: página não encontrada (sem segunda tentativa).

- *`não` — `erro interno no servidor (500)`** (ou outro código `5xx`): instabilidade no servidor (faz segunda tentativa após 1 segundo).

## Decisões tomadas

### Decisão 1: Limite de tempo (timeout) de 10 segundos por requisição

- **Escolha:** Definir um tempo limite de 10 segundos `timeout=10`) para cada tentativa de acesso a um site ou portal.

- **Motivo:** Evitar que o script fique travado esperando indefinidamente por um servidor fora do ar ou muito lento, garantindo que a verificação das 20 Câmaras termine em tempo previsível, mas dando margem suficiente para sites públicos mais lentos carregarem.

- **O que fica de fora:** Se algum site estiver funcionando normalmente, mas demorar mais de 10 segundos para responder, ele será registrado como falha de tempo limite.

### Decisão 2: Segunda tentativa com pausa de 1 segundo em falhas temporárias e pausa entre Câmaras

- **Escolha:** Fazer até 2 tentativas (com pausa de 1 segundo entre elas) quando ocorrem falhas de rede que podem ser momentâneas (tempo limite, erro de conexão ou erro de SSL), além de esperar 1 segundo entre uma Câmara e outra. Em erros definitivos — como página inexistente `404`) ou endereço que não existe (erro de DNS) — o programa não repete o pedido.

- **Motivo:** Reduzir falsos negativos causados por oscilações rápidas de rede, sem desperdiçar tempo tentando de novo endereços que não existem e sem sobrecarregar os servidores públicos com requisições seguidas.

- **O que fica de fora:** Instabilidades que durem mais de alguns segundos ainda serão registradas como falha, e o tempo total de execução aumenta um pouco por causa das pausas.

### Decisão 3: Enviar cabeçalho User-Agent simulando o navegador Chrome

- **Escolha:** Configurar as requisições HTTP com o cabeçalho `User-Agent` de um navegador Chrome comum, em vez de usar o identificador padrão da biblioteca `requests`.

- **Motivo:** Alguns sites bloqueiam automaticamente acessos feitos por scripts em Python. Na prática, essa mudança fez o site da Câmara de Ibirité deixar de recusar o pedido e passar a abrir normalmente `200`), assim como acontece no navegador.

- **O que fica de fora:** Essa solução vence apenas filtros simples. Sites com proteção anti-bot mais forte (como o de Ribeirão das Neves, que continuou retornando `403`) seguem bloqueando o script, e o programa deixa de se identificar explicitamente como um robô para o servidor.

### Decisão 4: Política de segunda tentativa para códigos HTTP 403 e 500

- **Escolha:** Fazer uma segunda tentativa (após 1 segundo de pausa) quando o servidor responder com erro `500` ou qualquer código da família `5xx`, mas não repetir o pedido quando a resposta for `403`.

- **Motivo:** Erros `5005xx` costumam indicar uma instabilidade ou sobrecarga momentânea no servidor, então uma segunda tentativa pode recuperar o acesso. Já o `403` significa que o servidor recebeu o pedido e bloqueou de propósito — tentar de novo 1 segundo depois só desperdiça tempo sem mudar a regra de bloqueio.

- **O que fica de fora:** Se uma instabilidade `5xx` durar mais de 1 segundo, a segunda tentativa ainda vai registrar falha. E se um `403` for causado por um limite temporário que só libera depois de vários minutos, o script também não aguarda para tentar de novo.
