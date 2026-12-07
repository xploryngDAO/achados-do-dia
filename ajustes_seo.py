# -*- coding: utf-8 -*-
"""Ajustes de SEO do Achados do Dia que nao dependem de preco novo (S3, S8, S9, S11, S12).

Fonte de verdade: deploy/achados-do-dia/data.js. Roda de novo sem duplicar nada:
os blocos novos ficam entre marcadores e sao substituidos a cada execucao.

Uso: python ajustes_seo.py
"""
import html
import json
import os
import re
import unicodedata

BASE = os.path.dirname(os.path.abspath(__file__))
HOST = "https://xploryngdao.github.io/achados-do-dia/"

CATEGORIAS = {
    "compressor-de-ar-portatil-12-v": "Acess\u00f3rios para Ve\u00edculos > Compressores de Ar",
    "filamento-pla-1-kg-para-impressao-3d": "Impress\u00e3o 3D > Filamentos",
    "parafusadeira-wap-bpf-12-12v": "Ferramentas > Parafusadeiras e furadeiras",
    "tenis-kappa-park-2-0": "Cal\u00e7ados > T\u00eanis",
}

INICIO_REL = "<!-- relacionados:inicio -->"
FIM_REL = "<!-- relacionados:fim -->"


def carregar():
    with open(os.path.join(BASE, "data.js"), encoding="utf-8") as f:
        texto = f.read()
    produtos = json.loads(texto[texto.index("["):texto.rindex("]") + 1])
    return produtos, texto


def preco(p):
    for o in p.get("ofertas") or []:
        valor = (o.get("preco") or "").strip()
        if valor:
            return valor
    return ""


def imagem(p):
    for img in p.get("imagens") or []:
        if not img:
            continue
        if img.startswith(("http://", "https://")):
            return img
        return "../../" + img.lstrip("/")
    return ""


def esc(txt):
    return html.escape(txt or "", quote=True)


# ---------- S3: preco em branco nos cards da home ----------
def s3(produtos):
    porid = {p["id"]: p for p in produtos}
    caminho = os.path.join(BASE, "index.html")
    with open(caminho, encoding="utf-8") as f:
        pagina = f.read()
    total = [0]

    def card(m):
        pid, corpo = m.group(1), m.group(2)
        if not re.search(r'<span class="pr">\s*</span>', corpo):
            return m.group(0)
        p = porid.get(pid, {})
        texto = preco(p) or "Pre\u00e7o indispon\u00edvel"
        novo = re.sub(r'<span class="pr">\s*</span>',
                      '<span class="pr">%s</span>' % esc(texto), corpo, count=1)
        total[0] += 1
        return '<a class="card" href="p/%s/">%s</a>' % (pid, novo)

    pagina = re.sub(r'<a class="card" href="p/([^/"]+)/">(.*?)</a>', card, pagina, flags=re.S)
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write(pagina)
    return total[0]


# ---------- S8: titulo curto nas fichas ----------
def nome_curto(nome, limite=47):
    if len(nome) <= limite:
        return nome
    corte = nome[:limite].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return corte + "\u2026"


def s8(produtos):
    mudados = 0
    for p in produtos:
        caminho = os.path.join(BASE, "p", p["id"], "index.html")
        if not os.path.exists(caminho):
            continue
        with open(caminho, encoding="utf-8") as f:
            pagina = f.read()
        m = re.search(r"<title>(.*?)</title>", pagina, re.S)
        if not m:
            continue
        atual = m.group(1)
        novo = "%s | Achados do dia" % nome_curto(p.get("nome") or p["id"])
        if atual == novo:
            continue
        if len(atual) <= 65 and len(novo) >= len(atual):
            continue
        pagina = pagina[:m.start()] + "<title>%s</title>" % esc(novo) + pagina[m.end():]
        with open(caminho, "w", encoding="utf-8", newline="\n") as f:
            f.write(pagina)
        mudados += 1
    return mudados


# ---------- S9: llms.txt do catalogo inteiro ----------
def s9(produtos):
    linhas = [
        "# Achados do dia",
        "",
        "Cat\u00e1logo de ofertas de afiliado com ficha t\u00e9cnica, nota da loja e pre\u00e7o com data de coleta.",
        "%d produtos. Pre\u00e7o \u00e9 o do an\u00fancio na data indicada; a loja \u00e9 Mercado Livre, Amazon ou outra listada na ficha." % len(produtos),
        "Links de oferta s\u00e3o de afiliado. N\u00e3o vendemos diretamente.",
        "",
        "## P\u00e1ginas",
        "- Lista: " + HOST,
        "- Galeria completa: " + HOST + "galeria.html",
        "- Ficha: " + HOST + "p/<id>/",
        "- Mapa do site: " + HOST + "sitemap.xml",
        "",
        "## Produtos",
    ]
    for p in sorted(produtos, key=lambda x: x.get("numero") or 0, reverse=True):
        valor = preco(p) or "pre\u00e7o na data da coleta"
        linhas.append("- %s \u2014 %s \u2014 coletado em %s \u2014 %sp/%s/" % (
            p.get("nome") or p["id"], valor, p.get("capturadoEm") or "data n\u00e3o informada",
            HOST, p["id"]))
    with open(os.path.join(BASE, "llms.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(linhas) + "\n")
    return len(produtos)


# ---------- S11: categoria dos 4 vazios ----------
def s11(produtos, texto):
    mudados = 0
    for pid, categoria in CATEGORIAS.items():
        p = next((x for x in produtos if x["id"] == pid), None)
        if not p or (p.get("categoria") or "").strip():
            continue
        marca = '"id": "%s"' % pid
        i = texto.find(marca)
        if i < 0:
            continue
        j = texto.find('"categoria": ""', i)
        if j < 0:
            continue
        texto = texto[:j] + '"categoria": %s' % json.dumps(categoria, ensure_ascii=False) + texto[j + len('"categoria": ""'):]
        p["categoria"] = categoria
        mudados += 1
        # linha Categoria na ficha
        caminho = os.path.join(BASE, "p", pid, "index.html")
        if os.path.exists(caminho):
            with open(caminho, encoding="utf-8") as f:
                pagina = f.read()
            if "<th>Categoria</th>" not in pagina:
                pagina = pagina.replace("</table>",
                                        "<tr><th>Categoria</th><td>%s</td></tr></table>" % esc(categoria), 1)
                with open(caminho, "w", encoding="utf-8", newline="\n") as f:
                    f.write(pagina)
    if mudados:
        with open(os.path.join(BASE, "data.js"), "w", encoding="utf-8", newline="\n") as f:
            f.write(texto)
    return mudados


# ---------- S12: achados parecidos nas fichas ----------
def segmento(categoria):
    return (categoria or "").split(">")[0].strip().lower()


def relacionados(p, produtos):
    def chave(x):
        cat = (x.get("categoria") or "").strip()
        if cat and cat == (p.get("categoria") or "").strip():
            return 0
        if segmento(cat) and segmento(cat) == segmento(p.get("categoria")):
            return 1
        return 2
    outros = [x for x in produtos if x["id"] != p["id"]]
    outros.sort(key=lambda x: (chave(x), abs((x.get("numero") or 99) - (p.get("numero") or 99))))
    return outros[:3]


def s12(produtos):
    mudados = 0
    for p in produtos:
        caminho = os.path.join(BASE, "p", p["id"], "index.html")
        if not os.path.exists(caminho):
            continue
        with open(caminho, encoding="utf-8") as f:
            pagina = f.read()
        cards = []
        for r in relacionados(p, produtos):
            cards.append(
                '<a class="card" href="../../p/%s/">'
                '<div class="pic"><img src="%s" alt="%s" width="104" height="104" loading="lazy" decoding="async"></div>'
                '<div class="info"><p class="tit">%s</p><p class="sig">%s</p>'
                '<div class="row"><span class="pr">%s</span><span class="btn">Ver ficha</span></div></div></a>'
                % (r["id"], esc(imagem(r)), esc(r.get("nome")), esc(r.get("nome")),
                   esc((r.get("sinal") or "")[:90]), esc(preco(r) or "Pre\u00e7o indispon\u00edvel")))
        bloco = (INICIO_REL + '<section><h2>Achados parecidos</h2><div class="grid">'
                 + "".join(cards) + "</div></section>" + FIM_REL)
        if INICIO_REL in pagina:
            ini = pagina.index(INICIO_REL)
            fim = pagina.index(FIM_REL) + len(FIM_REL)
            nova = pagina[:ini] + bloco + pagina[fim:]
        elif "<footer>" in pagina:
            nova = pagina.replace("<footer>", bloco + "<footer>", 1)
        else:
            continue
        if nova != pagina:
            with open(caminho, "w", encoding="utf-8", newline="\n") as f:
                f.write(nova)
            mudados += 1
    return mudados


def main():
    produtos, texto = carregar()
    print("S3 cards com preco reposto:", s3(produtos))
    print("S11 categorias preenchidas:", s11(produtos, texto))
    print("S8 titulos curtos:", s8(produtos))
    print("S9 llms.txt produtos:", s9(produtos))
    print("S12 fichas com relacionados:", s12(produtos))


if __name__ == "__main__":
    main()
