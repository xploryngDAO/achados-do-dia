# -*- coding: utf-8 -*-
"""Troca a faixa 'Achados de hoje' da home pelos seis 53-58 da colecao de cozinha.

Cada item mantem preco individual; nenhum total, kit ou conjunto no texto.
Nao toca em preco, link, imagem, ficha ou midia.
"""
import json
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

PAPEIS = {
    'air-fryer-oven-britania-baf11a': 'O preparo rápido',
    'cafeteira-electrolux-ecm25-timer': 'O café da manhã',
    'liquidificador-mondial-l-99': 'A bebida e a massa',
    'batedeira-philco-pbp90a': 'A massa e o bolo',
    'sanduicheira-electrolux-esg20-ml': 'O lanche rápido',
    'aspirador-electrolux-stk15': 'A limpeza depois',
}
ORDEM = ['air-fryer-oven-britania-baf11a', 'cafeteira-electrolux-ecm25-timer',
         'liquidificador-mondial-l-99', 'batedeira-philco-pbp90a',
         'sanduicheira-electrolux-esg20-ml', 'aspirador-electrolux-stk15']
NUM = {'air-fryer-oven-britania-baf11a': 53, 'cafeteira-electrolux-ecm25-timer': 54,
       'liquidificador-mondial-l-99': 55, 'batedeira-philco-pbp90a': 56,
       'sanduicheira-electrolux-esg20-ml': 57, 'aspirador-electrolux-stk15': 58}


def esc(t):
    return (t or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def main():
    s = open('data.js', encoding='utf-8').read()
    prods = {p['id']: p for p in json.loads(s[s.index('['):s.rindex(']') + 1])}

    itens = []
    for pid in ORDEM:
        p = prods[pid]
        o = p['ofertas'][0]
        itens.append(
            '<li class="hoje-item"><a href="p/%s/"><span class="hoje-n">%d</span>'
            '<img src="%s" alt="%s" width="52" height="52" loading="lazy" decoding="async">'
            '<span class="hoje-txt"><b>%s</b><small>%s</small></span>'
            '<span class="hoje-pr">%s</span></a></li>'
            % (pid, NUM[pid], (p.get('imagens') or [''])[0], esc(p['nome']),
               esc(p['nome']), PAPEIS[pid], o['preco']))

    novo = ('<section class="hoje" id="hoje" aria-labelledby="hoje-t">'
            '<div class="hoje-topo"><h2 id="hoje-t">Achados de hoje &middot; 53 a 58</h2>'
            '<p>A mesma ordem do vídeo.</p></div><ol class="hoje-lista">'
            + ''.join(itens) + '</ol></section>')

    h = open('index.html', encoding='utf-8').read()
    i = h.index('<section class="hoje"')
    j = h.index('</ol></section>', i) + len('</ol></section>')
    h = h[:i] + novo + h[j:]
    open('index.html', 'w', encoding='utf-8', newline='\n').write(h)

    print('faixa regravada com', len(itens), 'itens')
    for pid in ORDEM:
        print(' ', NUM[pid], pid, prods[pid]['ofertas'][0]['preco'])
    print('total/kit no bloco:', any(x in novo for x in ('somam', 'total', 'kit', 'conjunto')))


if __name__ == '__main__':
    main()
