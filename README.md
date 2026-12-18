#Verifica Câmaras MG

Programa em Python que testa o site e o portal de leis de 20 Câmaras Municipais de Minas Gerais. Ele lê o camaras.csv, tenta abrir os dois endereços de cada Câmara e grava o resultado.csv com o que aconteceu.

A tabela serve para a pessoa saber, antes de buscar uma lei, quais portais estão no ar. 

#Como rodar o código:

No terminal, dentro da pasta do projeto:

```powershell
python -m pip install -r requirements.txt
python verifica_camaras.py
python -m pytest -v
```

A rodada espera até 10 segundos por endereço e, quando a conexão falha, tenta mais uma vez.

#Arquivos

*camaras.csv: as 20 Câmaras, com as colunas nome, site e portal.São 21 linhas contando o cabeçalho.

*verifica_camaras.py: lê a lista, testa cada endereço e grava o resultado. Uma Câmara fora do ar não interrompe as outras.

*resultado.csv: colunas nome, site_abriu, portal_abriu, motivo_da_falha e data. Aberto fica sim. Falha fica não, com o motivo. Se os dois abrirem, o motivo fica vazio.

*test_verifica_camaras.py: testa a função que abre um endereço, sem percorrer a lista inteira e sem usar a internet.

*requeirements.txt: as bibliotecas requests e pytest.

#Decisão 1: o que conta como funcionando

Contei como aberto só o código HTTP 200.

O 200 é a resposta de página encontrada. O 404 é página que não existe. O 403 é o servidor recusando o pedido. Nos dois últimos o escritório não leria o conteúdo por aquele endereço, então os dois entram como não, com o código no motivo.

O que essa escolha deixa de fora: o programa não lê o HTML para ver se o nome da Câmara aparece na página. Um 200 com página em branco ainda conta como sim. O requests segue o redirecionamento sozinho, então eu olho o código final, não um 301 ou 302 do meio do caminho.

#Decisão 2: o que fazer quando o endereço falha

Anoto o motivo e sigo para a próxima Câmara. Não experimento outro endereço da mesma Câmara.

A lista do CSV é a lista que o escritório usa. Se o programa trocasse o link, a tabela esconderia que o endereço cadastrado falhou.

O que essa escolha deixa de fora: a Câmara pode publicar as leis em outro portal. Esse outro endereço não entra no resultado.
