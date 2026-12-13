
import os
import json
import urllib.request
from collections import defaultdict
from pathlib import Path

ORGANIZACAO = "Script-do-Saber"
TOKEN = os.getenv("GITHUB_TOKEN")

ASSETS = Path("assets")
ASSETS.mkdir(exist_ok=True)

def consultar_api(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Script-do-Saber-Statistics"
    }

    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"

    request = urllib.request.Request(url, headers=headers)

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))

def buscar_repositorios():
    repositorios = []
    pagina = 1

    while True:
        url = (
            f"https://api.github.com/orgs/{ORGANIZACAO}"
            f"/repos?type=public&per_page=100&page={pagina}"
        )

        dados = consultar_api(url)

        if not dados:
            break

        repositorios.extend(dados)
        pagina += 1

    return repositorios

def calcular_linguagens(repositorios):
    linguagens = defaultdict(int)

    for repo in repositorios:
        try:
            dados = consultar_api(repo["languages_url"])

            for linguagem, quantidade in dados.items():
                linguagens[linguagem] += quantidade

            print(f"OK: {repo['name']}")

        except Exception as erro:
            print(f"Erro em {repo['name']}: {erro}")

    return linguagens

def gerar_svg(linguagens):
    total = sum(linguagens.values())

    if total == 0:
        raise RuntimeError("Nenhuma linguagem encontrada.")

    principais = sorted(
        linguagens.items(),
        key=lambda item: item[1],
        reverse=True
    )[:8]

    largura = 495
    altura = 190

    cores = [
        "#7aa2f7",
        "#bb9af7",
        "#7dcfff",
        "#9ece6a",
        "#e0af68",
        "#f7768e",
        "#73daca",
        "#c0caf5"
    ]

    barras = ""
    y = 68

    for i, (nome, valor) in enumerate(principais):
        percentual = valor / total * 100
        cor = cores[i % len(cores)]

        barras += f"""
        <text x="25" y="{y}" fill="#c0caf5"
              font-size="12">{nome}</text>

        <rect x="145" y="{y - 12}" width="220" height="10"
              rx="5" fill="#292e42"/>

        <rect x="145" y="{y - 12}"
              width="{220 * percentual / 100:.2f}"
              height="10" rx="5" fill="{cor}"/>

        <text x="455" y="{y}" fill="#c0caf5"
              font-size="12" text-anchor="end">
              {percentual:.1f}%
        </text>
        """

        y += 18

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg"
    width="{largura}" height="{altura}" viewBox="0 0 {largura} {altura}">
    <rect width="100%" height="100%" rx="10" fill="#1a1b27"
          stroke="#414868"/>

    <text x="25" y="30" fill="#c0caf5"
          font-size="16" font-weight="bold">
          Top Languages - Script do Saber
    </text>

    {barras}

    <text x="25" y="176" fill="#565f89" font-size="10">
        Dados agregados dos repositórios públicos
    </text>
    </svg>"""

    (ASSETS / "top-languages.svg").write_text(
        svg, encoding="utf-8"
    )

def main():
    print("Buscando repositórios...")

    repositorios = buscar_repositorios()

    print(f"Repositórios encontrados: {len(repositorios)}")

    linguagens = calcular_linguagens(repositorios)

    gerar_svg(linguagens)

    print("Cartão SVG atualizado com sucesso!")

if __name__ == "__main__":
    main()
