# -*- coding: utf-8 -*-
"""S10b: alinha os 58 cards da galeria ao padrao de thumb da home.

- src passa a thumbs/<basename>.webp (os thumbs ja existem, gerados no S10).
- Garante width="104" height="104" decoding="async" e loading="lazy".
- alt recebe o titulo do proprio card (<p class="tit">).
So mexe no <img> de cada card; href, preco, titulo e CSS ficam iguais.
Idempotente: rodar de novo nao muda nada.

Uso: python s10b_galeria_thumbs.py [--conferir]
"""
import re
import sys
from pathlib import Path

CARD_RE = re.compile(r'<a class="card" href="([^"]+)">(.*?)</a>', re.S)
IMG_RE = re.compile(r'<img\b[^>]*>', re.I)
TIT_RE = re.compile(r'<p class="tit">(.*?)</p>', re.S)


def basename(src: str) -> str:
    nome = src.split("?")[0].split("/")[-1]
    return re.sub(r"\.(jpe?g|png|webp)$", "", nome, flags=re.I) + ".webp"


def atributo(tag: str, nome: str):
    m = re.search(r'\s%s="([^"]*)"' % nome, tag, re.I)
    return m.group(1) if m else None


def montar_img(tag: str, thumb: str, titulo: str) -> str:
    src = 'src="%s"' % thumb
    alt = 'alt="%s"' % titulo.replace('"', "&quot;")
    attrs = ['width="104"', 'height="104"',
             'loading="%s"' % (atributo(tag, "loading") or "lazy"),
             'decoding="async"']
    return "<img %s %s %s>" % (src, alt, " ".join(attrs))


def main(conferir=False) -> int:
    p = Path("galeria.html")
    t = p.read_text(encoding="utf-8")
    thumbs = Path("thumbs")
    faltando, alterados, sem_tit = [], 0, []

    def troca(m):
        nonlocal alterados
        corpo = m.group(2)
        tit = TIT_RE.search(corpo)
        if not tit:
            sem_tit.append(m.group(1))
            return m.group(0)
        titulo = re.sub(r"<[^>]+>", "", tit.group(1)).strip()
        img = IMG_RE.search(corpo)
        if not img:
            return m.group(0)
        nome = basename(atributo(img.group(0), "src") or "")
        if not (thumbs / nome).exists():
            faltando.append(nome)
            return m.group(0)
        nova = montar_img(img.group(0), "thumbs/" + nome, titulo)
        if nova != img.group(0):
            alterados += 1
        corpo = corpo[:img.start()] + nova + corpo[img.end():]
        return '<a class="card" href="%s">%s</a>' % (m.group(1), corpo)

    novo = CARD_RE.sub(troca, t)
    print("cards alterados:", alterados, "| sem titulo:", sem_tit, "| thumbs ausentes:", faltando)
    if faltando:
        print("ERRO: thumb ausente, nada gravado")
        return 1
    if conferir:
        print("modo conferir: nao gravou")
        return 0
    if novo != t:
        p.write_text(novo, encoding="utf-8", newline="\n")
        print("galeria.html gravada")
    else:
        print("nada a mudar")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main("--conferir" in sys.argv))
