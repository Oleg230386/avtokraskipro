"""Собирает черновик (одностраничную версию для артефакта Claude) в site/ из build/data.json и build/templates.html."""
import json, os, gzip, base64
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'build'); SITE = os.path.join(ROOT, 'site')
D = json.load(open(B + '/data.json', encoding='utf8'))
T = open(B + '/templates.html', encoding='utf8').read()
import re
T = re.sub(r' download="[^"]*"', '', T.replace('href="/docs/sovety/', 'href="docs/sovety/'))  # PDF статей в черновике лежат в docs/sovety/
js = open(B + '/draft_app.js', encoding='utf8').read()
J = lambda v: json.dumps(v, ensure_ascii=False)
for k in ('IM', 'NAV', 'FOOT', 'ATT', 'TOP', 'CD'):
    js = js.replace('/*@%s@*/' % k, J(D[k]), 1)
js = open(B + '/tdv.js', encoding='utf8').read() + '\n' + open(B + '/lb.js', encoding='utf8').read() + '\n' + js  # просмотр техкарт — первым, чтобы «назад» закрывал техкарту, а не окно товара
js += '\n' + open(B + '/cart.js', encoding='utf8').read()  # корзина
js += '\n' + open(B + '/gal.js', encoding='utf8').read()  # галерея фото
KK = json.load(open(B + '/kk.json', encoding='utf8')); KK['t'].update(json.load(open(B + '/kk_products.json', encoding='utf8')))  # + названия и описания товаров
js += '\nwindow.KK=' + json.dumps(KK, ensure_ascii=False, separators=(',', ':')) + ';\n' + open(B + '/i18n.js', encoding='utf8').read()  # язык РУС | ҚАЗ
# Большие фото для просмотра на весь экран: пакеты site_big/b<N>.json (~0,6 МБ), в артефакте — img/big/b<N>.json.
# Какой ключ в каком пакете — window.BIGI в черновике (lb.js). В git пакеты не хранятся (собираются из build/big/).
BIGD = os.path.join(ROOT, 'site_big'); os.makedirs(BIGD, exist_ok=True)
_bf = sorted(f for f in os.listdir(B + '/big') if f.endswith('.webp'))
# 04.12.2026: раскладка по пакетам закреплена в build/big_packs.json (ключ → номер пакета), чтобы новое фото
# не сдвигало все пакеты (раньше при сортировке по алфавиту менялись почти все пакеты и их приходилось перезаливать).
# Новые ключи дописываются в последний пакет (или в новый, если последний полон).
_PF = os.path.join(B, 'big_packs.json')
_PM = json.load(open(_PF)) if os.path.exists(_PF) else {}
_dat = {f[:-5]: 'data:image/webp;base64,' + base64.b64encode(open(B + '/big/' + f, 'rb').read()).decode() for f in _bf}
BIGI = {k: n for k, n in _PM.items() if k in _dat}
if not BIGI and not _PM:  # первый запуск — старая раскладка по алфавиту
    sz, n = 0, 0
    for k in sorted(_dat):
        if sz and sz + len(_dat[k]) > 650000: n += 1; sz = 0
        BIGI[k] = n; sz += len(_dat[k])
_np = max(BIGI.values()) + 1 if BIGI else 1
packs = [{} for _ in range(_np)]
for k, n in BIGI.items(): packs[n][k] = _dat[k]
for k in sorted(_dat):
    if k in BIGI: continue
    if sum(len(v) for v in packs[-1].values()) + len(_dat[k]) > 650000 and packs[-1]: packs.append({})
    packs[-1][k] = _dat[k]; BIGI[k] = len(packs) - 1
packs = [dict(sorted(pk.items())) for pk in packs]
BIGI = dict(sorted(BIGI.items()))
json.dump(BIGI, open(_PF, 'w'), separators=(',', ':'))
for n, pk in enumerate(packs):
    p = os.path.join(BIGD, 'b%d.json' % n); s_ = json.dumps(pk, separators=(',', ':'))
    if not os.path.exists(p) or open(p).read() != s_: open(p, 'w').write(s_)
for f in os.listdir(BIGD):
    if f.startswith('b') and int(f[1:-5]) >= len(packs): os.remove(os.path.join(BIGD, f))
js = 'window.BIGI=' + json.dumps(BIGI, separators=(',', ':')) + ';\n' + js
# 04.12.2026: доп. фото и картинки (site/img/sx-*.json) в черновике тоже собраны в пакеты site_sx/xp<N>.json
# (в артефакте img/sxp<N>.json): артефакт держит максимум 512 файлов. Раскладка закреплена в build/sx_packs.json,
# новые ключи дописываются в последний пакет. Карта ключ→пакет — window.SXI (draft_app.js, ldImg).
SXD = os.path.join(ROOT, 'site_sx'); os.makedirs(SXD, exist_ok=True)
_SF = os.path.join(B, 'sx_packs.json')
_SM = json.load(open(_SF)) if os.path.exists(_SF) else {}
_sx = {}
for f in sorted(os.listdir(os.path.join(ROOT, 'site', 'img'))):
    if f.startswith('sx-') and f.endswith('.json'):
        _sx.update(json.load(open(os.path.join(ROOT, 'site', 'img', f))))
SXI = {k: n for k, n in _SM.items() if k in _sx}
spk = [{} for _ in range(max(SXI.values()) + 1 if SXI else 1)]
for k, n in SXI.items(): spk[n][k] = _sx[k]
for k in sorted(_sx):
    if k in SXI: continue
    if spk[-1] and sum(len(v) for v in spk[-1].values()) + len(_sx[k]) > 650000: spk.append({})
    spk[-1][k] = _sx[k]; SXI[k] = len(spk) - 1
SXI = dict(sorted(SXI.items()))
json.dump(SXI, open(_SF, 'w'), separators=(',', ':'))
for n, pk in enumerate(spk):
    p_ = os.path.join(SXD, 'xp%d.json' % n); s_ = json.dumps(dict(sorted(pk.items())), separators=(',', ':'))
    if not os.path.exists(p_) or open(p_).read() != s_: open(p_, 'w').write(s_)
for f in os.listdir(SXD):
    if f.startswith('xp') and int(f[2:-5]) >= len(spk): os.remove(os.path.join(SXD, f))
js = 'window.SXI=' + json.dumps(SXI, separators=(',', ':')) + ';\n' + js
print('sx packs', len(spk), len(SXI))
print('big packs', len(packs), len(BIGI))
# Страницы переводных техкарт (build/tds_ru) в черновике: в артефакте мало места под файлы, поэтому webp-страницы
# собираются в пакеты site_docs/t<N>.json (в артефакте docs/t<N>.json), карта страница→пакет — window.TDP (tdv.js).
TDD = os.path.join(ROOT, 'site_docs'); os.makedirs(TDD, exist_ok=True)
_tn = sorted(set(v['pdf'][:-4] for v in json.load(open(B + '/tds_ru/docs.json', encoding='utf8')).values()))
_tf = sorted(f for f in os.listdir(B + '/docs') if f.endswith('.webp') and f.rsplit('-', 1)[0] in _tn)
# остальные техкарты (не из tds_ru) — тоже в пакеты, после переводных (чтобы освободить файлы в артефакте, 25.11.2026)
_tf += sorted(f for f in os.listdir(B + '/docs') if f.endswith('.webp') and f.rsplit('-', 1)[0] not in _tn)
tpk, TDP, tsz = [{}], {}, 0
for f in _tf:
    d = 'data:image/webp;base64,' + base64.b64encode(open(B + '/docs/' + f, 'rb').read()).decode()
    if tsz and tsz + len(d) > 650000: tpk.append({}); tsz = 0
    tpk[-1][f] = d; tsz += len(d); TDP[f] = len(tpk) - 1
for n, pk in enumerate(tpk):
    p_ = os.path.join(TDD, 't%d.json' % n); s_ = json.dumps(pk, separators=(',', ':'))
    if not os.path.exists(p_) or open(p_).read() != s_: open(p_, 'w').write(s_)
for f in os.listdir(TDD):
    if f.startswith('t') and int(f[1:-5]) >= len(tpk): os.remove(os.path.join(TDD, f))
js = 'window.TDP=' + json.dumps(TDP, separators=(',', ':')) + ';\n' + js
print('tds packs', len(tpk), len(TDP))
app = T + '\x00' + js
open(SITE + '/app.txt', 'w', encoding='utf8').write(app)
z = base64.b64encode(gzip.compress(app.encode('utf8'), 9, mtime=0)).decode()
shell = open(B + '/draft_shell.html', encoding='utf8').read()
open(SITE + '/index.html', 'w', encoding='utf8').write(shell.replace('/*@D@*/', z, 1))
print('draft ok', len(app))
