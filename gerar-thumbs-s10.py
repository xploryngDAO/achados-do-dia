# -*- coding: utf-8 -*-
"""S10 · Gera thumbs 208px WebP q80 e aponta o card para eles.

Uso (dentro de deploy/achados-do-dia/):
    python gerar-thumbs-s10.py             # grava index.thumb.html + thumbs/ p/ conferência
    python gerar-thumbs-s10.py --aplicar   # substitui index.html (backup index.pre-thumb.html)

Regras: box e atributos do <img> não mudam; só o src. Imagens de CDN são baixadas
uma vez (cache em thumbs/_origem/) e convertidas ao mesmo padrão.
"""
from __future__ import annotations

import argparse
import io
import re
import shutil
import sys
import urllib.request
from pathlib import Path

from PIL import Image

TAM, QUAL = 208, 80
IMG_RE = re.compile(r'(<img\s[^>]*?src=")([^"]+)(")', re.I)


def gerar_thumb(dados: bytes, dest: Path) -> None:
    im = Image.open(io.BytesIO(dados))
    im.thumbnail((TAM, TAM), Image.LANCZOS)
    im.save(dest, "WEBP", quality=QUAL, method=6)


def baixar(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--aplicar", action="store_true")
    args = ap.parse_args()

    raiz = Path.cwd()
    html = raiz / "index.html"
    if not html.exists():
        print("ERRO: rode dentro de deploy/achados-do-dia/ (index.html ausente)"); return 2
    thumbs = raiz / "thumbs"
    thumbs.mkdir(exist_ok=True)

    texto = html.read_text(encoding="utf-8")
    srcs = IMG_RE.findall(texto)
    mapa, peso_antes, peso_depois, falhas = [], 0, 0, []

    for pre, src, pos in srcs:
        if src.startswith("thumbs/"):
            continue
        if src.startswith("http"):
            cache = thumbs / "_origem" / re.sub(r"[^A-Za-z0-9._-]", "_", src.split("/")[-1])
            cache.parent.mkdir(exist_ok=True)
            if not cache.exists():
                cache.write_bytes(baixar(src))
            dados = cache.read_bytes()
            nome = Path(src.split("/")[-1]).stem + ".webp"
        else:
            orig = raiz / src
            if not orig.exists():
                falhas.append(src); continue
            dados = orig.read_bytes()
            nome = orig.stem + ".webp"
        dest = thumbs / nome
        gerar_thumb(dados, dest)
        peso_antes += len(dados) if src.startswith("http") else orig.stat().st_size
        peso_depois += dest.stat().st_size
        mapa.append((pre + src + pos, pre + "thumbs/" + nome + pos))

    novo = texto
    for velho, novo_src in mapa:
        novo = novo.replace(velho, novo_src, 1)

    saida = html if args.aplicar else raiz / "index.thumb.html"
    if args.aplicar:
        backup = raiz / "index.pre-thumb.html"
        if not backup.exists():
            shutil.copy2(html, backup)
    saida.write_text(novo, encoding="utf-8")

    print(f"thumbs gerados: {len(mapa)}  (falhas: {len(falhas)})")
    for f in falhas: print("  FALTA", f)
    print(f"peso das imagens convertidas: {peso_antes/1024:.0f} KB -> {peso_depois/1024:.0f} KB")
    print(f"saída: {saida.name}" + ("  (backup em index.pre-thumb.html)" if args.aplicar else ""))
    print("próximos passos: conferir render, rodar verificar_sistema_visual.py e medir a soma dos Content-Length da home")
    return 0


if __name__ == "__main__":
    sys.exit(main())
