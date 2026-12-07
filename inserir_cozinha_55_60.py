# -*- coding: utf-8 -*-
"""Insere as seis pecas de cozinha no catalogo local (numeros 55 a 60), sem publicar.

Fonte de preco: Shared/colecoes-cozinha/precos-cozinha-2026-12-07.json (lido 07/12 09h40).
Fonte de link: Shared/colecoes-cozinha/links-cozinha-2026-12-07.json (etiqueta sem rede).
Fonte de texto: a mesma colecao, com os titulos do arquivo de links (sem perda de acento).

Uso: python inserir_cozinha_55_60.py [--conferir]
"""
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
COZINHA = r'C:/Users/Admma/OpenBot/Shared/colecoes-cozinha'
COLETA = '07/12/2026'
VALIDADE = '09/12/2026 08h45'
ISO = '2026-12-07'
ONDA = 4

# ordem fixa do pedido do operador (07/12/2026): o video fala 55 a 60 nesta sequencia
ORDEM = ['MLB62391404', 'MLB4277052617', 'MLB1793491599',
         'MLB4342565865', 'MLB4042052549', 'MLB6114748954']

MOLDE = {
    'MLB62391404': {
        'id': 'air-fryer-oven-britania-baf11a',
        'nome': 'Air Fryer Oven Britânia 11L 8 Funções 1800W Painel Digital BAF11A',
        'sinal': 'air fryer forno de 11 L com 8 funções, a R$ 329,00 no Mercado Livre',
        'marca': 'Britânia',
        'categoria': 'Casa e Cozinha > Eletroportáteis > Fritadeiras',
        'papel': 'o preparo rápido',
    },
    'MLB4277052617': {
        'id': 'cafeteira-electrolux-ecm25-timer',
        'nome': 'Cafeteira Elétrica Electrolux 30 Xícaras com Timer ECM25 Granite Grey',
        'sinal': 'cafeteira de 30 xícaras com timer, a R$ 249,90 no Mercado Livre',
        'marca': 'Electrolux',
        'categoria': 'Casa e Cozinha > Eletroportáteis > Cafeteiras',
        'papel': 'o café da manhã',
    },
    'MLB1793491599': {
        'id': 'liquidificador-mondial-l-99',
        'nome': 'Liquidificador Turbo Power Mondial 550W L-99 FB',
        'sinal': 'liquidificador de 550 W com jarra de 2 L, a R$ 92,13 no Mercado Livre',
        'marca': 'Mondial',
        'categoria': 'Casa e Cozinha > Eletroportáteis > Liquidificadores',
        'papel': 'a bebida e a massa',
    },
    'MLB4342565865': {
        'id': 'batedeira-philco-pbp90a',
        'nome': 'Batedeira Planetária Philco 900W 5L Preta 12 Velocidades Turbo PBP90A',
        'sinal': 'batedeira planetária de 5 L, a R$ 336,84 no Pix no Mercado Livre',
        'marca': 'Philco',
        'categoria': 'Casa e Cozinha > Eletroportáteis > Batedeiras',
        'papel': 'a massa e o bolo',
    },
    'MLB4042052549': {
        'id': 'sanduicheira-electrolux-esg20-ml',
        'nome': 'Sanduicheira Efficient Inox Electrolux ESG20 com 750W',
        'sinal': 'sanduicheira inox de 750 W, a R$ 149,90 no Mercado Livre',
        'marca': 'Electrolux',
        'categoria': 'Casa e Cozinha > Eletroportáteis > Sanduicheiras',
        'papel': 'o lanche rápido',
    },
    'MLB6114748954': {
        'id': 'aspirador-electrolux-stk15',
        'nome': 'Aspirador de Pó Vertical Electrolux 1450W STK15 2 em 1 1,6L Filtro Hepa',
        'sinal': 'aspirador vertical 2 em 1 de 1.450 W, a R$ 249,95 no Mercado Livre',
        'marca': 'Electrolux',
        'categoria': 'Casa e Cozinha > Eletroportáteis > Aspiradores',
        'papel': 'a limpeza depois',
    },
}

# preco de lista que e lista de verdade; o 58 tem parcela e o 59 nao tem "de/por"
SEM_LISTA = {'MLB4342565865', 'MLB4042052549'}


def moeda(v):
    return 'R$ ' + ('%.2f' % v).replace('.', ',')


def carregar_json(nome):
    with open(os.path.join(COZINHA, nome), encoding='utf-8') as f:
        return json.load(f)


def montar():
    links = carregar_json('links-cozinha-2026-12-07.json')
    precos = carregar_json('precos-cozinha-2026-12-07.json')
    colecao = carregar_json('colecao-cozinha-2026-12-07.json')
    por_anuncio_links = {i['anuncio']: i for i in links['itens']}
    por_anuncio_preco = {i['anuncio']: i for i in precos['itens']}

    novos = []
    for anuncio in ORDEM:
        molde = MOLDE[anuncio]
        li = por_anuncio_links[anuncio]
        pr = por_anuncio_preco[anuncio]
        preco = pr['preco_lido']
        oferta = {
            'plataforma': 'Mercado Livre',
            'titulo': li['titulo'],
            'preco': moeda(preco),
            'precoNum': preco,
            'url': li['url_produto'],
            'urlAfiliado': li['links']['sem_rede']['curta'],
            'comissao': '%g%%' % li['comissao']['taxa_exibida_percentual'],
            'coleta': COLETA,
            'validade': VALIDADE,
            'anuncio': anuncio,
            'afiliadoFonte': ('Central de afiliados do Mercado Livre, etiqueta %s, '
                              'emitido 07/12/2026' % li['links']['sem_rede']['etiqueta']),
        }
        if anuncio not in SEM_LISTA and pr.get('preco_lista_lido'):
            oferta['precoLista'] = pr['preco_lista_lido']
            oferta['precoListaTexto'] = moeda(pr['preco_lista_lido'])
            oferta['precoComDesconto'] = preco
            if pr['preco_lista_lido'] > preco:
                oferta['descontoPercentual'] = round(
                    100 - preco * 100 / pr['preco_lista_lido'])
        elif anuncio == 'MLB4342565865':
            oferta['condicaoObservacao'] = 'preço no Pix; 6x de R$ 347,26 é parcela, não preço anterior'
        elif anuncio == 'MLB4042052549':
            oferta['condicaoObservacao'] = 'preço único na PDP, sem "de/por"'

        ev = {}
        for it in colecao['itens']:
            if it.get('anuncio') == anuncio:
                ev = it
                break
        ficha = [['Anúncio', anuncio],
                 ['Voltagem', '127 V ou 220 V (opções na página, não selecionada)'],
                 ['Nota', '%.1f de 5' % ev['evidencia']['nota'] if ev.get('evidencia') else ''],
                 ['Avaliações', str(ev['evidencia']['avaliacoes']) if ev.get('evidencia') else ''],
                 ['Vendidos', ev['evidencia'].get('vendidos') or ''] if ev.get('evidencia') else ['Vendidos', ''],
                 ['Categoria', molde['categoria']],
                 ['Coleção', 'cozinha-eletro-2026-12-07']]
        if ev.get('vendedor'):
            ficha.insert(3, ['Vendedor', ev['vendedor']])

        destaques = []
        for campo in ('beneficio', 'por_que_combina'):
            if ev.get(campo):
                destaques.append(ev[campo])

        novos.append({
            'id': molde['id'],
            'nome': molde['nome'],
            'sinal': molde['sinal'],
            'nota_extra': ('Imagem da galeria da PDP do Mercado Livre, sem licença publicitária '
                           'confirmada; lacuna declarada. Preço lido na PDP em 07/12/2026 09h40 (-03), '
                           'relido pela Ofertas. Coleção cozinha-eletro-2026-12-07.'),
            'video': None,
            'ofertas': [oferta],
            'imagens': [ev.get('img') or ''],
            'categoria': molde['categoria'],
            'marca': molde['marca'],
            'avaliacoes': (ev.get('evidencia') or {}).get('avaliacoes') or 0,
            'nota': (ev.get('evidencia') or {}).get('nota'),
            'vendedor': ev.get('vendedor') or 'Mercado Livre',
            'destaques': destaques,
            'avaliacoesTexto': [],
            'videos': [],
            'capturadoEm': ISO,
            'onda': ONDA,
            'colecao': 'cozinha-eletro-2026-12-07',
            'ficha': ficha,
        })
    return novos


def card(p):
    return ('<a class="card" href="p/{id}/">\n'
            '  <div class="pic">\n'
            '    <img src="{img}" alt="{nome}" width="104" height="104" loading="lazy" decoding="async">\n'
            '  </div>\n'
            '  <div class="info">\n'
            '    <div class="pills">\n'
            '      <span class="pill ml">Mercado Livre</span>\n'
            '    </div>\n'
            '    <p class="tit">{nome}</p>\n'
            '    <p class="sig">{sinal}</p>\n'
            '    <div class="row"><span class="pr">{pr}</span><span class="btn">Ver ficha</span></div>\n'
            '  </div>\n'
            '</a>\n').format(id=p['id'], img=p['imagens'][0], nome=html_escape(p['nome']),
                             sinal=html_escape(p['sinal']), pr=p['ofertas'][0]['preco'])


def html_escape(t):
    return (t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def main(conferir=False):
    with open(os.path.join(BASE, 'data.js'), encoding='utf-8') as f:
        bruto = f.read()
    lista = json.loads(bruto[bruto.index('['):bruto.rindex(']') + 1])
    existentes = {p['id'] for p in lista}
    novos = [p for p in montar() if p['id'] not in existentes]
    print('produtos novos a inserir:', len(novos))
    for p in novos:
        print('  ', p['id'], '|', p['ofertas'][0]['preco'], '|', p['ofertas'][0]['anuncio'])
    if conferir or not novos:
        return

    lista.extend(novos)
    with open(os.path.join(BASE, 'data.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('window.PRODUTOS = ' + json.dumps(lista, ensure_ascii=False) + ';\n')

    for arq in ('index.html', 'galeria.html'):
        caminho = os.path.join(BASE, arq)
        with open(caminho, encoding='utf-8') as f:
            html = f.read()
        antes = html
        novos_cards = ''.join(card(p) for p in novos if 'href="p/%s/"' % p['id'] not in html)
        if novos_cards:
            fim = html.rfind('</a>') + 4          # fim do ultimo card do grid
            html = html[:fim] + '\n' + novos_cards + html[fim:]
        # rodape: total e data do build
        html = re.sub(r'<strong>\d+ produtos</strong>', '<strong>%d produtos</strong>' % len(lista), html, count=1)
        html = html.replace('em 06/12/2026. Cada anuncio', 'em 07/12/2026. Cada anuncio')
        if html != antes:
            with open(caminho, 'w', encoding='utf-8', newline='\n') as f:
                f.write(html)
            print(arq, 'recebeu os cards e o total do rodape')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main('--conferir' in sys.argv)
