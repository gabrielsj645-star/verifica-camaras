```
# Verifica Câmaras MG

Programa em Python que lê a lista de 20 Câmaras Municipais de Minas Gerais(`camaras.csv`), testa se o site e o portal de leis de cada uma estão abrindo (`resultado.csv`), nos portais que funcionam consulta os dados para ver se a Lei Orgânica e o Regimento Interno estão publicados (`documentos.csv`), baixa os PDFs encontrados, confere se têm texto ou se são só imagem (`pdfs.csv`) e carrega tudo num banco SQLite (`dados/camaras.db`).

## Arquivos do projeto

- `camaras.csv`: lista das 20 Câmaras com nome, site e endereço do portal.
- `verifica_camaras.py`: programa principal que testa os endereços e chama a busca dos documentos, o download e a leitura dos PDFs.
- `busca_documentos.py`: procura a Lei Orgânica e o Regimento Interno nos portais que abriram e gera o `documentos.csv`.
- `baixa_pdfs.py`: baixa os PDFs dos documentos encontrados no `documentos.csv` e salva na pasta `pdfs/`.
- `verifica_pdfs.py`: abre os PDFs baixados, confere se têm texto ou são só imagem e gera o `pdfs.csv`.
- `banco.py`: cria as tabelas no SQLite (`camaras`, `documentos`, `paginas`), ativa chave estrangeira e cuida da conexão.
- `carga.py`: carrega os CSVs e o texto das páginas em `dados/camaras.db` usando transação por Câmara.
- `ocr.py`: extrai texto via OCR de páginas que vieram sem texto no PDF.
- `consultas.sql`: as 5 consultas SQL de conferência do banco.
- `busca_dados_pessoais.py`: percorre a tabela `paginas` procurando CPF, e-mail e telefone antes de colar trecho em IA.
- `resultado.csv`: tabela com o resultado da verificação dos 20 sites e portais.
- `documentos.csv`: tabela com a situação e os links da Lei Orgânica e do Regimento Interno.
- `pdfs.csv`: tabela com o tamanho, quantidade de páginas e se cada PDF tem texto ou não.
- `requirements.txt`: lista dos pacotes que o programa usa para rodar.
- `test_verifica_camaras.py` e `test_busca_documentos.py`: testes automáticos que conferem o programa sem precisar de internet.
- `test_pdfs.py`: testes automáticos para falhas no download e PDFs que não abrem, sem precisar de internet.
- `test_carga.py`: testes automáticos da carga, restrições do banco e transações.

## Como rodar

Instale os pacotes que o programa usa:

```powershell
pip install -r requirements.txt

```

Na pasta do projeto, rode o programa inteiro com um comando só:

```
python verifica_camaras.py

```

Ele grava o `resultado.csv`, o `documentos.csv` e o `pdfs.csv` na mesma pasta (e salva os arquivos baixados na pasta `pdfs/`).

Para carregar no banco SQLite:

```
python carga.py

```

Para rodar a busca de dados pessoais antes de colar em IA:

```
python -X utf8 busca_dados_pessoais.py

```

Para rodar as consultas do `consultas.sql`:

```
python -c "import sqlite3, pathlib; c = sqlite3.connect('dados/camaras.db'); sql = pathlib.Path('consultas.sql').read_text(encoding='utf-8'); c.executescript(sql)"

```

Para rodar os testes automáticos:

```
python -m pytest

```

Para conferir o código com o ruff:

```
python -m ruff check --no-cache .

```

## Decisões que eu tomei

### Verificação dos sites e portais

- **Só contei como aberto quando a página responde com código 200:** eu decidi marcar `sim` apenas quando o site devolve o código 200 (que quer dizer que a página abriu normalmente), porque outros códigos, como 403, 404 ou 500, indicam bloqueio, endereço que não existe ou erro no servidor. O que fica de fora são sites que bloqueiam acesso automático, como Ribeirão das Neves (403).
- **Anoto o motivo da falha e sigo para a próxima Câmara:** eu decidi esperar até 10 segundos por tentativa, pausar 1 segundo entre uma consulta e outra e tentar uma segunda vez só em falhas que podem ser passageiras (demora demais, queda de conexão ou erro momentâneo do servidor), sem repetir quando o site bloqueia ou o endereço não existe. Fiz isso para o programa não travar em um site só nem sobrecarregar os portais. O que fica de fora são sites lentos que demoram mais de 10 segundos para responder.
- **Fiz o programa se apresentar como um navegador comum:** eu decidi enviar uma identificação de navegador nas consultas porque alguns sites bloqueiam programas automáticos logo de cara (isso fez o site de Ibirité abrir normalmente). O que fica de fora são sites com bloqueio mais forte, como Ribeirão das Neves (403).

### Busca da Lei Orgânica e do Regimento Interno

- **Quando o arquivo do texto retorna 404:** eu decidi marcar como `não` (em vez de `não deu para saber`) quando o documento tem link de arquivo no portal, mas o endereço retorna 404, anotar o motivo na observação e seguir para o próximo arquivo. Fiz isso para o programa não travar no meio por causa de um arquivo corrompido, protegido por senha ou fora do ar. O que fica de fora são os dados desses arquivos que deram erro, que precisam ser conferidos à mão.
- **Quando o download falha ou o PDF não abre:** eu decidi marcar `não deu para saber`, anotar o motivo na observação e seguir para o próximo arquivo. Fiz isso para o programa não travar no meio por causa de um arquivo corrompido, protegido por senha ou fora do ar. O que fica de fora são os dados desses arquivos que deram erro, que precisam ser conferidos à mão.

### Banco, carga e privacidade

- **Travei chave estrangeira e documento repetido no banco:** eu decidi ativar `FOREIGN KEY` e colocar restrição de unicidade em `(camara_id, tipo)` na tabela `documentos` para o SQLite não aceitar documento de Câmara inexistente nem duplicar arquivo. O que fica de fora é inserção manual fora do padrão, que o banco bloqueia direto.
- **Fiz a carga em transação por Câmara:** eu decidi dar `commit` ou `rollback` separadamente para cada Câmara para não deixar metade de um município salvo se der erro no meio. O que fica de fora em caso de falha é só aquela Câmara específica, que pode ser rodada de novo depois.
- **Rodo busca de dados pessoais antes de colar em IA:** eu decidi rodar o `busca_dados_pessoais.py` na tabela `paginas` antes de mandar trecho para IA para evitar vazar CPF, e-mail ou telefone privado. O que fica de fora da revisão automática são casos que fogem do padrão de regex, então ainda vale bater o olho.

## Conferência manual

Eu conferi 3 Câmaras à mão no navegador (Divinópolis, Bom Despacho e Nova Lima) e os resultados bateram com o `documentos.csv`. Também conferi à mão o PDF da Lei Orgânica de Bom Despacho e a quantidade de páginas e a leitura do texto bateram com o `pdfs.csv` e com a planilha. Além disso, testei no DB Browser inserir Câmara `999` (`FOREIGN KEY constraint failed`) e documento repetido (`UNIQUE constraint failed: documentos.camara_id, documentos.tipo`), e o banco barrou os dois.
