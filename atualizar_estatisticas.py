
import json
import os
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path
from html import escape

# ==========================================
# CONFIGURAÇÕES
# ==========================================

ORGANIZACAO = "Script-do-Saber"
TOKEN = os.getenv("GITHUB_TOKEN")

ARQUIVO_SAIDA = Path("assets/top-languages.svg")

MAX_LINGUAGENS = 8

CORES = {
    "Python": "#3572A5",
    "JavaScript": "#f1e05a",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "TypeScript": "#3178c6",
    "Java": "#b07219",
    "C#": "#178600",
    "C++": "#f34b7d",
    "C": "#555555",
    "Lua": "#000080",
    "PHP": "#4F5D95",
    "Shell": "#89e051",
    "Dart": "#00B4AB",
    "Go": "#00ADD8",
    "Ruby": "#701516",
    "Rust": "#dea584",
    "Kotlin": "#A97BFF",
    "Swift": "#F05138",
    "Jupyter Notebook": "#DA5B0B",
}

COR_PADRAO = "#8b949e"


# ==========================================
# CONSULTAR API DO GITHUB
# ==========================================

def consultar_api(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Script-do-Saber-Statistics",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"

    request = urllib.request.Request(url, headers=headers)

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as erro:
        detalhe = erro.read().decode("utf-8", errors="replace")

        print(f"\nERRO HTTP {erro.code}")
        print(f"URL: {url}")
        print(f"Resposta do GitHub: {detalhe}")

        raise

    except urllib.error.URLError as erro:
        print(f"Erro de conexão com o GitHub: {erro}")
        raise


# ==========================================
# BUSCAR REPOSITÓRIOS PÚBLICOS
# ==========================================

def buscar_repositorios():
    repositorios = []
    pagina = 1

    while True:
        url = (
            f"https://api.github.com/orgs/{ORGANIZACAO}/repos"
            f"?type=public&per_page=100&page={pagina}"
        )

        print(f"Buscando repositórios: página {pagina}")

        dados = consultar_api(url)

        if not dados:
            break

        repositorios.extend(dados)

        if len(dados) < 100:
            break

        pagina += 1

    print(f"\nTotal de repositórios encontrados: {len(repositorios)}")

    return repositorios


# ==========================================
# SOMAR LINGUAGENS
# ==========================================

def buscar_linguagens(repositorios):
    totais = defaultdict(int)

    for repositorio in repositorios:
        nome = repositorio.get("name", "Desconhecido")

        # Ignora repositórios arquivados e forks
        if repositorio.get("archived") or repositorio.get("fork"):
            print(f"Ignorando: {nome}")
            continue

        url = repositorio.get("languages_url")

        if not url:
            continue

        try:
            linguagens = consultar_api(url)

            for linguagem, bytes_codigo in linguagens.items():
                totais[linguagem] += bytes_codigo

            print(f"Analisado: {nome}")

        except Exception as erro:
            print(f"Não foi possível analisar {nome}: {erro}")

    return totais


# ==========================================
# GERAR CARTÃO SVG
# ==========================================

def gerar_svg(totais):
    linguagens = sorted(
        totais.items(),
        key=lambda item: item[1],
        reverse=True
    )[:MAX_LINGUAGENS]

    largura = 495
    altura = 205

    total_bytes = sum(valor for _, valor in linguagens)

    if total_bytes == 0:
        return f"""<svg xmlns="http://www.w3.org/2000/svg"
        width="{largura}" height="{altura}" viewBox="0 0 {largura} {altura}">
        <rect width="100%" height="100%" rx="12" fill="#1a1b27"/>
        <text x="25" y="45" fill="#70a5fd" font-size="18"
        font-family="Arial" font-weight="bold">Linguagens do Script do Saber</text>
        <text x="25" y="100" fill="#a9b1d6" font-size="13"
        font-family="Arial">Nenhuma linguagem encontrada.</text>
        </svg>"""

    partes = []
    x = 25
    y = 65
    barra_largura = 445
    barra_altura = 12

    partes.append(f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         width="{largura}"
         height="{altura}"
         viewBox="0 0 {largura} {altura}">

    <rect width="100%" height="100%" rx="12" fill="#1a1b27"/>

    <text x="25" y="32"
          fill="#70a5fd"
          font-size="18"
          font-weight="bold"
          font-family="Arial">
        Linguagens do Script do Saber
    </text>

    <text x="25" y="50"
          fill="#a9b1d6"
          font-size="10"
          font-family="Arial">
        Repositórios públicos • GitHub
    </text>
    """)

    # Barra proporcional
    posicao = 0

    for linguagem, quantidade in linguagens:
        proporcao = quantidade / total_bytes
        largura_item = barra_largura * proporcao
        cor = CORES.get(linguagem, COR_PADRAO)

        partes.append(
            f'<rect x="{25 + posicao:.2f}" y="{y}" '
            f'width="{largura_item:.2f}" height="{barra_altura}" '
            f'fill="{cor}"/>'
        )

        posicao += largura_item

    # Legenda
    coluna = 0
    linha = 0

    for linguagem, quantidade in linguagens:
        cor = CORES.get(linguagem, COR_PADRAO)
        porcentagem = quantidade / total_bytes * 100

        lx = 25 + coluna * 225
        ly = 112 + linha * 24

        partes.append(f"""
        <circle cx="{lx + 5}" cy="{ly - 4}"
                r="5" fill="{cor}"/>

        <text x="{lx + 17}" y="{ly}"
              fill="#c0caf5"
              font-size="12"
              font-family="Arial">
            {escape(linguagem)}
        </text>

        <text x="{lx + 205}" y="{ly}"
              fill="#a9b1d6"
              font-size="11"
              text-anchor="end"
              font-family="Arial">
            {porcentagem:.1f}%
        </text>
        """)

        coluna += 1

        if coluna >= 2:
            coluna = 0
            linha += 1

    partes.append("</svg>")

    return "\n".join(partes)


# ==========================================
# EXECUÇÃO PRINCIPAL
# ==========================================

def main():
    print("=" * 50)
    print("SCRIPT DO SABER - ESTATÍSTICAS DO GITHUB")
    print("=" * 50)

    repositorios = buscar_repositorios()

    if not repositorios:
        raise RuntimeError(
            "Nenhum repositório encontrado. "
            "Verifique o nome e o tipo da conta GitHub."
        )

    totais = buscar_linguagens(repositorios)

    ARQUIVO_SAIDA.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    svg = gerar_svg(totais)

    ARQUIVO_SAIDA.write_text(
        svg,
        encoding="utf-8"
    )

    print("\nCartão gerado com sucesso!")
    print(f"Arquivo: {ARQUIVO_SAIDA}")

    for linguagem, quantidade in sorted(
        totais.items(),
        key=lambda item: item[1],
        reverse=True
    ):
        print(f"{linguagem}: {quantidade:,} bytes")


if __name__ == "__main__":
    main()
