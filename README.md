# Verifica Câmaras MG

Programa em Python que lê a lista de 20 Câmaras Municipais de Minas Gerais `camaras.csv`), testa se o site e o portal de leis de cada uma estão abrindo `resultado.csv`), nos portais que funcionam consulta os dados para ver se a Lei Orgânica e o Regimento Interno estão publicados `documentos.csv`), baixa os PDFs encontrados e confere se têm texto ou se são só imagem `pdfs.csv`).

## Arquivos do projeto

- `camaras.csv`: lista das 20 Câmaras com nome, site e endereço do portal.

- `verifica_camaras.py`: programa principal que testa os endereços e chama a busca dos documentos, o download e a leitura dos PDFs.

- `busca_documentos.py`: procura a Lei Orgânica e o Regimento Interno nos portais que abriram e gera o `documentos.csv`.

- `baixa_pdfs.py`: baixa os PDFs dos documentos encontrados no `documentos.csv` e salva na pasta `pdfs/`.

- `verifica_pdfs.py`: abre os PDFs baixados, confere se têm texto ou são só imagem e gera o `pdfs.csv`.

- `resultado.csv`: tabela com o resultado da verificação dos 20 sites e portais.

- `documentos.csv`: tabela com a situação e os links da Lei Orgânica e do Regimento Interno.

- `pdfs.csv`: tabela com o tamanho, quantidade de páginas e se cada PDF tem texto ou não.

- `requirements.txt`: lista dos pacotes que o programa usa para rodar.

- `test_verifica_camaras.py` e `test_busca_documentos.py`: testes automáticos que conferem o programa sem precisar de internet.

- `test_pdfs.py`: testes automáticos para falhas no download e PDFs que não abrem, sem precisar de internet.

## Como rodar

Instale os pacotes que o programa usa:

```powershell

pip install -r requirements.txt

```

Na pasta do projeto, rode o programa inteiro com um comando só:

```powershell

python verifica_[camaras.py](http://camaras.py)

```

Ele grava o `resultado.csv`, o `documentos.csv` e o `pdfs.csv` na mesma pasta (e salva os arquivos baixados na pasta `pdfs/`).

Para rodar os testes automáticos:

```powershell

python -m pytest

```

Para conferir o código com o ruff:

```powershell

python -m ruff check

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

### Download e leitura dos PDFs

- **Baixar sem repetir arquivos e sem salvar pela metade:** eu decidi baixar cada PDF primeiro como arquivo temporário `.part`), só renomear quando terminar e pular os que já estão na pasta `pdfs/` (que fica de fora do Git pelo `.gitignore`). Fiz isso para não ficar com arquivo quebrado se a conexão cair, não sobrecarregar os portais e não deixar o repositório pesado. O que fica de fora são versões novas de um PDF que já foi baixado antes (para baixar de novo, tem que apagar o arquivo da pasta).

- **Texto vindo de OCR:** eu decidi contar como `sim` quando o PDF escaneado já vem com camada de texto gerada por OCR e bate o mínimo de caracteres por página. Fiz isso porque o `pypdf` consegue ler esse texto normalmente, então o conteúdo já dá para pesquisar e copiar sem eu precisar rodar OCR por fora. O que fica de fora é conferir se esse OCR tem erros de leitura ou palavras trocadas (e PDFs escaneados que vêm sem essa camada continuam saindo como `não`).



- **Como saber se o PDF tem texto ou é só imagem:** eu decidi usar a biblioteca `pypdf` e marcar `sim` quando o arquivo tem média de pelo menos 50 caracteres por página e pelo menos metade das páginas tem texto; quando não chega nisso, marco `não` e anoto na observação que parece imagem escaneada. Fiz isso porque alguns PDFs escaneados têm uma linha solta ou número de página, mas não têm o texto da lei de verdade para ler ou pesquisar. O que fica de fora são PDFs escaneados que precisariam de leitura de imagem (OCR) para virar texto.

- **Quando o download falha ou o PDF não abre:** eu decidi marcar `não deu para saber`, anotar o motivo na observação e seguir para o próximo arquivo. Fiz isso para o programa não travar no meio por causa de um arquivo corrompido, protegido por senha ou fora do ar. O que fica de fora são os dados desses arquivos que deram erro, que precisam ser conferidos à mão.

## Conferência manual

Eu conferi 3 Câmaras à mão no navegador (Divinópolis, Bom Despacho e Nova Lima) e os resultados bateram com o `documentos.csv`. Também conferi à mão o PDF da Lei Orgânica de Bom Despacho e a quantidade de páginas e a leitura do texto bateram com o `pdfs.csv` e com a planilha.
