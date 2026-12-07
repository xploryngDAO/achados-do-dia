# -*- coding: utf-8 -*-
"""D126: apaga as fichas 21 e 22, renumera sem buraco (23..60 -> 21..58) e publica.

Mexe em: produtos/numeracao.json, data.js (ja sem as duas), index.html, galeria.html,
p/<id>/index.html (rotulo "Achado N de 58"), llms.txt, sitemap.xml.
Nao mexe em preco. Remove as paginas de desvio das duas antigas (ordem do operador:
"nada de leave-redirect: saem").
"""
import json
import os
import re
import shutil
import sys

sys.stdout.reconfigure(encoding='utf-8')
BASE = os.path.dirname(os.path.abspath(__file__))
AGENT = os.path.dirname(os.path.dirname(BASE))  # .../agent-...
NUM = os.path.join(AGENT, 'produtos', 'numeracao.json')

APAGAR = ['sanduicheira-electrolux-esg20', 'cafeteira-electrolux-ecm25']


def ler_produtos():
    s = open(os.path.join(BASE, 'data.js'), encoding='utf-8').read()
    return json.loads(s[s.index('['):s.rindex(']') + 1])


def main():
    produtos = ler_produtos()
    ids = [p['id'] for p in produtos]
    num = json.load(open(NUM, encoding='utf-8'))

    # 1) mapa antigo -> novo
    antigos = sorted(num.items(), key=lambda x: x[1])
    novo = {}
    n = 0
    for pid, velho in antigos:
        if pid in APAGAR:
            continue
        n += 1
        novo[pid] = n
    if sorted(novo) != sorted(ids):
        print('ERRO: numeracao.json e data.js nao batem')
        print('so no data:', sorted(set(ids) - set(novo)))
        print('so na numeracao:', sorted(set(novo) - set(ids)))
        return 1

    print('fichas: %d -> %d' % (len(num), len(novo)))
    print('55..60 ->', {k: novo[k] for k in ids if num.get(k, 0) >= 55})

    json.dump(novo, open(NUM, 'w', encoding='utf-8', newline='\n'),
              ensure_ascii=False, indent=1, sort_keys=True)
    open(NUM, 'a', encoding='utf-8', newline='\n').write('\n')

    # 2) cards da home e da galeria
    for arq in ('index.html', 'galeria.html'):
        caminho = os.path.join(BASE, arq)
        h = open(caminho, encoding='utf-8').read()
        alterados = 0

        def troca(m):
            nonlocal alterados
            pid, corpo = m.group(1), m.group(2)
            if pid not in novo:
                return m.group(0)
            novo_corpo = re.sub(r'<span class="num">\d+</span>',
                                '<span class="num">%d</span>' % novo[pid], corpo, count=1)
            if novo_corpo != corpo:
                alterados += 1
            return '<a class="card" href="p/%s/">%s</a>' % (pid, novo_corpo)

        h = re.sub(r'<a class="card" href="p/([^/]+)/">(.*?)</a>', troca, h, flags=re.S)

        # 3) bloco "Achados de hoje": numeros e titulo do intervalo
        def troca_hoje(m):
            pid = m.group(1)
            corpo = m.group(2)
            if pid not in novo:
                return m.group(0)
            corpo = re.sub(r'(<span class="hoje-n">)\d+(</span>)',
                           lambda x: x.group(1) + str(novo[pid]) + x.group(2), corpo, count=1)
            return '<a href="p/%s/">%s</a>' % (pid, corpo)

        h = re.sub(r'<a href="p/([^/]+)/">(.*?)</a>', troca_hoje, h, flags=re.S)

        # total do conjunto nao pode aparecer (ordem vigente)
        h = re.sub(r'\s*Os seis somam R\$ [\d.,]+\.', '', h)
        nums = [int(x) for x in re.findall(r'<span class="hoje-n">(\d+)</span>', h)]
        if nums:
            faixa = 'Achados de hoje &middot; %d a %d' % (min(nums), max(nums))
            h = re.sub(r'Achados de hoje &middot; \d+ a \d+', faixa, h)

        open(caminho, 'w', encoding='utf-8', newline='\n').write(h)
        print(arq, 'cards atualizados:', alterados, '| cards:', h.count('class="card"'))

    # 4) rotulo das fichas
    total = len(novo)
    mudadas = 0
    for pid, numero in novo.items():
        caminho = os.path.join(BASE, 'p', pid, 'index.html')
        t = open(caminho, encoding='utf-8').read()
        t2 = re.sub(r'Achado \d+ <span>de \d+</span>',
                    'Achado %d <span>de %d</span>' % (numero, total), t, count=1)
        if t2 != t:
            open(caminho, 'w', encoding='utf-8', newline='\n').write(t2)
            mudadas += 1
    print('fichas com rotulo reescrito:', mudadas, 'de', total)

    # 5) paginas de desvio das duas antigas saem
    for pid in APAGAR:
        d = os.path.join(BASE, 'p', pid)
        if os.path.isdir(d):
            shutil.rmtree(d)
            print('removida:', d)
    return 0


if __name__ == '__main__':
    sys.exit(main())
