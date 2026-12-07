# -*- coding: utf-8 -*-
"""S5: relê o preco na loja em 07/12/2026 e propaga para data.js, cards e fichas.

Regra de frescor: oferta relida hoje recebe coleta 07/12/2026; oferta que nao pode
ser relida nao publica preco como atual (vira "preco na data da coleta").
Rodar de novo e idempotente: os valores vem de LEITURAS.
"""
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
COLETA = '07/12/2026'
VALIDADE = '08/12/2026 14h30'
ISO = '2026-12-07'

# (id, indice da oferta) -> preco lido hoje na loja
LEITURAS = {
    ('stanley-quencher-h2-0-1-18-l', 0): 186.85,
    ('owala-freesip-710-ml', 0): 249.21,
    ('owala-kids-tumbler-355-ml', 0): 182.44,
    ('brumate-hopsulator-trio', 0): 387.59,
    ('cafeteira-electrolux-ecm25', 1): 198.99,
    ('sanduicheira-electrolux-esg20', 0): 209.90,
    ('purificador-electrolux-pe12p', 1): 608.49,
    ('airfryer-forno-philips-walita-12l', 0): 567.10,
    ('aspirador-wap-gtw-inox-20i', 0): 441.80,
    ('bicicleta-ergometrica-spinning-amazon', 0): 446.40,
    ('cadeira-gamer-com-apoio-para-os-pes', 0): 609.90,
    ('creatina-max-titanium-300g', 0): 38.90,
    ('elseve-oleo-extraordinario-100-ml', 1): 34.90,
    ('escova-modeladora-britania-bec04', 0): 71.13,
    ('fone-soundcore-by-anker-p20i', 1): 114.00,
    ('growth-basic-whey-1kg', 0): 74.90,
    ('mini-projetor-portatil-5g-wi-fi-6', 0): 162.35,
    ('parafusadeira-wap-bpf-12-12v', 0): 149.46,
    ('power-bank-geonav-20-000-mah', 0): 193.25,
    ('smartwatch-samsung-galaxy-fit3', 0): 225.90,
    ('cesto-de-roupas-flow-50l-ou', 1): 185.72,
}
# oferta sem preco hoje (anuncio indisponivel na loja)
SEM_PRECO = {('quebra-cabeca-personalizado-200-pecas', 0)}
# oferta que nao pode ser relida hoje: preco deixa de ser apresentado como atual
HISTORICO = {('cesto-de-roupas-flow-50l-ou', 0)}

MOTIVO_SEM_PRECO = 'indisponivel na Amazon em 07/12/2026'
MOTIVO_HISTORICO = 'preco na data da coleta (23/11/2026)'


def moeda(v):
    return 'R$ ' + ('%.2f' % v).replace('.', ',')


def ler(base=BASE):
    with open(os.path.join(base, 'data.js'), encoding='utf-8') as f:
        s = f.read()
    produtos = json.loads(s[s.index('['):s.rindex(']') + 1])
    return produtos


def gravar_dados(base, produtos):
    with open(os.path.join(base, 'data.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.PRODUTOS = ' + json.dumps(produtos, ensure_ascii=False) + ';\n')


def preco_card(p):
    """Mesma regra do render() da home: menor preco positivo, senao 'ver preco'."""
    n = [o['precoNum'] for o in p.get('ofertas', []) if o.get('precoNum')]
    if not n:
        return 'ver preco'
    return moeda(min(n))


def aplicar_dados(produtos):
    mudou = {}
    for p in produtos:
        pid = p['id']
        ofs = p.get('ofertas', [])
        tocou = False
        for i, o in enumerate(ofs):
            chave = (pid, i)
            antigo = o.get('preco')
            if chave in LEITURAS:
                novo = LEITURAS[chave]
                o['preco'] = moeda(novo)
                o['precoNum'] = novo
                o['coleta'] = COLETA
                o['validade'] = VALIDADE
                o.pop('precoVencido', None)
                o.pop('precoHistorico', None)
                if antigo and antigo != o['preco']:
                    o['precoAnterior'] = antigo
                tocou = True
            elif chave in SEM_PRECO:
                o['preco'] = ''
                o['precoNum'] = 0.0
                o['coleta'] = COLETA
                o['validade'] = VALIDADE
                o['semEstoque'] = MOTIVO_SEM_PRECO
                o.pop('precoVencido', None)
                tocou = True
            elif chave in HISTORICO:
                # o preco antigo sai do campo que a pagina le como atual
                if o.get('precoNum'):
                    o['precoNaColeta'] = moeda(o['precoNum']) + ' em 23/11/2026'
                o['preco'] = ''
                o['precoNum'] = 0.0
                o['coleta'] = '23/11/2026'
                o['precoVencido'] = True
                o['precoHistorico'] = MOTIVO_HISTORICO
                tocou = True
        if tocou:
            p['capturadoEm'] = ISO
            p['sinal'] = atualizar_sinal(p)
            mudou[pid] = p
    return mudou


def atualizar_sinal(p):
    """Troca o preco citado no sinal do produto pelo menor preco publicado agora."""
    sinal = p.get('sinal') or ''
    ofs = [o for o in p.get('ofertas', []) if o.get('precoNum') and not o.get('precoHistorico')]
    if not ofs:
        return sinal
    novo = moeda(min(o['precoNum'] for o in ofs))
    m = re.search(r'R\$\s?[\d.]+,\d{2}', sinal)
    if not m or m.group(0) == novo:
        return sinal
    return sinal[:m.start()] + novo + sinal[m.end():]


def patch_card(texto, pid, preco_txt):
    """Atualiza o <span class="pr"> do card daquele produto."""
    padrao = re.compile(r'(<a class="card" href="(?:\.\./)?p/' + re.escape(pid) +
                        r'/".*?<span class="pr">)(.*?)(</span>)', re.S)
    m = padrao.search(texto)
    if not m:
        padrao = re.compile(r'(<a class="card" href="' + re.escape(pid) +
                            r'/".*?<span class="pr">)(.*?)(</span>)', re.S)
        m = padrao.search(texto)
    if not m:
        return texto, False
    return texto[:m.start(2)] + preco_txt + texto[m.end(2):], True


def patch_ficha(texto, p):
    """Reescreve o bloco de ofertas, o JSON-LD e a data da coleta da ficha."""
    ofs = p.get('ofertas', [])
    # bloco visivel
    m = re.search(r'(<div class="ofertas">)(.*?)(</div>)', texto, re.S)
    if m:
        bloco = m.group(2)
        partes = re.split(r'(?=<a class="oferta")', bloco)
        novas = []
        idx = -1
        for parte in partes:
            if parte.startswith('<a class="oferta"'):
                idx += 1
                if idx < len(ofs):
                    o = ofs[idx]
                    novo = o.get('preco') or 'ver preco'
                    if o.get('precoHistorico'):
                        novo = o['precoHistorico']
                    if o.get('semEstoque'):
                        novo = 'indisponivel'
                    parte = re.sub(r'(<strong>).*?(</strong>)',
                                   lambda mm: mm.group(1) + novo + mm.group(2), parte, count=1, flags=re.S)
            novas.append(parte)
        texto = texto[:m.start(2)] + ''.join(novas) + texto[m.end(2):]
    # JSON-LD
    def ld(mm):
        try:
            dados = json.loads(mm.group(1))
        except Exception:
            return mm.group(0)
        if dados.get('@type') != 'Product':
            return mm.group(0)
        novas = []
        for o in ofs:
            preco = o.get('precoNum') or 0
            if not preco or o.get('precoHistorico'):
                continue
            novas.append({
                '@type': 'Offer',
                'price': '%.2f' % preco,
                'priceCurrency': 'BRL',
                'url': o.get('url') or '',
                'availability': 'https://schema.org/InStock',
                'seller': {'@type': 'Organization', 'name': o.get('plataforma') or ''},
            })
        if novas:
            dados['offers'] = novas
        else:
            dados.pop('offers', None)
        return '<script type="application/ld+json">' + json.dumps(dados, ensure_ascii=False) + '</script>'
    texto = re.sub(r'<script type="application/ld\+json">(.*?)</script>',
                   lambda mm: ld(mm) if '"@type": "Product"' in mm.group(1) else mm.group(0),
                   texto, flags=re.S)
    # data da coleta
    datas = sorted({o.get('coleta') for o in ofs if o.get('coleta')})
    novo_micro = 'Precos coletados em ' + (datas[-1] if datas else COLETA) + '. '
    texto = re.sub(r'Precos coletados em [\d/]+\. ', novo_micro, texto, count=1)
    return texto


def main():
    produtos = ler()
    mudou = aplicar_dados(produtos)
    gravar_dados(BASE, produtos)

    # cards estaticos: home e galeria
    for arquivo in ('index.html', 'galeria.html'):
        caminho = os.path.join(BASE, arquivo)
        with open(caminho, encoding='utf-8') as f:
            texto = f.read()
        total = 0
        for pid, p in mudou.items():
            texto, ok = patch_card(texto, pid, preco_card(p))
            total += 1 if ok else 0
        with open(caminho, 'w', encoding='utf-8', newline='\n') as f:
            f.write(texto)
        print(arquivo, 'cards atualizados:', total)

    # fichas
    n = 0
    for pid, p in mudou.items():
        caminho = os.path.join(BASE, 'p', pid, 'index.html')
        if not os.path.exists(caminho):
            print('sem ficha:', pid)
            continue
        with open(caminho, encoding='utf-8') as f:
            texto = f.read()
        with open(caminho, 'w', encoding='utf-8', newline='\n') as f:
            f.write(patch_ficha(texto, p))
        n += 1
    print('fichas atualizadas:', n, 'de', len(mudou))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
