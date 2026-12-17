# Verifica Câmaras (MG)

Script em Python para verificar a disponibilidade dos sites e portais de 20 Câmaras Municipais de Minas Gerais e gerar um relatório em CSV.

## Como executar

1. Instala as dependências:

   ```powershell

   python -m pip install -r requirements.txt

   ```

2. Executa a verificação:

   ```powershell

   python verifica_[camaras.py](http://camaras.py)

   ```

3. Executa os testes automatizados:

   ```powershell

   python -m pytest -v

   ```

## Ficheiros do projeto

* `camaras.csv`: lista das 20 Câmaras (nome, site e portal).

* `verifica_camaras.py`: código principal com tratamento de erros, timeout, retentativas e exportação para CSV.

* `relatorio.csv`: resultado da última verificação com códigos HTTP, erros e data/hora.

* `test_verifica_camaras.py`: testes automatizados com `pytest`.