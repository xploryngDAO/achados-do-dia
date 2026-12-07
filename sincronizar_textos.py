# -*- coding: utf-8 -*-
"""Sincroniza o texto de preco das fichas com o data.js (sinal, descricoes, JSON-LD).

Roda em todas as fichas: o texto passa a ser o do dado publicado, sem preco antigo
sobrando em <meta description>, og:description, JSON-LD description ou <p class="sig">.
"""
import html
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))


def produtos(base=BASE):
    with open(os.path.join(base, 'data.js'), encoding='utf-8') as f:
        s = f.read()
    return json.loads(s[s.index('['):s.rindex(']') + 1])


def descricao(p, preco):
    d = (p.get('nome') or '') + '. ' + (p.get('sinal') or '')
    if preco:
        d += ' Preco ' + preco + '.'
    return (d + ' Ficha tecnica, avaliacoes e oferta.')[:300]


def sincronizar(base=BASE):
    n = 0
    for p in produtos(base):
        caminho = os.path.join(base, 'p', p['id'], 'index.html')
        if not os.path.exists(caminho):
            continue
        ofs = p.get('ofertas') or []
        preco = ''
        for o in ofs:
            if o.get('precoNum') and not o.get('precoHistorico'):
                preco = o.get('preco') or ''
                break
        sinal = p.get('sinal') or ''
        desc = html.escape(descricao(p, preco))
        with open(caminho, encoding='utf-8') as f:
            s = f.read()
        antes = s
        s = re.sub(r'<p class="sig">.*?</p>', '<p class="sig">' + html.escape(sinal) + '</p>',
                   s, count=1, flags=re.S)
        s = re.sub(r'(<meta name="description" content=").*?(">)',
                   lambda m: m.group(1) + desc + m.group(2), s, count=1, flags=re.S)
        s = re.sub(r'(<meta property="og:description" content=").*?(">)',
                   lambda m: m.group(1) + desc + m.group(2), s, count=1, flags=re.S)
        s = re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)',
                   lambda m: reeditar_ld(m, sinal), s, flags=re.S)
        if s != antes:
            with open(caminho, 'w', encoding='utf-8', newline='\n') as f:
                f.write(s)
            n += 1
    return n


def reeditar_ld(m, sinal):
    bruto = m.group(2)
    if '"@type": "Product"' not in bruto:
        return m.group(0)
    try:
        dados = json.loads(bruto)
    except Exception:
        return m.group(0)
    dados['description'] = sinal
    return m.group(1) + json.dumps(dados, ensure_ascii=False) + m.group(3)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    print('fichas sincronizadas:', sincronizar())
