import json, re, os, sys, io, base64, html, shutil, glob, urllib.parse, datetime

# Google Analytics (счётчик посещаемости) + события-заявки: WhatsApp, корзина
GA_ID = 'G-YW5ERFQ46T'
GA = ('<script async src="https://www.googletagmanager.com/gtag/js?id=%s"></script>'
      '<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}gtag("js",new Date());gtag("config","%s");'
      'document.addEventListener("click",function(e){var t=e.target.closest&&e.target.closest("a,button");if(!t)return;'
      'var h=t.getAttribute("href")||"",n;'
      'if(t.id==="csend")n="cart_send";else if(t.classList.contains("cadd"))n="add_to_cart_click";'
      'else if(/wa\\.me|whatsapp/i.test(h))n=/77074231516/.test(h)?"colorist_click":"whatsapp_click";'
      'else if(/^tel:/.test(h))n="phone_click";else if(/instagram\\.com/.test(h))n="instagram_click";'
      'if(n)gtag("event",n,{link_url:h,page_path:location.pathname})},true);</script>') % (GA_ID, GA_ID)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
B = os.path.join(ROOT, 'build')
OUT = os.environ.get('OUT') or os.path.join(ROOT, 'static')
DOMAIN = 'https://avtokraskipro.kz'
WA = '77771187355'

shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT + '/img', exist_ok=True)
os.makedirs(OUT + '/assets', exist_ok=True)

D = json.load(open(B + '/data.json', encoding='utf8'))
CD, NAV, FOOT, TOP, ATT = D['CD'], D['NAV'], D['FOOT'], D['TOP'], D['ATT']
T = open(B + '/templates.html', encoding='utf8').read()

# ---------- images ----------
IV = {}  # метка версии каждой картинки: новое фото = новый адрес, телефоны сразу берут его
def save_img(k, uri):
    head, b64 = uri.split(',', 1)
    assert 'webp' in head, (k, head)
    raw = base64.b64decode(b64)
    IV[k] = __import__('hashlib').md5(raw).hexdigest()[:8]
    open(f'{OUT}/img/{k}.webp', 'wb').write(raw)

for k, v in D['IM'].items():
    save_img(k, v)
for f in glob.glob(SITE + '/img/s*.json'):
    for k, v in json.load(open(f)).items():
        save_img(k, v)
print('images', len(os.listdir(OUT + '/img')))
# большие фото для просмотра на весь экран (/img/big/<ключ>.webp); нет большого — копия обычного
os.makedirs(OUT + '/img/big', exist_ok=True)
for f in glob.glob(SITE + '/img/s*.json'):
    if f.endswith('/si.json'): continue
    for k in json.load(open(f)):
        bp = B + '/big/' + k + '.webp'
        shutil.copy(bp if os.path.exists(bp) else f'{OUT}/img/{k}.webp', f'{OUT}/img/big/{k}.webp')

# ---------- helpers ----------
def path_of(pid):
    if pid in ('home', ''):
        return '/'
    if pid.startswith('brand-'):
        return '/brand/' + pid[6:] + '/'
    return '/' + pid.replace('.', '/') + '/'

def fix_links(s):
    return re.sub(r'href="#([a-z0-9.\-]+)"', lambda m: 'href="%s"' % path_of(m.group(1)), s)

def enc(t):
    return urllib.parse.quote(t, safe="-_.!~*'()")

def wa(t):
    return 'https://wa.me/' + WA + '?text=' + enc(t)

def strip_tags(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s))

def card_html(c):
    """Fill WhatsApp link and real image path into a card."""
    t = strip_tags(re.search(r'<h2>(.*?)</h2>', c, re.S).group(1))
    m = re.search(r'<p class="sub">(.*?)</p>', c, re.S)
    sb = strip_tags(m.group(1)) if m else ''
    k = re.match(r'^Код: (.*?)(?:\. Фасовка:.*)?$', sb)
    cd = k.group(1) if k else None
    nm = t[len(cd) + 3:] if cd and t.startswith(cd + ' · ') else (t.rsplit(' · ', 1)[0] if cd and ' · ' in t and t.endswith(cd) else t)
    w = 'Здравствуйте! Интересует товар: ' + nm + (' (код ' + cd + ')' if cd else '') + '. Подскажите цену и наличие.'
    c = c.replace('<a class="btn wa"></a>',
                  '<a class="btn wa" href="%s" target="_blank" rel="noopener">%s</a>' % (html.escape(wa(w)), ATT))
    c = re.sub(r'<img class="ph" data-img="([^"]+)"', r'<img class="ph" src="/img/\1.webp" decoding="async"', c)
    return c

def imgs(s, eager=()):
    def r(m):
        k = m.group(1)
        lazy = '' if k in eager else ' loading="lazy"'
        return '<img src="/img/%s.webp"%s' % (k, lazy)
    return re.sub(r'<img data-img="([^"]+)"', r, s)

CSS = ''
h = open(SITE + '/index.html', encoding='utf8').read()
CSS = '\n'.join(re.findall(r'<style>(.*?)</style>', h[:h.find('<script>var D=')], re.S))
PP_CSS = ''.join(r.replace('#pv .pvw', '.pp.pvw').replace('#pv ', '.pp ') for r in re.findall(r'#pv [^{}]*\{[^}]*\}', CSS))
PP_CSS += ('.pp.pvw{padding-top:4px}.pp .pvb{text-decoration:none}.pp .gal{margin:0 0 4px}.pp .gal .gtr{border-radius:8px;border:1px solid var(--line,#ddd);background:#fff}'
           '.pp .gal .gtr>img{display:block;width:100%;height:auto;max-height:70vh;aspect-ratio:1;object-fit:contain;background:#fff}.pp .pvi{height:auto}.pp .gal .ga{width:42px;height:42px;font-size:28px}'
           '.pp .cbx{margin:0 0 10px}.pp .cadd{font-size:17px;min-height:48px}.pp .cstep{min-height:48px}.card h2 a.pl{color:inherit;text-decoration:none}')
CSS += '\n' + PP_CSS
open(OUT + '/assets/site.css', 'w', encoding='utf8').write(CSS)

# ---------- home slider ----------
def slider():
    ids = []
    for code in TOP:
        for i, c in enumerate(CD):
            m = re.search(r'<h2>([\s\S]*?)</h2>', c)
            if m and (m.group(1).startswith(code + ' · ') or m.group(1) == code or (' · ' in m.group(1) and (m.group(1).endswith(' · ' + code) or m.group(1).endswith(' ' + code)))):
                ids.append(i); break
    h = ('<a class="hs-brand" href="/"><img src="/img/ig-av.webp" alt="" width="32" height="32">'
         '<b>AVTOKRASKI<span>_PRO</span></b><small>· популярные товары</small></a><div class="hs-vp"><div class="hs-tr">')
    h += ('<a class="hs-it hs-kurs" href="#kurs-kolorista" aria-label="Курс «Колорист с нуля до сотни» — обучение колористике">'
          '<img src="/img/art-kolorist-s.webp" alt="Курс «Колорист с нуля до сотни»" width="300" height="300"></a>')  # промо курса — всегда первый слайд
    cards = {}
    for n, i in enumerate(ids):
        m = re.search(r'data-hs="([^"]+)"', CD[i]) or re.search(r'data-img="([^"]+)"', CD[i]); t = re.search(r'<h2>([\s\S]*?)</h2>', CD[i])  # data-hs — отдельная картинка для слайдера
        if not m: continue
        alt = t.group(1) if t else ''
        src = ('src="/img/%s.webp"' % m.group(1)) if n < 4 else ('data-img="%s"' % m.group(1))
        im = '<img %s alt="%s" width="300" height="300">' % (src, alt)
        if i in PP:  # настоящая ссылка на страницу товара (для поиска); клик по-прежнему открывает окно
            im = '<a class="hs-a" href="/tovar/%s/" tabindex="-1" style="display:block">%s</a>' % (PP[i], im)
        h += '<div class="hs-it" data-i="%d" role="button" tabindex="0" aria-label="%s">%s</div>' % (i, alt, im)
        cards[i] = card_html(CD[i], i)
    h += ('</div></div><div class="hs-nav"><button type="button" class="hs-prev" aria-label="Назад">‹</button>'
          '<button type="button" class="hs-next" aria-label="Вперёд">›</button></div><div class="hs-bar"></div>')
    return h, cards

# ---------- titles / descriptions ----------
def pl(n):
    n = int(n); a, b = n % 10, n % 100
    w = 'позиция' if a == 1 and b != 11 else ('позиции' if 2 <= a <= 4 and not 12 <= b <= 14 else 'позиций')
    return '%d %s' % (n, w)

# Другие варианты написания (для поиска): начало кода -> строка
AKA = [
    ('LHR15V', 'RUPES BigFoot LHR15 Mark V, Rupes Mark 5, Рупес Марк 5, Rupes LHR15V, LHR15 Mark 5, Rupes BigFoot 15'),
    ('LHR21V', 'RUPES BigFoot LHR21 Mark V, Rupes Mark 5 21, Рупес Марк 5 21 мм, Rupes LHR21V, Rupes BigFoot 21'),
    ('LHR15III', 'RUPES BigFoot LHR15 Mark III, Rupes Mark 3, Рупес Марк 3, Rupes LHR15 III'),
    ('LHR21III', 'RUPES BigFoot LHR21 Mark III, Rupes Mark 3 21, Рупес Марк 3 21 мм, Rupes LHR21 III'),
    ('LHR15/', 'RUPES BigFoot LHR15ES, Rupes Mark 1, Рупес Марк 1, Rupes BigFoot 15'),
    ('LHR21/', 'RUPES BigFoot LHR21ES, Rupes Mark 1 21, Рупес Марк 1 21 мм, Rupes BigFoot 21'),
    ('LHR75', 'RUPES BigFoot Mini LHR75, Rupes Mini, Рупес Мини 75, Rupes LHR75E'),
    ('LHR12', 'RUPES BigFoot LHR12, Rupes 12 мм, Рупес LHR12'),
    ('LHR19E', 'RUPES LH19E, Rupes роторная машинка, Рупес роторка, Rupes LHR19E'),
    ('HLR15', 'RUPES BigFoot iBrid HLR15, Rupes iBrid 15, Рупес Айбрид, аккумуляторный Рупес'),
    ('HLR21', 'RUPES BigFoot iBrid HLR21, Rupes iBrid 21, Рупес Айбрид 21, аккумуляторный Рупес'),
    ('HLR75', 'RUPES iBrid HLR75, Rupes iBrid Mini, Рупес Айбрид Мини'),
    ('HR81', 'RUPES iBrid Nano HR81, Rupes Nano, Рупес Нано'),
    ('LK900', 'RUPES Mille LK900E, Rupes Mille, Рупес Милле'),
]
def aka_for(code, brand):
    c = (code or '').strip()
    for k, v in AKA:
        if c.upper().startswith(k.upper()):
            if '/LUX' in c.upper(): v += ', комплектация LUX (Deluxe, DLX)'
            elif '/STD' in c.upper(): v += ', комплектация STD (только машинка)'
            return v
    return ''

def meta_for(pid, h1, count, chips):
    city = 'Астана'
    if pid == 'home':
        return ('Автокраски PRO (Avtokraski_Pro) — автокраски, лаки, грунты и материалы для кузовного ремонта в Астане',
                'Магазин автокрасок в Астане: лаки, грунты, шпатлёвки, абразивы, краскопульты PPG, U-POL, RANAL, Norton. '
                'Подбор краски по коду цвета. Доставка по Казахстану и СНГ, Kaspi Red и рассрочка.')
    if pid == 'o-kompanii':
        return ('О компании «Автокраски PRO» (Avtokraski_Pro) — автокраски и материалы для кузовного ремонта в Астане',
                '«Автокраски PRO» (avtokraskipro.kz) — магазин автокрасок в Астане: более 1000 позиций PPG, U-POL, RANAL, Norton, RUPES. Официальный дистрибьютор, подбор краски по коду, доставка по Казахстану и СНГ.')
    if pid == 'kurs-kolorista':
        return ('Обучение колористике с нуля в Астане — курс «Колорист с нуля до сотни» за 14 дней | Автокраски PRO',
                'Курс колориста с нуля в Астане: 14 дней в действующей колерной на реальных красках. Подбор цвета, картотека, спектрофотометр, анализ краски. Экзамен, сертификат, гарантия результата и 6 месяцев технической поддержки.')
    if pid == 'podbor-avtoemali':
        return ('Подбор автоэмали в Астане по коду цвета и спектрофотометром — 1 500 ₸ | Автокраски PRO',
                'Подбор автомобильной краски в Астане: по коду цвета, образцу и спектрофотометром, подбор в стык. Металлик, перламутр. Подбор 1 500 ₸, от 100 мл, заправка в баллончики. ул. Талапкерская, 24А, без выходных.')
    if pid == 'optom':
        return ('Автокраски и материалы оптом для СТО и малярных цехов — Астана, Казахстан | Автокраски PRO',
                'Оптовые цены на автокраски, лаки, грунты, абразивы и оборудование PPG, U-POL, RANAL, RUPES, Walcom — индивидуально. Дистрибьютор, комплектация мастерских, доставка по Казахстану и СНГ.')
    if pid == 'sovety':
        return ('Полезные советы по покраске авто — Автокраски PRO, Астана',
                'Советы от Avtokraski_Pro: как подобрать и настроить краскопульт, выбрать дюзу под базу, лак и грунт, как выбрать полировальную машинку — роторную или эксцентриковую, чем отличаются лаки MS, HS и UHS/VHS, как выбрать автомобильную шпатлёвку, как красить авто зимой в холодном гараже, сколько нужно защитного покрытия Raptor.')
    if pid == 'sovety.pokraska-zimoy':
        return ('Покраска авто зимой в холодном гараже: при какой температуре можно красить, разбавитель, сушка | Автокраски PRO',
                'Можно ли красить машину зимой: минимальная температура металла и материалов, прогрев гаража и кузова, быстрый разбавитель PPG D808 и U-POL S2044, паузы между слоями, сушка без помутнения лака. Советы Avtokraski_Pro, Астана.')
    if pid == 'sovety.gradacii-shlifovki':
        return ('Соблюдение градаций при шлифовке и выбор шлифовального инструмента: P80 → P240, ход 3/6/9 мм | Автокраски PRO',
                'Почему нельзя прыгать с P80 на P240 и грунтовать по крупной риске: просадка рисок, правило шага 100 единиц. Ход эксцентрика 3, 6, 9 мм — шлифмашинки RUPES и абразивы Norton Cyclonic на каждый этап. Астана.')
    if pid == 'sovety.raptor-skolko-nuzhno':
        return ('U-POL Raptor: сколько нужно на пороги, кузов пикапа, Land Cruiser — расход и цены | Автокраски PRO',
                'Сколько защитного покрытия U-POL Raptor нужно на пороги, кузов пикапа и Land Cruiser. Расход и шагрень, аэрозоль 1K или 2K, пистолеты GUN/VN и GUN/1, цены в Астане.')
    if pid == 'sovety.vybor-shpatlevki':
        return ('Как выбрать шпатлёвку для авто: виды и для чего каждая нужна (U-POL) | Автокраски PRO',
                'Какую автомобильную шпатлёвку выбрать: со стекловолокном, алюминиевая, карбоновая, универсальная, доводочная, облегчённая, для пластика и жидкая. Порядок слоёв, таблица выбора, шпатлёвки U-POL. Астана.')
    if pid == 'sovety.laki-ms-hs-uhs-vhs':
        return ('Лаки MS, HS, UHS/VHS и быстрые лаки: что такое сухой остаток и какой лак выбрать | Автокраски PRO',
                'Чем отличаются лаки MS, HS, UHS и VHS, что такое сухой остаток и VOC, сколько слоёв наносить, где какой лак применять. Плюсы и минусы быстрых лаков. Советы Avtokraski_Pro, Астана.')
    if pid == 'sovety.vybor-polirovalnoy-mashinki':
        return ('Как выбрать полировальную машинку: роторная или эксцентриковая (RUPES LH19E и LHR15 Mark V) | Автокраски PRO',
                'Чем роторная полировальная машинка отличается от эксцентриковой (DA): скорость, риск прожига, голограммы. Ход 12/15/21 мм, круги и пасты RUPES по цветам, советы по полировке.')
    if pid == 'sovety.nastroyka-kraskopulta':
        return ('Как настроить краскопульт: выбор дюзы, давление, факел, мойка Walcom и Anest Iwata | Автокраски PRO',
                'Какую дюзу выбрать под базу (1.3), лак (1.4), грунт (1.7), жидкую шпатлёвку и Raptor (2.0–2.5). Давление, ширина факела, подача краски и правильная мойка краскопультов Walcom и Anest Iwata.')
    brands = ', '.join(chips[:5])
    if pid.startswith('brand-'):
        secs = ', '.join(c.lower() for c in chips[:4])
        return ('%s — каталог и цены в Астане | Автокраски PRO' % h1,
                '%s в Астане: %s%s. Цены в тенге, наличие и консультация в WhatsApp, доставка по Казахстану и СНГ.'
                % (h1, pl(count), (' — ' + secs) if secs else ''))
    if '.' in pid:
        return ('%s — цены и наличие в Астане | Автокраски PRO' % h1,
                '%s в Астане: %s с ценами в тенге и фасовкой. Узнать наличие в WhatsApp, доставка по Казахстану и СНГ.'
                % (h1, pl(count)))
    return ('%s — купить в Астане, цены | Автокраски PRO' % h1,
            '%s в Астане%s: %s с ценами и фасовкой. Подбор и консультация в WhatsApp, доставка по Казахстану и СНГ.'
            % (h1, (' — ' + brands) if brands else '', pl(count)))

LD_HOME = {
    "@context": "https://schema.org", "@type": "AutoPartsStore", "name": "Автокраски PRO", "alternateName": ["Avtokraski_Pro", "AvtokraskiPro", "Автокраски Про", "avtokraskipro.kz"],
    "url": DOMAIN + "/", "logo": DOMAIN + "/img/logo.webp", "image": DOMAIN + "/img/logo.webp",
    "telephone": "+77771187355",
    "address": {"@type": "PostalAddress", "streetAddress": "ул. Талапкерская, 24А, 2 этаж",
                "addressLocality": "Астана", "postalCode": "Z11A2Y1", "addressCountry": "KZ"},
    "geo": {"@type": "GeoCoordinates", "latitude": 51.184465, "longitude": 71.373093},
    "hasMap": "https://2gis.kz/astana/firm/70000001075168468",
    "openingHoursSpecification": [
        {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "opens": "09:00", "closes": "19:00"},
        {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Saturday", "Sunday"], "opens": "10:00", "closes": "18:00"}],
    "areaServed": ["Казахстан"], "sameAs": ["https://www.instagram.com/avtokraski_pro/"],
    "description": "Автокраски, лаки, грунты, абразивы и оборудование для кузовного ремонта в Астане."
}

import hashlib
APP_JS = open(B + '/tdv.js', encoding='utf8').read() + '\n' + open(B + '/lb.js', encoding='utf8').read() + '\n' + open(B + '/app.js', encoding='utf8').read() + '\n' + open(B + '/cart.js', encoding='utf8').read() + '\n' + open(B + '/gal.js', encoding='utf8').read() + '\n' + open(B + '/i18n.js', encoding='utf8').read()  # сайт + корзина + галерея фото
CARDS_VER = hashlib.md5(open(SITE + '/app.txt', 'rb').read()).hexdigest()[:8]
APP_JS = APP_JS.replace('/assets/cards.js?v=1', '/assets/cards.js?v=' + CARDS_VER)
_kk = json.load(open(B + '/kk.json', encoding='utf8')); _kk['t'].update(json.load(open(B + '/kk_products.json', encoding='utf8')))  # + названия и описания товаров
KK_JSON = json.dumps(_kk, ensure_ascii=False, separators=(',', ':'))  # казахский словарь, грузится только при выборе ҚАЗ
APP_JS = APP_JS.replace('/assets/kk.json?v=1', '/assets/kk.json?v=' + hashlib.md5(KK_JSON.encode('utf8')).hexdigest()[:8])
open(OUT + '/assets/kk.json', 'w', encoding='utf8').write(KK_JSON)
# язык: если выбран казахский — прячем страницу до перевода (без мигания русского текста), максимум 2.5 с
LNG_HEAD = ('<script>try{if(localStorage.getItem("akp_lang")==="kk"){var d=document.documentElement;d.lang="kk";d.className+=" kkp";'
            'setTimeout(function(){d.classList.remove("kkp")},2500)}}catch(e){}</script><style>html.kkp body{opacity:0}</style>')
APP_JS_VER = hashlib.md5((CSS + APP_JS).encode('utf8')).hexdigest()[:8]  # меняется при любой правке оформления/скрипта — телефоны сразу берут новое

def page(pid, title_t, body):
    body = body
    # nav
    def navr(m):
        c = m.group(1); h_ = NAV
        if c: h_ = h_.replace('href="#%s">' % c, 'href="#%s" aria-current="page">' % c)
        return h_
    body = re.sub(r'<div data-nav="([^"]*)"></div>', navr, body)
    body = body.replace('<footer data-f></footer>', '<footer>' + FOOT + '</footer>')
    hs_cards = {}
    def fill(m):
        ids = [int(x) for x in m.group(2).split(',') if x]
        return m.group(1) + ''.join(card_html(CD[i]) for i in ids) + '</main>'
    body = re.sub(r'(<main class="grid" data-c="([0-9,]*)">)</main>', lambda m: m.group(1).replace(' data-c="%s"' % m.group(2), '') + ''.join(card_html(CD[int(i)], int(i)) for i in m.group(2).split(',') if i) + '</main>', body)
    if 'id="hs"' in body:
        sh, hs_cards = slider()
        body = body.replace('<div class="hs" id="hs" aria-roledescription="carousel" aria-label="Популярные товары"></div>',
                            '<div class="hs" id="hs" aria-roledescription="carousel" aria-label="Популярные товары">' + sh + '</div>')
    body = imgs(body, eager=('logo', 'ig-av', 'kaspi-red'))
    body = fix_links(body)
    # counts / meta
    h1m = re.search(r'<h1[^>]*>(.*?)</h1>', body, re.S)
    h1 = strip_tags(h1m.group(1)).strip() if h1m else 'Avtokraski_Pro'
    cm = re.search(r'id="cnt">Всего: (\d+)', body)
    count = cm.group(1) if cm else str(body.count('class="card"'))
    if count == '0':
        count = str(sum(int(x) for x in re.findall(r'<a class="tile" href="[^"]*"><b>[^<]*</b><span>(\d+)', body)))
    chips = [strip_tags(re.sub(r'<span>.*?</span>', '', x)) for x in re.findall(r'<a class="chip" href="/[^"]*"(?: aria-pressed="true")?>(.*?)</a>', (body.split('</h1>',1)[-1].split('<main')[0] if '</h1>' in body else ''))]
    chips = [c for c in chips if c and c != 'Все' and not c.startswith('Поиск')]
    nav_names = set(strip_tags(x) for x in re.findall(r'<img[^>]*class="cic"[^>]*>([^<]*)</a>', NAV))
    if not pid.startswith('brand-'):
        chips = [c for c in chips if c not in nav_names]
    title, desc = meta_for(pid, h1, count, chips)
    url = DOMAIN + path_of(pid)
    ld = ''
    if pid == 'home':
        ld = '<script type="application/ld+json">%s</script>' % json.dumps(LD_HOME, ensure_ascii=False)
    else:
        crumbs = re.search(r'<nav class="bc"[^>]*>(.*?)</nav>', body, re.S)
        if crumbs:
            items = []
            parts = re.findall(r'<a href="([^"]+)">(.*?)</a>', crumbs.group(1))
            for n, (hr, nm) in enumerate(parts):
                items.append({"@type": "ListItem", "position": n + 1, "name": strip_tags(nm), "item": DOMAIN + hr})
            items.append({"@type": "ListItem", "position": len(items) + 1, "name": h1, "item": url})
            ld = '<script type="application/ld+json">%s</script>' % json.dumps(
                {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}, ensure_ascii=False)
    faq = [{"@type": "Question", "name": strip_tags(q_), "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a_)}}
           for q_, a_ in re.findall(r'<details class="faq"><summary>(.*?)</summary><p>(.*?)</p></details>', body, re.S)]
    if faq:  # блоки «Частые вопросы» (главная, статьи) → разметка FAQPage
        ld += '<script type="application/ld+json">%s</script>' % json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": faq}, ensure_ascii=False)
    if pid.startswith('sovety.'):  # статья — разметка Article для поиска
        ld += '<script type="application/ld+json">%s</script>' % json.dumps(
            {"@context": "https://schema.org", "@type": "Article", "headline": h1[:110], "description": desc, "url": url,
             "inLanguage": "ru", "image": DOMAIN + ("/img/p0677.webp" if "zimoy" in pid else "/img/raptor-rlb-box.webp" if "raptor" in pid else "/img/p0093.webp" if "shpatlev" in pid else "/img/rupes-lhr15v-3.webp" if "polirov" in pid else "/img/up-s2081.webp" if "laki" in pid else "/img/slimk-1.webp"),
             "author": {"@type": "Organization", "name": "Автокраски PRO"},
             "publisher": {"@type": "Organization", "name": "Автокраски PRO", "logo": {"@type": "ImageObject", "url": DOMAIN + "/img/logo.webp"}}}, ensure_ascii=False)
    hsc = ''
    if hs_cards:
        hsc = '<script>window.HSC=%s;</script>' % json.dumps({str(k): v for k, v in hs_cards.items()}, ensure_ascii=False).replace('</', '<\\/')
    doc = ('<!DOCTYPE html>\n<html lang="ru"><head><meta charset="utf-8">' + LNG_HEAD + GA +
           '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
           '<title>%s</title><meta name="description" content="%s"><link rel="canonical" href="%s">'
           '<meta property="og:type" content="website"><meta property="og:site_name" content="Автокраски PRO">'
           '<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:url" content="%s">'
           '<meta property="og:image" content="%s/img/logo.webp"><meta property="og:locale" content="ru_RU">'
           '<link rel="icon" href="/img/ig-av.webp" type="image/webp"><meta name="theme-color" content="#c8161d">'
           '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Barlow:wght@400;500;600&display=swap" media="print" onload="this.media=\'all\'">'
           '<link rel="stylesheet" href="/assets/site.css?v=%s">%s</head><body>\n<div id="app" class="pg">%s</div>%s'
           '<script src="/assets/app.js?v=%s" defer></script></body></html>\n') % (
        html.escape(title), html.escape(desc), url, html.escape(title), html.escape(desc), url, DOMAIN,
        APP_JS_VER, ld, body, hsc, APP_JS_VER)
    p = OUT + path_of(pid)
    os.makedirs(p, exist_ok=True)
    doc = re.sub(r'(/img/([\w\-]+)\.webp)"', lambda m: m.group(1) + ('?v=' + IV[m.group(2)] if m.group(2) in IV else '') + '"', doc)
    open(p + 'index.html', 'w', encoding='utf8').write(doc)
    return path_of(pid)


# ---------- страницы товаров /tovar/<slug>/ ----------
PP_SECTIONS = ('laki', 'grunty', 'aerozoli', 'shpatlevki', 'otverditeli', 'abrazivy', 'lenty', 'raspyliteli', 'raptor', 'avtohimiya', 'oborudovanie', 'prochee', 'emal', 'pechat-3d')  # разделы, для которых делаются отдельные страницы товаров
TR = dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя', ['a','b','v','g','d','e','e','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','sch','','y','','e','yu','ya']))
def slugify(t):
    t = t.lower()
    t = ''.join(TR.get(ch, ch) for ch in t)
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')
    if len(t) > 70:
        t = t[:70].rsplit('-', 1)[0]
    return t or 'tovar'

TPL = {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(r'<template data-p="([^"]*)" data-t="([^"]*)">(.*?)</template>', T, re.S)}
def tpl_ids(pid):
    if pid not in TPL: return []
    return [int(x) for l in re.findall(r'data-c="([0-9,]*)"', TPL[pid][1]) for x in l.split(',') if x]
def tpl_h1(pid):
    m = re.search(r'<h1[^>]*>(.*?)</h1>', TPL[pid][1], re.S)
    return strip_tags(m.group(1)).strip() if m else pid

def card_key(c):
    h2 = re.search(r'<h2>(.*?)</h2>', c, re.S).group(1)
    pr = (re.search(r'class="price">(.*?)</div>', c) or [None, ''])[1]
    return h2 + '|' + pr

_fz = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'slugs.json')
FROZEN = json.load(open(_fz, encoding='utf8')) if os.path.exists(_fz) else {}  # номер карточки -> адрес /tovar/<slug>/
PP = {}        # card index -> slug
PP_HOME = {}   # slug -> (card index, [(pid, name), ...] breadcrumbs)
_used = {}
for sec in PP_SECTIONS:
    subs = [p for p in TPL if p.startswith(sec + '.')]
    _all = []
    for p_ in [sec] + subs:
        for i in tpl_ids(p_):
            if i not in _all: _all.append(i)
    for i in _all:
        c = CD[i]
        if not c:
            continue
        k = card_key(c)
        if k in _used:
            PP[i] = _used[k]; continue
        if str(i) in FROZEN and FROZEN[str(i)] in PP_HOME:
            PP[i] = FROZEN[str(i)]; _used[k] = PP[i]; continue
        if str(i) in FROZEN:  # адрес страницы закреплён (22.11.2026: названия переставлены, адреса не меняются)
            sl = FROZEN[str(i)]
            _c = [p for p in subs if i in tpl_ids(p)]
            sub = min(_c, key=lambda p: len(tpl_ids(p))) if _c else None
            crumbs = [(sec, tpl_h1(sec))] + ([(sub, tpl_h1(sub))] if sub else [])
            PP[i] = sl; _used[k] = sl; PP_HOME[sl] = (i, crumbs); continue
        t = strip_tags(re.search(r'<h2>(.*?)</h2>', c, re.S).group(1))
        sl = slugify(t.replace(' (мирлон)', ''))  # «(мирлон)» в названии не меняет адрес страницы
        if sl in PP_HOME:  # то же название, другая фасовка — добавить фасовку в адрес
            fm_ = re.search(r'Фасовка:\s*(.*?)</p>', c)
            if fm_: sl = sl + '-' + slugify(strip_tags(fm_.group(1)))
        base = sl; n = 2
        while sl in PP_HOME:
            sl = '%s-%d' % (base, n); n += 1
        _c = [p for p in subs if i in tpl_ids(p)]
        sub = min(_c, key=lambda p: len(tpl_ids(p))) if _c else None  # самый точный подраздел
        crumbs = [(sec, tpl_h1(sec))] + ([(sub, tpl_h1(sub))] if sub else [])
        PP[i] = sl; _used[k] = sl; PP_HOME[sl] = (i, crumbs)
# та же карточка в других разделах тоже ведёт на страницу товара
for i, c in enumerate(CD):
    if c and i not in PP and str(i) in FROZEN and FROZEN[str(i)] in PP_HOME:
        PP[i] = FROZEN[str(i)]
    elif c and i not in PP and card_key(c) in _used:
        PP[i] = _used[card_key(c)]
if os.environ.get('DUMP_SLUGS'):
    json.dump({str(i): v for i, v in sorted(PP.items())}, open(_fz, 'w', encoding='utf8'), ensure_ascii=False, indent=0); sys.exit(0)

_card_html0 = card_html
def card_html(c, _i=None):
    c = _card_html0(c)
    if _i is not None and _i in PP:
        c = re.sub(r'<h2>(.*?)</h2>', lambda m: '<h2><a class="pl" href="/tovar/%s/">%s</a></h2>' % (PP[_i], m.group(1)), c, count=1, flags=re.S)
    return c

def _price_num(pr):
    d = re.sub(r'[^0-9]', '', pr)
    return d if d and d != '0' else None

def pp_tds(code):
    """Техническая информация + кнопка PDF на странице товара (данные — DOCS из build/app.js)."""
    k = None
    for d_ in PP_DOCS:
        if code.startswith(d_): k = d_
    if not k: return ''
    o = PP_DOCS[k]; e = html.escape
    h = '<div class="tds"><h3>Техническая информация</h3><p class="src">%s</p><dl>' % e(o['src'])
    h += ''.join('<dt>%s</dt><dd>%s</dd>' % (e(a), e(b)) for a, b in o['rows']) + '</dl>'
    if o.get('hard'):
        h += '<table><thead><tr><th>Температура</th><th>Отвердитель</th><th>Разбавитель</th></tr></thead><tbody>' + ''.join('<tr><td>%s</td><td>%s</td><td>%s</td></tr>' % tuple(map(e, r)) for r in o['hard']) + '</tbody></table>'
    return h + '<a class="btn doc" href="%s" data-pg="%d" target="_blank" rel="noopener">Открыть техническую карту (PDF)</a></div>' % (o['pdf'], o.get('pg', 1))
_dj = re.search(r'var DOCS=(\{.*\});$', open(B + '/app.js', encoding='utf8').read(), re.M).group(1)
PP_DOCS = json.loads(re.sub(r'([{,])(pdf|pg|src|rows|hard):', r'\1"\2":', _dj))

TIPB = re.search(r'<a class="tipb" href="#sovety.nastroyka-kraskopulta".*?</a>', T, re.S).group(0)  # кнопка «Полезные советы» (из шаблона раздела краскопультов)
TIPB2 = re.search(r'<a class="tipb" href="#sovety.vybor-polirovalnoy-mashinki".*?</a>', T, re.S).group(0)  # совет по полировальным машинкам
TIPB3 = re.search(r'<a class="tipb" href="#sovety.laki-ms-hs-uhs-vhs".*?</a>', T, re.S).group(0)  # совет по лакам
TIPB4 = re.search(r'<a class="tipb" href="#sovety.vybor-shpatlevki".*?</a>', T, re.S).group(0)  # совет по шпатлёвкам
TIPB5 = re.search(r'<a class="tipb" href="#sovety.raptor-skolko-nuzhno".*?</a>', T, re.S).group(0)  # совет по Raptor
TIPB6 = re.search(r'<a class="tipb" href="#sovety.gradacii-shlifovki".*?</a>', T, re.S).group(0)  # совет по градациям шлифовки
TIPB7 = re.search(r'<a class="tipb" href="#sovety.pokraska-zimoy".*?</a>', T, re.S).group(0)  # совет по покраске зимой

RELM = {"Краскопульты":["Лаки","Разбавители","Грунты","Ленты и маскировка","Абразивы","Прочие материалы"],"Лаки":["Разбавители","Краскопульты","Абразивы","Ленты и маскировка","Автохимия и полировка"],"Грунты":["Разбавители","Шпатлёвки","Абразивы","Краскопульты","Ленты и маскировка"],"Шпатлёвки":["Абразивы","Грунты","Прочие материалы","Ленты и маскировка"],"Разбавители":["Лаки","Грунты","Краскопульты","Ленты и маскировка"],"Абразивы":["Шпатлёвки","Грунты","Автохимия и полировка","Ленты и маскировка"],"Ленты и маскировка":["Абразивы","Лаки","Краскопульты","Прочие материалы"],"Аэрозоли":["Абразивы","Ленты и маскировка","Прочие материалы","Аэрозоли"],"Автохимия и полировка":["Автохимия и полировка","Абразивы","Оборудование"],"Оборудование":["Абразивы","Краскопульты","Оборудование","Ленты и маскировка","Автохимия и полировка"],"Прочие материалы":["Абразивы","Ленты и маскировка","Лаки","Разбавители"],"Эмаль для спецтехники и металлоконструкций":["Разбавители","Краскопульты","Грунты","Абразивы"],"Изделия на 3D-принтере":["Абразивы","Шпатлёвки","Оборудование","Прочие материалы"]}
import random as _rnd
def rel_block(i, cat, ti):
    cats = RELM.get(cat.strip()) or ["Абразивы", "Ленты и маскировка", "Лаки", "Разбавители"]
    pools = {}
    for j, c in enumerate(CD):
        if not c or j not in PP: continue
        t = (re.search(r'<div class="top">(.*?)</div>', c) or [None, None])[1]
        if t not in cats or 'data-img="' not in c or '₸' not in c: continue
        if strip_tags(re.search(r'<h2>(.*?)</h2>', c, re.S).group(1)).strip() == ti: continue
        pools.setdefault(t, []).append(j)
    r = _rnd.Random(i); out = []; seen = set(); k = 0; g = 0
    while len(out) < 8 and g < 300:
        g += 1; t = cats[k % len(cats)]; k += 1; p = pools.get(t)
        if not p: continue
        j = p.pop(r.randrange(len(p))); h = re.search(r'<h2>(.*?)</h2>', CD[j], re.S).group(1)
        if h in seen or PP[j] in [PP[x] for x in out]: continue
        seen.add(h); out.append(j)
    if not out: return ''
    e = html.escape; s = ''
    for j in out:
        c = CD[j]; gg = lambda rx: (re.search(rx, c, re.S) or [None, ''])[1]
        k_ = gg(r'data-img="([^"]+)"'); nm = strip_tags(gg(r'<h2>(.*?)</h2>')).strip()
        s += '<a class="relc" href="/tovar/%s/"><img data-img="%s" alt="%s" width="160" height="160" loading="lazy"><em>%s</em><b>%s</b><span>%s</span></a>' % (
            PP[j], k_, e(nm), e(strip_tags(gg(r'<div class="top">(.*?)</div>'))), e(nm), e(strip_tags(gg(r'<div class="price">(.*?)</div>')).strip()))
    return '<div class="rel"><h3>С этим товаром также ищут</h3><div class="relg">%s</div></div>' % s

def product_page(sl):
    i, crumbs = PP_HOME[sl]
    c = _card_html0(CD[i])
    g = lambda r: (re.search(r, c, re.S) or [None, ''])[1]
    ti = strip_tags(g(r'<h2>(.*?)</h2>')).strip()
    cat = strip_tags(g(r'<div class="top">(.*?)</div>')).strip()
    me = strip_tags(g(r'<p class="meta">(.*?)</p>')).strip()
    sb = strip_tags(g(r'<p class="sub">(.*?)</p>')).strip()
    ds = strip_tags(g(r'<p class="desc">(.*?)</p>')).strip()
    pr_html = g(r'<div class="price">(.*?)</div>')
    pr = strip_tags(pr_html).strip()
    wa_href = g(r'<a class="btn wa" href="([^"]+)"')
    km = re.search(r'Код:\s*(.*?)(?:\.\s*Фасовка:|\.?$)', sb); fm = re.search(r'Фасовка:\s*(.*)$', sb)
    code = km.group(1).strip() if km else ''
    if code and not re.search(r'[0-9A-Za-zА-Яа-я]', code):
        code = ''; km = None  # код скрыт звёздочками — не показывать
    brand = me.split(' · ')[0].strip() if me else ''
    e = html.escape
    rows = ''
    if me: rows += '<dt>Бренд / серия</dt><dd>%s</dd>' % e(me)
    if cat: rows += '<dt>Раздел</dt><dd>%s</dd>' % e(cat)
    if km: rows += '<dt>Код товара</dt><dd>%s</dd>' % e(code)
    if fm: rows += '<dt>Фасовка</dt><dd>%s</dd>' % e(fm.group(1).strip())
    # фото: галерея или одно фото
    gal = re.search(r'<div class="gal">.*?</button></div>', c, re.S)
    imgs_k = re.findall(r'src="/img/([\w\-]+)\.webp"', gal.group(0) if gal else g(r'(<img class="ph"[^>]*>)'))
    if gal:
        ph = re.sub(r'<img class="ph" ', '<img ', gal.group(0)).replace(' loading="lazy"', '')
    elif imgs_k:
        ph = '<img class="pvi" src="/img/%s.webp" alt="%s" width="600" height="600">' % (imgs_k[0], e(ti))
    else:
        ph = '<div class="pvn">Фото товара скоро появится</div>'
    back = crumbs[-1][0]
    bc = '<nav class="bc" aria-label="Путь"><a href="/">Главная</a>' + ''.join(' / <a href="%s">%s</a>' % (path_of(p), e(n)) for p, n in crumbs) + ' / ' + e(ti) + '</nav>'
    body = ('<div class="top-nav brandline"><a class="logo" href="/" aria-label="Avtokraski_Pro — на главную"><img data-img="logo" class="limg" alt="Avtokraski_Pro" width="220" height="56"></a><a class="abt" href="/o-kompanii/"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><circle cx="12" cy="7.5" r=".6" fill="currentColor"/></svg>О нас</a></div>'
            + re.search(r'<div class="hb3">.*?</div>', TPL[crumbs[0][0]][1], re.S).group(0)
            + '<div data-nav="%s"></div>' % crumbs[0][0] + bc
            + '<div class="pvw pp"><a class="pvb" href="%s">← Назад к разделу «%s»</a>' % (path_of(back), e(crumbs[-1][1])) + ph
            + '<div class="pvc">%s</div><h1>%s</h1>' % (e(cat), e(ti)) + ('<dl>%s</dl>' % rows if rows else '')
            + '<h3>Описание</h3>' + ('<p class="pvd">%s</p>' % e(ds) if ds else '<p class="pvd none">Подробное описание, применение и совместимость уточняйте у менеджера в WhatsApp.</p>')
            + (('<p class="pvd aka"><b>Также ищут как:</b> %s</p>' % e(aka_for(code, brand))) if aka_for(code, brand) else '')
            + pp_tds(code)
            + ('<div class="price">%s</div>' % pr_html if pr_html else '')
            + ('<a class="btn" href="%s" target="_blank" rel="noopener">Узнать цену и наличие</a>' % (wa_href or ('https://wa.me/77771187355?text=' + urllib.parse.quote('Здравствуйте! Интересует товар: ' + ti + '. Подскажите цену и наличие.'))))
            + ('<a class="shb" href="https://wa.me/?text=%s" target="_blank" rel="noopener" style="display:flex;align-items:center;justify-content:center;gap:8px;width:100%%;box-sizing:border-box;margin:10px 0 0;padding:14px;border:2px solid #25d366;border-radius:12px;background:#fff;color:#128c4b;font-weight:700;font-size:16px;text-decoration:none"><svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 18.2c-1.5 0-3-.4-4.3-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8s-.4-.1-.6.1-.7.8-.8 1-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.8 11.9 11.9 0 0 0 4.6 4c1.7.7 2.4.8 3.2.7.5-.1 1.5-.6 1.8-1.2s.2-1.1.1-1.2z"/></svg>Поделиться в WhatsApp</a>' % urllib.parse.quote(ti + '\nhttps://avtokraskipro.kz/tovar/' + sl + '/'))
            + (TIPB if (re.search(r'(?i)краскопульт', ti) or cat == 'Краскопульты') else '')
            + (TIPB2 if re.search(r'(?i)полировальн\w* машинк', ti) or cat == 'Полировальные машинки' else '')
            + (TIPB3 if cat == 'Лаки' else '')
            + (TIPB4 if re.search(r'(?i)шпат[леё]*вк|шпак[леё]*вк', ti) or cat == 'Шпатлёвки' else '')
            + (TIPB5 if re.search(r'(?i)raptor', ti) else '')
            + (TIPB6 if cat == 'Абразивы' or re.search(r'(?i)шлифовальн\w* машинк', ti) else '')
            + (TIPB7 if cat == 'Разбавители' or re.search(r'(?i)ускоритель сушки|пирометр', ti) else '')
            + rel_block(i, cat, ti)
            + '<a class="pvb pvb2" href="%s">← Вернуться к каталогу</a>' % path_of(back)
            + '</div><footer data-f></footer>')
    def navr(m):
        cc = m.group(1)
        return NAV.replace('href="#%s">' % cc, 'href="#%s" aria-current="page">' % cc)
    body = re.sub(r'<div data-nav="([^"]*)"></div>', navr, body)
    body = body.replace('<footer data-f></footer>', '<footer>' + FOOT + '</footer>')
    body = imgs(body, eager=('logo',))
    body = fix_links(body)
    url = DOMAIN + '/tovar/%s/' % sl
    pn = _price_num(pr)
    if brand == 'Walmec': brand = 'Walcom'  # бренд пишем только Walcom
    sti = ti if (not brand or brand.lower() in ti.lower()) else brand + ' ' + ti
    title = '%s — купить в Астане%s | Автокраски PRO' % (sti, (', цена %s' % pr) if pn else '')
    dsc = (ds.replace('\n', ' ')[:150].rsplit(' ', 1)[0] + '…') if len(ds) > 155 else ds
    desc = '%s%s. %sКупить в Астане, доставка по Казахстану и СНГ. Наличие — в WhatsApp.' % (sti, (' — ' + pr) if pn else '', (dsc + ' ') if dsc else '')
    img_url = DOMAIN + ('/img/%s.webp' % imgs_k[0] if imgs_k else '/img/logo.webp')
    prod = {"@context": "https://schema.org", "@type": "Product", "name": ti, "image": [DOMAIN + '/img/%s.webp' % k for k in imgs_k] or [img_url], "url": url}
    if ds: prod["description"] = ds[:1000]
    if code: prod["sku"] = code
    if brand: prod["brand"] = {"@type": "Brand", "name": brand}
    if pn: prod["offers"] = {"@type": "Offer", "price": pn, "priceCurrency": "KZT", "url": url, "availability": "https://schema.org/InStock", "seller": {"@type": "Organization", "name": "Автокраски PRO"}}
    items = [{"@type": "ListItem", "position": 1, "name": "Главная", "item": DOMAIN + "/"}]
    for p_, n_ in crumbs:
        items.append({"@type": "ListItem", "position": len(items) + 1, "name": n_, "item": DOMAIN + path_of(p_)})
    items.append({"@type": "ListItem", "position": len(items) + 1, "name": ti, "item": url})
    ld = '<script type="application/ld+json">%s</script><script type="application/ld+json">%s</script>' % (
        json.dumps(prod, ensure_ascii=False).replace('</', '<\\/'),
        json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}, ensure_ascii=False))
    doc = ('<!DOCTYPE html>\n<html lang="ru"><head><meta charset="utf-8">' + LNG_HEAD + GA +
           '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
           '<title>%s</title><meta name="description" content="%s"><link rel="canonical" href="%s">'
           '<meta property="og:type" content="product"><meta property="og:site_name" content="Автокраски PRO">'
           '<meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:url" content="%s">'
           '<meta property="og:image" content="%s"><meta property="og:locale" content="ru_RU">'
           '<link rel="icon" href="/img/ig-av.webp" type="image/webp"><meta name="theme-color" content="#c8161d">'
           '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Barlow:wght@400;500;600&display=swap" media="print" onload="this.media=\'all\'">'
           '<link rel="stylesheet" href="/assets/site.css?v=%s">%s</head><body>\n<div id="app" class="pg">%s</div>'
           '<script src="/assets/app.js?v=%s" defer></script></body></html>\n') % (
        e(title), e(desc), url, e(title), e(desc), url, img_url, APP_JS_VER, ld, body, APP_JS_VER)
    doc = re.sub(r'(/img/([\w\-]+)\.webp)"', lambda m: m.group(1) + ('?v=' + IV[m.group(2)] if m.group(2) in IV else '') + '"', doc)
    d = OUT + '/tovar/%s/' % sl
    os.makedirs(d, exist_ok=True)
    open(d + 'index.html', 'w', encoding='utf8').write(doc)
    return '/tovar/%s/' % sl

paths = []
for m in re.finditer(r'<template data-p="([^"]*)" data-t="([^"]*)">(.*?)</template>', T, re.S):
    paths.append(page(m.group(1), m.group(2), m.group(3)))
ppaths = [product_page(sl) for sl in PP_HOME]
print('pages', len(paths), 'products', len(ppaths))

# ---------- cards.js for global search ----------
js = open(SITE + '/app.txt', encoding='utf8').read().split('\x00', 1)[1]
a = js.find('var CD=') + 7; b = js.find(';var pgs', a)
open(OUT + '/assets/cards.js', 'w', encoding='utf8').write('window.CD=' + js[a:b] + ';window.PPS=' + json.dumps({str(k): v for k, v in PP.items()}, separators=(',', ':')) + ';')

# ---------- sitemap / robots / 404 / htaccess ----------
today = datetime.date.today().isoformat()
sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for p in paths:
    pr = '1.0' if p == '/' else ('0.8' if p.count('/') == 2 else '0.6')
    sm.append('<url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>' % (DOMAIN, p, today, pr))
for p in ppaths:
    sm.append('<url><loc>%s%s</loc><lastmod>%s</lastmod><priority>0.5</priority></url>' % (DOMAIN, p, today))
sm.append('</urlset>')
open(OUT + '/sitemap.xml', 'w').write('\n'.join(sm) + '\n')
open(OUT + '/robots.txt', 'w').write('User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\nHost: %s\n' % (DOMAIN, DOMAIN))

home = open(OUT + '/index.html', encoding='utf8').read()
nf = re.sub(r'<title>.*?</title>', '<title>Страница не найдена | Автокраски PRO</title><meta name="robots" content="noindex">', home)
nf = re.sub(r'<header class="hero".*?</header>', '<header class="hero"><h1>Страница не найдена</h1><p>Такой страницы нет. Перейдите на <a href="/">главную</a> или воспользуйтесь поиском по каталогу.</p></header>', nf, flags=re.S)
nf = re.sub(r'<script type="application/ld\+json">.*?</script>', '', nf)
open(OUT + '/404.html', 'w', encoding='utf8').write(nf)

open(OUT + '/.htaccess', 'w').write('''# Avtokraski_Pro
ErrorDocument 404 /404.html
AddCharset UTF-8 .txt
DirectoryIndex index.html

# Старые адреса товаров после переименования -> новые (сохраняем позиции в поиске)
Redirect 301 /raspyliteli/usi/ https://avtokraskipro.kz/raspyliteli/walcom/
Redirect 301 /brand/usi/ https://avtokraskipro.kz/brand/walcom/
Redirect 301 /brand/nar-ppm-hpx/ https://avtokraskipro.kz/brand/hpx/
Redirect 301 /tovar/polirovalnyj-krug-dlya-rotacionnyh-mashinok-zhestkij-ploschadka-75mm/ https://avtokraskipro.kz/tovar/9-br150h-polirovalnyj-krug-dlya-rotacionnyh-mashinok-zhestkij/
Redirect 301 /tovar/055353-spotter-2700-moschnost-2600a-230v/ https://avtokraskipro.kz/tovar/055353-spotter-gys-gyspot-2700-2600-a-230-v/
Redirect 301 /tovar/8230-kraskopult-walcom-aer-slim-xlight-hte-1-3mm-1-4mm-1-7mm-1-9mm-2/ https://avtokraskipro.kz/tovar/8230-kraskopult-walcom-aer-slim-xlight-halo-hte-1-3mm-1-4mm-1-5mm-1/
Redirect 301 /tovar/10083-kraskopult-walcom-slim-s-halo-sr-10083-soplo-1-3-1-5-1-7/ https://avtokraskipro.kz/tovar/10083-kraskopult-walcom-slim-s-halo-sr-10083-soplo-1-3-1-5-1-7-2-5/
Redirect 301 /tovar/w093013-kraskopult-slim-kombat-pro-halo-1-3/ https://avtokraskipro.kz/tovar/w093013-kraskopult-slim-kombat-pro-halo-1-3-1-4-1-7-1-9-2-2-2-5/
Redirect 301 /tovar/w093014-kraskopult-slim-kombat-pro-halo-1-4/ https://avtokraskipro.kz/tovar/w093014-kraskopult-slim-kombat-pro-halo-1-3-1-4-1-7-1-9-2-2-2-5/
Redirect 301 /tovar/w093013-gang-kraskopult-slim-kombat-pro-gang-hte-halo-1-3/ https://avtokraskipro.kz/tovar/w093013-gang-kraskopult-slim-kombat-pro-gang-hte-halo-1-3-1-4-1-7-1-9/
Redirect 301 /tovar/w013013-kraskopult-genesi-carbonio-360-evo-clear-hte-1-3/ https://avtokraskipro.kz/tovar/w013013-kraskopult-genesi-carbonio-360-evo-clear-halo-hte-1-2-1-3-1-4/
Redirect 301 /tovar/w010013-rem-komplekt-genesi-carbonio-360-evo-clear-hte-1-3/ https://avtokraskipro.kz/tovar/w010013-rem-komplekt-genesi-carbonio-360-evo-clear-halo-hte-1-2-1-3-1/
Redirect 301 /tovar/w020013-rem-komplekt-genesi-carbonio-360-evo-base-hte-1-3/ https://avtokraskipro.kz/tovar/w020013-rem-komplekt-genesi-carbonio-360-evo-base-halo-hte-1-2-1-3-1-4/
Redirect 301 /tovar/50160-b-moechnyj-pistolet-austromec-hydrojet/ https://avtokraskipro.kz/tovar/50160-b-moechnyj-pistolet-asturomec-hydrojet/
Redirect 301 /tovar/rx153a-elektricheskaya-shlifovalnaya-mashinka-hod-3mm-pl-150mm-bez/ https://avtokraskipro.kz/tovar/rx253a-shlifovalnaya-mashinka-ekscentrikovaya-elektricheskaya-hod-3-mm-150-mm/
Redirect 301 /tovar/rx156a-elektricheskaya-shlifovalnaya-mashinka-hod-6mm-pl-150mm-bez/ https://avtokraskipro.kz/tovar/rx256a-shlifovalnaya-mashinka-ekscentrikovaya-elektricheskaya-hod-6-mm-150-mm/
Redirect 301 /tovar/hr81ml-lux-nabor-polirovalnoj-mashinki-s-udlinennoj-shejkoj-sm/ https://avtokraskipro.kz/tovar/hr81ml-lux-nabor-rupes-bigfoot-ibrid-nano-s-udlinennoj-shejkoj-long/

# Перенаправление на https: включить (убрать # в 4 строках ниже) после установки SSL-сертификата
#RewriteEngine On
#RewriteCond %{HTTPS} off [OR]
#RewriteCond %{HTTP_HOST} ^www\\. [NC]
#RewriteRule ^ https://avtokraskipro.kz%{REQUEST_URI} [L,R=301]

<IfModule mod_deflate.c>
AddOutputFilterByType DEFLATE text/html text/css application/javascript text/javascript application/json image/svg+xml text/xml application/xml text/plain
</IfModule>

<IfModule mod_expires.c>
ExpiresActive On
ExpiresByType image/webp "access plus 30 days"
ExpiresByType text/css "access plus 7 days"
ExpiresByType application/javascript "access plus 7 days"
ExpiresByType text/html "access plus 0 seconds"
</IfModule>
''')
print('done')
shutil.copy(B + '/google099ad330cd3fe9d6.html', OUT + '/google099ad330cd3fe9d6.html')
shutil.copy(B + '/yandex_6d6343c53e2e252c.html', OUT + '/yandex_6d6343c53e2e252c.html')
shutil.copy(B + '/llms.txt', OUT + '/llms.txt')  # «паспорт» сайта для ИИ-поисковиков
open(OUT + '/assets/app.js', 'w', encoding='utf8').write(APP_JS)
os.makedirs(OUT + '/docs', exist_ok=True)
shutil.copy(B + '/D8125-tehkarta.pdf', OUT + '/docs/D8125-tehkarta.pdf')
shutil.copy(B + '/D8173-tehkarta.pdf', OUT + '/docs/D8173-tehkarta.pdf')
shutil.copy(B + '/emakout-7320v-tehkarta.pdf', OUT + '/docs/emakout-7320v-tehkarta.pdf')
shutil.copy(B + '/emakout-5335sp-tehkarta.pdf', OUT + '/docs/emakout-5335sp-tehkarta.pdf')
os.makedirs(OUT + '/docs/sovety', exist_ok=True)
for _f in glob.glob(B + '/sovety_pdf/*.pdf'):  # PDF-версии статей «Полезные советы» (делает pdf_sovety.py)
    shutil.copy(_f, OUT + '/docs/sovety/' + os.path.basename(_f))
for _f in glob.glob(B + '/docs/*.webp') + glob.glob(B + '/docs/*.pdf'):  # страницы техкарт для просмотра на сайте
    shutil.copy(_f, OUT + '/docs/' + os.path.basename(_f))
# IndexNow (Яндекс, Bing): файл-ключ подтверждает, что сайт наш
INDEXNOW_KEY = 'd09dccbe98f6a96ecf6cf6003526fb14'
open(OUT + '/%s.txt' % INDEXNOW_KEY, 'w').write(INDEXNOW_KEY)
open(OUT + '/version.txt', 'w').write('Avtokraski_Pro build ' + datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5))).strftime('%Y-%m-%d %H:%M') + '\n')
