# Verifica Câmaras MG

Programa em Python que lê a lista de 20 Câmaras Municipais de Minas Gerais (`camaras.csv`), testa se o site e o portal de leis de cada uma estão abrindo (`resultado.csv`) e, nos portais que funcionam, consulta os dados para ver se a Lei Orgânica e o Regimento Interno estão publicados (`documentos.csv`).

## Arquivos do projeto

- `camaras.csv`: lista das 20 Câmaras com nome, site e endereço do portal.
- `verifica_camaras.py`: programa principal que testa os endereços e chama a busca dos documentos.
- `busca_documentos.py`: procura a Lei Orgânica e o Regimento Interno nos portais que abriram e gera o `documentos.csv`.
- `resultado.csv`: tabela com o resultado da verificação dos 20 sites e portais.
- `documentos.csv`: tabela com a situação e os links da Lei Orgânica e do Regimento Interno.
- `test_verifica_camaras.py` e `test_busca_documentos.py`: testes automáticos que conferem o programa sem precisar de internet.

## Como rodar

Instale os pacotes que o programa usa:

```powershell
pip install requests pytest
```

Na pasta do projeto, rode o programa inteiro com um comando só:

```powershell
python verifica_camaras.py
```

Ele grava o `resultado.csv` e o `documentos.csv` na mesma pasta.

Para rodar os testes automáticos:

```powershell
python -m pytest
```

## Decisões que eu tomei

### Verificação dos sites e portais

- **Só contei como aberto quando a página responde com código 200:** eu decidi marcar `sim` apenas quando o site devolve o código 200 (que quer dizer que a página abriu normalmente), porque outros códigos, como 403, 404 ou 500, indicam bloqueio, endereço que não existe ou erro no servidor. O que fica de fora são sites que bloqueiam acesso automático, como Ribeirão das Neves (403).
- **Anoto o motivo da falha e sigo para a próxima Câmara:** eu decidi esperar até 10 segundos por tentativa, pausar 1 segundo entre uma consulta e outra e tentar uma segunda vez só em falhas que podem ser passageiras (demora demais, queda de conexão ou erro momentâneo do servidor), sem repetir quando o site bloqueia ou o endereço não existe. Fiz isso para o programa não travar em um site só nem sobrecarregar os portais. O que fica de fora são sites lentos que demoram mais de 10 segundos para responder.
- **Fiz o programa se apresentar como um navegador comum:** eu decidi enviar uma identificação de navegador nas consultas porque alguns sites bloqueiam programas automáticos logo de cara (isso fez o site de Ibirité abrir normalmente). O que fica de fora são sites com bloqueio mais forte, como Ribeirão das Neves (403).

### Busca da Lei Orgânica e do Regimento Interno

- **Quando o arquivo do texto retorna 404:** eu decidi marcar como `não` (em vez de `não deu para saber`) quando o documento tem link de arquivo no portal, mas o endereço retorna erro HTTP 404. Fiz isso porque o 404 indica que o arquivo não existe mais ou o link está quebrado no próprio portal — ou seja, o texto não está disponível para leitura, diferente de uma falha temporária de rede ou de servidor. O que fica de fora são eventuais casos em que o portal retorne 404 por um erro momentâneo de configuração.



- **O que conta como publicado:** eu decidi só marcar `sim` quando o documento tem um arquivo anexado no portal e esse arquivo abre de verdade. Fiz isso porque não adianta o título da lei aparecer cadastrado se ninguém consegue abrir o texto para ler. O que fica de fora são documentos cadastrados sem arquivo anexado ou com o arquivo fora do ar.
- **Quando a busca traz vários documentos ou nenhum:** eu decidi procurar primeiro pela categoria exata da norma (pulando emendas), porque assim o programa acha o texto completo da lei em vez de pegar uma alteração pequena e solta. Se não achar nada ou o arquivo não abrir, ele procura pelo título e pela descrição do documento (dando preferência a Resoluções no Regimento Interno e ignorando textos que só citam a lei ou falam de outros órgãos), porque algumas Câmaras cadastram a Lei Orgânica ou o Regimento em categorias diferentes. Se aparecer mais de uma versão que abre, eu fico com a primeira; se não encontrar nada, marco `não` com o motivo na observação (e `não deu para saber` se o portal falhar no meio). O que fica de fora são documentos cadastrados com nomes diferentes ou sem essas palavras na descrição.

## Conferência manual

Eu conferi 3 Câmaras à mão no navegador (Divinópolis, Bom Despacho e Nova Lima) e os resultados bateram com o `documentos.csv`.
