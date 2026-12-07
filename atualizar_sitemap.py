"""Gera sitemap.xml a partir de data.js (fichas em p/<id>/) e das paginas fixas.

- Uma <loc> por ficha existente em p/<id>/index.html.
- <lastmod> sempre em AAAA-MM-DD.
- Ficha usa a data de captura do produto; pagina fixa usa a data do arquivo.
"""
import json
import os
import re
import sys
from datetime import datetime, timezone

BASE = os.path.dirname(os.path.abspath(__file__))
HOST = "https://xploryngdao.github.io/achados-do-dia/"
FIXAS = ["", "galeria.html"]


def ler_produtos():
    with open(os.path.join(BASE, "data.js"), encoding="utf-8") as f:
        texto = f.read()
    inicio = texto.index("[")
    fim = texto.rindex("]") + 1
    return json.loads(texto[inicio:fim])


def iso_data(valor, padrao):
    """Aceita 2026-12-06, 06/12/2026 e 2026-12-06T...; devolve AAAA-MM-DD."""
    if not valor:
        return padrao
    valor = str(valor).strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", valor)
    if m:
        return "-".join(m.groups())
    m = re.match(r"^(\d{2})/(\d{2})/(\d{4})", valor)
    if m:
        d, mes, a = m.groups()
        return "%s-%s-%s" % (a, mes, d)
    return padrao


def data_arquivo(rel):
    caminho = os.path.join(BASE, rel)
    if not os.path.exists(caminho):
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")
    ts = os.path.getmtime(caminho)
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")


def main():
    produtos = ler_produtos()
    urls = []

    for rel in FIXAS:
        rotulo = "home" if rel == "" else rel
        urls.append((HOST + rel, data_arquivo(rel or "index.html"), rotulo))

    pulados = []
    for p in produtos:
        pid = p.get("id")
        if not pid:
            pulados.append("(sem id)")
            continue
        rel = "p/%s/index.html" % pid
        if not os.path.exists(os.path.join(BASE, rel)):
            pulados.append(pid)
            continue
        lastmod = iso_data(p.get("capturadoEm"), data_arquivo(rel))
        urls.append((HOST + "p/%s/" % pid, lastmod, pid))

    linhas = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lastmod, _ in urls:
        linhas.append("  <url><loc>%s</loc><lastmod>%s</lastmod></url>" % (loc, lastmod))
    linhas.append("</urlset>")
    linhas.append("")

    with open(os.path.join(BASE, "sitemap.xml"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(linhas))

    print("paginas fixas: %d" % len(FIXAS))
    print("fichas: %d" % (len(urls) - len(FIXAS)))
    print("urls no sitemap: %d" % len(urls))
    if pulados:
        print("fichas sem pagina (fora do sitemap): %s" % ", ".join(pulados))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
