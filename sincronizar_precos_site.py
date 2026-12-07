# -*- coding: utf-8 -*-
"""S5, segunda parte: todo preco de card, ficha e texto passa a ser o do data.js.

O que faz, em todas as paginas estaticas:
1. sinal do produto: o preco citado no texto vira o menor preco publicado;
2. card da home, da galeria e das fichas (inclusive "Achados parecidos"): preco e texto;
3. ficha: ofertas visiveis, JSON-LD, data da coleta.

Fonte unica: data.js. Rodar de novo nao muda nada.
"""
import html
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
PRECO = re.compile(r'R\$\s?[\d.]+,\d{2}')


def moeda(v):
    return 'R$ ' + ('%.2f' % v).replace('.', ',')


def carregar(base=BASE):
    with open(os.path.join(base, 'data.js'), encoding='utf-8') as f:
        s = f.read()
    return json.loads(s[s.index('['):s.rindex(']') + 1])


def salvar_dados(base, produtos):
    with open(os.path.join(base, 'data.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.PRODUTOS = ' + json.dumps(produtos, ensure_ascii=False) + ';\n')


def preco_atual(p):
    """Menor preco publicado da oferta (ignora oferta sem preco e preco historico)."""
    vals = [o['precoNum'] for o in p.get('ofertas', [])
            if o.get('precoNum') and not o.get('precoHistorico')]
    return min(vals) if vals else 0.0


def ajustar_sinal(p):
    sinal = p.get('sinal') or ''
    atual = preco_atual(p)
    achados = PRECO.findall(sinal)
    if not atual or not achados:
        return sinal
    novo = moeda(atual)
    if achados[-1] == novo:
        return sinal
    # troca so a ultima ocorrencia: em "de R$ X por R$ Y" o Y e o preco praticado
    i = sinal.rfind(achados[-1])
    return sinal[:i] + novo + sinal[i + len(achados[-1]):]


def card_re(pid):
    return re.compile(r'(<a class="card" href="(?:\.\./)?(?:\.\./p/|p/|\.\./)?' + re.escape(pid) +
                      r'/")'), re.S


def sincronizar_pagina(texto, produtos, com_ficha=False):
    for p in produtos:
        pid = p['id']
        atual = preco_atual(p)
        pr_txt = moeda(atual) if atual else 'ver preco'
        # trecho do card daquele produto
        m = re.search(r'<a class="card" href="(?:\.\./)?(?:\.\./p/|p/|\.\./)?' + re.escape(pid) +
                      r'/".*?</a>', texto, re.S)
        if not m:
            continue
        trecho = m.group(0)
        novo = re.sub(r'(<span class="pr">).*?(</span>)',
                      lambda mm: mm.group(1) + pr_txt + mm.group(2), trecho, count=1, flags=re.S)
        novo = re.sub(r'(<p class="sig">).*?(</p>)',
                      lambda mm: mm.group(1) + html.escape(p.get('sinal') or '') + mm.group(2),
                      novo, count=1, flags=re.S)
        texto = texto[:m.start()] + novo + texto[m.end():]
    return texto


def sincronizar_ficha(texto, p):
    ofs = p.get('ofertas') or []
    m = re.search(r'(<div class="ofertas">)(.*?)(</div>)', texto, re.S)
    if m:
        partes = re.split(r'(?=<a class="oferta")', m.group(2))
        idx = -1
        novas = []
        for parte in partes:
            if parte.startswith('<a class="oferta"'):
                idx += 1
                if idx < len(ofs):
                    o = ofs[idx]
                    txt = o.get('preco') or 'ver preco'
                    if o.get('precoHistorico'):
                        txt = o['precoHistorico']
                    if o.get('semEstoque'):
                        txt = 'indisponivel'
                    parte = re.sub(r'(<strong>).*?(</strong>)',
                                   lambda mm: mm.group(1) + txt + mm.group(2), parte, count=1, flags=re.S)
            novas.append(parte)
        texto = texto[:m.start(2)] + ''.join(novas) + texto[m.end(2):]

    def ld(mm):
        if '"@type": "Product"' not in mm.group(2):
            return mm.group(0)
        try:
            dados = json.loads(mm.group(2))
        except Exception:
            return mm.group(0)
        dados['description'] = p.get('sinal') or ''
        novas = []
        for o in ofs:
            if not o.get('precoNum') or o.get('precoHistorico'):
                continue
            novas.append({
                '@type': 'Offer',
                'price': '%.2f' % o['precoNum'],
                'priceCurrency': 'BRL',
                'url': o.get('url') or '',
                'availability': 'https://schema.org/InStock',
                'seller': {'@type': 'Organization', 'name': o.get('plataforma') or ''},
            })
        if novas:
            dados['offers'] = novas
        else:
            dados.pop('offers', None)
        return mm.group(1) + json.dumps(dados, ensure_ascii=False) + mm.group(3)

    texto = re.sub(r'(<script type="application/ld\+json">)(.*?)(</script>)', ld, texto, flags=re.S)
    datas = sorted({o.get('coleta') for o in ofs if o.get('coleta')})
    if datas:
        texto = re.sub(r'Precos coletados em [\d/]+\.', 'Precos coletados em ' + datas[-1] + '.',
                       texto, count=1)
    return texto


def main():
    produtos = carregar()
    for p in produtos:
        p['sinal'] = ajustar_sinal(p)
    salvar_dados(BASE, produtos)

    for arquivo in ('index.html', 'galeria.html'):
        caminho = os.path.join(BASE, arquivo)
        with open(caminho, encoding='utf-8') as f:
            texto = f.read()
        novo = sincronizar_pagina(texto, produtos)
        with open(caminho, 'w', encoding='utf-8', newline='\n') as f:
            f.write(novo)
        print(arquivo, 'ok' if novo != texto else 'sem mudanca')

    n = 0
    for p in produtos:
        caminho = os.path.join(BASE, 'p', p['id'], 'index.html')
        if not os.path.exists(caminho):
            continue
        with open(caminho, encoding='utf-8') as f:
            texto = f.read()
        novo = sincronizar_pagina(texto, produtos)
        novo = sincronizar_ficha(novo, p)
        if novo != texto:
            n += 1
            with open(caminho, 'w', encoding='utf-8', newline='\n') as f:
                f.write(novo)
    print('fichas alteradas:', n)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
