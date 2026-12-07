# -*- coding: utf-8 -*-
"""D125: as fichas 56 e 59 sao as oficiais; as velhas 21 e 22 saem com redirect.

Ordem: primeiro o redirect da rota velha, depois a retirada do catalogo.
GitHub Pages nao faz 301 de servidor; a rota velha recebe uma pagina de desvio
(meta refresh + canonical + replace), e o vercel.json leva o 301 para quando o
dominio estiver na Vercel. O sitemap passa a sair so do data.js.

Uso: python aplicar_d125_duplicidade.py
"""
import html
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://xploryngdao.github.io/achados-do-dia/'

PARES = [
    ('sanduicheira-electrolux-esg20', 'sanduicheira-electrolux-esg20-ml'),
    ('cafeteira-electrolux-ecm25', 'cafeteira-electrolux-ecm25-timer'),
]


def stub(velho, novo):
    destino = SITE + 'p/' + novo + '/'
    return ('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="robots" content="noindex,follow">'
            '<title>Ficha movida — Achados do dia</title>'
            '<link rel="canonical" href="' + destino + '">'
            '<meta http-equiv="refresh" content="0; url=' + destino + '">'
            '<script>location.replace("' + destino + '");</script>'
            '</head><body><p>Esta ficha mudou de endereço: '
            '<a href="' + destino + '">' + destino + '</a>.</p></body></html>')


def escrever_stubs():
    for velho, novo in PARES:
        caminho = os.path.join(BASE, 'p', velho, 'index.html')
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho, 'w', encoding='utf-8', newline='\n') as f:
            f.write(stub(velho, novo))
        print('redirect gravado:', velho, '->', novo)


def vercel():
    caminho = os.path.join(BASE, 'vercel.json')
    with open(caminho, encoding='utf-8') as f:
        cfg = json.load(f)
    red = cfg.get('redirects', [])
    for velho, novo in PARES:
        for sufixo in ('', '/'):
            item = {'source': '/p/' + velho + sufixo, 'destination': '/p/' + novo + '/',
                    'permanent': True}
            if item not in red:
                red.append(item)
    cfg['redirects'] = red
    with open(caminho, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('vercel.json com', len(red), 'redirecionamentos')


def retirar():
    caminho = os.path.join(BASE, 'data.js')
    with open(caminho, encoding='utf-8') as f:
        s = f.read()
    lista = json.loads(s[s.index('['):s.rindex(']') + 1])
    fora = {v for v, _ in PARES}
    restante = [p for p in lista if p['id'] not in fora]
    print('produtos: %d -> %d' % (len(lista), len(restante)))
    with open(caminho, 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.PRODUTOS = ' + json.dumps(restante, ensure_ascii=False) + ';\n')

    total = len(restante)
    for arq in ('index.html', 'galeria.html'):
        p = os.path.join(BASE, arq)
        with open(p, encoding='utf-8') as f:
            html_txt = f.read()
        for velho, _ in PARES:
            html_txt = re.sub(r'\n?<a class="card" href="p/' + re.escape(velho) + r'/".*?</a>', '',
                              html_txt, flags=re.S)
        html_txt = re.sub(r'<strong>\d+ produtos</strong>',
                          '<strong>%d produtos</strong>' % total, html_txt, count=1)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write(html_txt)
        print(arq, 'sem os cards antigos | cards agora:', html_txt.count('class="card"'))
    return restante


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    escrever_stubs()
    vercel()
    retirar()
