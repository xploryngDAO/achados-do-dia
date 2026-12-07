# -*- coding: utf-8 -*-
"""S4, S6 e S7 do Achados do Dia: imagem de compartilhamento, canonical da galeria e ?q=.

Rodar de novo nao duplica nada: a imagem e regerada igual, o canonical so entra se
faltar e o trecho de busca so entra uma vez (marcador).

Uso: python ajustes_seo2.py
"""
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
HOST = "https://xploryngdao.github.io/achados-do-dia/"
OG = os.path.join(BASE, "assets", "lavanda", "og-default.png")

# Cores dos tokens Lavanda (assets/lavanda/tokens.css), sem valor paralelo.
CANVAS = "#f6f6f8"
SURFACE = "#ffffff"
INK = "#18181b"
MUTED = "#6b6b76"
BORDER = "#e2e2e8"
ACCENT = "#4f46e5"
ACCENT_SOFT = "#eeedfd"

MARCA = "<!-- busca-por-url -->"


def fonte(tamanho, negrito=False):
    from PIL import ImageFont
    candidatos = [
        "C:/Windows/Fonts/segoeuib.ttf" if negrito else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if negrito else "C:/Windows/Fonts/arial.ttf",
    ]
    for caminho in candidatos:
        if os.path.exists(caminho):
            return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def s4():
    from PIL import Image, ImageDraw
    largura, altura = 1200, 630
    img = Image.new("RGB", (largura, altura), CANVAS)
    d = ImageDraw.Draw(img)

    # cartao central
    margem = 64
    d.rounded_rectangle([margem, margem, largura - margem, altura - margem],
                        radius=18, fill=SURFACE, outline=BORDER, width=2)

    # barra de acento
    d.rounded_rectangle([margem + 48, margem + 56, margem + 176, margem + 68],
                        radius=6, fill=ACCENT)

    f_selo = fonte(24)
    d.text((margem + 48, margem + 92), "ACHADOS DO DIA", font=f_selo, fill=ACCENT)

    f_titulo = fonte(74, negrito=True)
    d.text((margem + 48, margem + 150), "Ofertas selecionadas", font=f_titulo, fill=INK)
    d.text((margem + 48, margem + 240), "com ficha e preco datado", font=f_titulo, fill=INK)

    f_sub = fonte(30)
    d.text((margem + 48, margem + 350),
           "Ficha tecnica, nota da loja e data de coleta em cada achado.",
           font=f_sub, fill=MUTED)

    # chips dos marketplaces
    x = margem + 48
    y = margem + 420
    f_chip = fonte(26)
    for rotulo in ("Mercado Livre", "Amazon", "54 produtos"):
        largura_txt = d.textlength(rotulo, font=f_chip)
        d.rounded_rectangle([x, y, x + largura_txt + 44, y + 52], radius=10,
                            fill=ACCENT_SOFT)
        d.text((x + 22, y + 12), rotulo, font=f_chip, fill=ACCENT)
        x += largura_txt + 44 + 14

    pasta = os.path.dirname(OG)
    os.makedirs(pasta, exist_ok=True)
    img.save(OG, "PNG", optimize=True)
    return os.path.getsize(OG)


def canonical(nome, url):
    caminho = os.path.join(BASE, nome)
    with open(caminho, encoding="utf-8") as f:
        pagina = f.read()
    if '<link rel="canonical"' in pagina:
        return False
    tag = '<link rel="canonical" href="%s">' % url
    alvo = re.search(r'<meta property="og:url"[^>]*>', pagina)
    if alvo:
        pagina = pagina[:alvo.end()] + tag + pagina[alvo.end():]
    else:
        pagina = pagina.replace("</head>", tag + "</head>", 1)
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write(pagina)
    return True


def s6():
    mudou_galeria = canonical("galeria.html", HOST + "galeria.html")
    mudou_home = canonical("index.html", HOST)
    return mudou_galeria, mudou_home


def s7():
    caminho = os.path.join(BASE, "index.html")
    with open(caminho, encoding="utf-8") as f:
        pagina = f.read()
    if MARCA in pagina:
        return False
    trecho = (
        "%s\n"
        "const params=new URLSearchParams(location.search);\n"
        "const termoUrl=params.get('q');\n"
        "if(termoUrl){q.value=termoUrl}\n"
        "q.addEventListener('input',render);\n"
    ) % MARCA
    alvo = "q.addEventListener('input',render);\n"
    if alvo not in pagina:
        return False
    pagina = pagina.replace(alvo, trecho, 1)
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write(pagina)
    return True


def main():
    print("S4 og-default.png bytes:", s4())
    gal, home = s6()
    print("S6 canonical galeria:", "criado" if gal else "ja existia")
    print("S6 canonical home:", "criado" if home else "ja existia")
    print("S7 busca por ?q=:", "aplicada" if s7() else "ja aplicada")


if __name__ == "__main__":
    main()
