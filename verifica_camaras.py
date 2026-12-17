import requests

url = "https://www.itabirito.mg.leg.br"
resposta = requests.get(url)

print(resposta.status_code)
