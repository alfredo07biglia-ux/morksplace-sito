#!/usr/bin/env python3
"""Genera le pagine derivate del sito. Da rilanciare dopo ogni modifica a
index.html o a data/concerti.json:

    python3 tools/build.py

Crea (sovrascrivendoli):
  en/index.html          la home in inglese, scritta già in inglese per Google
                         (testi presi dal dizionario EN dentro index.html)
  concerti/index.html    lo storico dei concerti, in italiano
  en/concerts/index.html lo storico dei concerti, in inglese
  sitemap.xml            con le versioni italiana e inglese collegate

index.html resta la pagina principale e non viene modificato.
Nuovo concerto: aggiungere la voce in data/concerti.json e la locandina
in img/concerti/ (versione grande 1200 px e piccola 600 px di larghezza).
"""
import datetime
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://morksplace.it'
INSTAGRAM = 'https://www.instagram.com/morksplace/'
FACEBOOK = 'https://www.facebook.com/morksplace'
WA_CANALE = 'https://whatsapp.com/channel/0029VbDwIwuBadmboTmtaT38'

MESI = ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio',
        'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre']
GIORNI = ['lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica']
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
          'August', 'September', 'October', 'November', 'December']
DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']


def read(p):
    with open(os.path.join(ROOT, p), encoding='utf-8') as f:
        return f.read()


def write(p, s):
    full = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8') as f:
        f.write(s)
    print('scritto', p)


def sub1(pattern, repl, s, flags=0):
    """Sostituzione che deve avvenire esattamente una volta (se no errore)."""
    out, n = re.subn(pattern, repl, s, count=1, flags=flags)
    if n != 1:
        raise SystemExit('Non trovato in index.html: ' + pattern)
    return out


# ---------------------------------------------------------------- home inglese
def build_home_en():
    s = read('index.html')
    en = json.loads(re.search(r'var EN=(\{.*?\});\n', s).group(1))

    def tr(k):
        if k in en:
            return en[k]
        m = re.fullmatch(r'(\d+) di (\d+)', k)
        if m:
            return m.group(1) + ' of ' + m.group(2)
        m = re.fullmatch(r'(\d+) foto', k)
        if m:
            return m.group(1) + ' photos'
        return None

    head_end = s.index('</head>')
    head, body = s[:head_end], s[head_end:]

    # testi e attributi del body (come fa applyStatic() nel browser)
    parts = re.split(r'(<[^>]+>)', body)
    skip = None
    for i, part in enumerate(parts):
        if part.startswith('<'):
            tag = re.match(r'</?\s*([a-zA-Z0-9]+)', part)
            name = tag.group(1).lower() if tag else ''
            if skip:
                if part.lower().startswith('</' + skip):
                    skip = None
                continue
            if name in ('script', 'style') and not part.startswith('</'):
                skip = name
                continue

            def attr(m):
                val = html.unescape(m.group(3)).strip()
                t = tr(val)
                return m.group(1) + m.group(2) + (html.escape(t, quote=True) if t else m.group(3)) + m.group(2)
            parts[i] = re.sub(r'(\s(?:alt|placeholder|aria-label|title)=)(["\'])(.*?)\2', attr, part)
        elif not skip and part.strip():
            k = re.sub(r'\s+', ' ', html.unescape(part)).strip()
            t = tr(k)
            if t:
                lead = re.match(r'\s*', part).group(0)
                trail = part[len(part.rstrip()):]
                parts[i] = lead + html.escape(t, quote=False) + trail
    body = ''.join(parts)

    # intestazione
    head = sub1(r'<html lang="it">', '<html lang="en">', head)
    head = sub1(r'<title>.*?</title>',
                "<title>Mòrk's Place · Live Jazz &amp; Blues in Nizza Monferrato, Piedmont</title>", head)
    head = sub1(r'<meta name="description" content="[^"]*">',
                '<meta name="description" content="Mòrk\'s Place, an ARCI members\' club in Nizza Monferrato (Asti, Piedmont): '
                'live jazz and blues, whisky, spirits and cocktails. Open Thursday to Saturday from 8:30 pm, two concerts a month. '
                'Book your table on WhatsApp.">', head)
    head = sub1(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s/en/">' % SITE, head)
    head = sub1(r'<meta property="og:locale" content="it_IT">',
                '<meta property="og:locale" content="en_GB">\n<meta property="og:locale:alternate" content="it_IT">', head)
    head = sub1(r'<meta property="og:title" content="[^"]*">',
                '<meta property="og:title" content="Mòrk\'s Place · Jazz &amp; Blues House">', head)
    head = sub1(r'<meta property="og:description" content="[^"]*">',
                '<meta property="og:description" content="ARCI members\' club with live music in Nizza Monferrato. '
                'Open Thursday, Friday and Saturday, live jazz and blues two Fridays a month.">', head)
    head = sub1(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="%s/en/">' % SITE, head)
    head = sub1(r'<meta property="og:image:alt" content="[^"]*">',
                '<meta property="og:image:alt" content="The stage at Mòrk\'s Place with the club logo">', head)

    s = head + body
    # percorsi: la pagina sta in /en/, quindi img/ e fonts/ diventano assoluti
    s = re.sub(r'(?<=["\'(])(img|fonts)/', r'/\1/', s)
    s = s.replace('href="privacy.html', 'href="/privacy.html')
    s = s.replace('href="/concerti/"', 'href="/en/concerts/"')
    # lingua fissa in inglese; il tasto IT porta alla home italiana
    s = sub1(r'var LANG=\(function\(\)\{.*?\}\)\(\);', "var LANG='en';", s, re.S)
    s = sub1(r'function setLang\(l\)\{', "function setLang(l){if(l==='it'){location.href='/?lang=it';return}", s)
    s = ('<!-- GENERATO da tools/build.py a partire da index.html: non modificare a mano -->\n') + s
    write('en/index.html', s)


# ---------------------------------------------------------------- storico concerti
CSS = """
@font-face{font-family:'Instrument Serif';font-style:normal;font-weight:400;font-display:swap;src:url(/fonts/instrument-serif-latin-400-normal.woff2) format('woff2')}
@font-face{font-family:'Instrument Serif';font-style:italic;font-weight:400;font-display:swap;src:url(/fonts/instrument-serif-latin-400-italic.woff2) format('woff2')}
@font-face{font-family:'Inter';font-style:normal;font-weight:400;font-display:swap;src:url(/fonts/inter-latin-400-normal.woff2) format('woff2')}
@font-face{font-family:'Inter';font-style:normal;font-weight:600;font-display:swap;src:url(/fonts/inter-latin-600-normal.woff2) format('woff2')}
:root{--ink:#0B131D;--slate:#121D2A;--text:#E7EAEE;--silver:#C9CED6;--silver-dim:#8E99A8;--line:rgba(201,206,214,.16);
  --metal:linear-gradient(180deg,#F3F5F7 0%,#CDD2D9 46%,#9AA2AD 100%);--gutter:clamp(18px,5vw,64px)}
*{box-sizing:border-box;margin:0;padding:0}
html{-webkit-text-size-adjust:100%}
body{background:var(--ink);color:var(--text);font-family:'Inter',system-ui,-apple-system,Segoe UI,sans-serif;font-size:17px;line-height:1.6}
img{display:block;max-width:100%;height:auto}
a{color:inherit;text-underline-offset:4px}
:focus-visible{outline:2px solid #CFD4DB;outline-offset:3px;border-radius:4px}
.wrap{width:min(1180px,100% - var(--gutter)*2);margin-inline:auto}
.top{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:18px 0;border-bottom:1px solid var(--line)}
.top .mark img{height:clamp(28px,3.4vw,40px);width:auto}
.top nav{display:flex;align-items:center;gap:18px;font-size:14px;color:var(--silver)}
.top nav .lg{border:1px solid rgba(207,212,219,.28);border-radius:999px;padding:5px 12px;font-weight:600;letter-spacing:.08em;text-decoration:none;font-size:12px}
h1,h2{font-family:'Instrument Serif',Georgia,serif;font-weight:400;line-height:1.04;letter-spacing:-.01em}
h1{font-size:clamp(44px,7vw,84px);margin-top:clamp(40px,7vw,80px)}
h2{font-size:clamp(30px,4.4vw,48px);margin:clamp(48px,7vw,80px) 0 24px}
.lead{color:var(--silver);max-width:60ch;margin-top:18px;font-size:clamp(16px,1.6vw,19px)}
.grid{display:grid;gap:clamp(28px,4vw,48px);grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr))}
.gig{display:grid;gap:16px;align-content:start}
.gig a.poster{display:block;border-radius:8px;overflow:hidden;border:1px solid var(--line);background:var(--slate)}
.gig time{color:var(--silver-dim);font-size:14px;letter-spacing:.04em;text-transform:uppercase}
.gig h3{font-family:'Instrument Serif',Georgia,serif;font-weight:400;font-size:34px;line-height:1.05}
.gig .kind{color:var(--silver);font-size:15px;margin-top:2px}
.gig p{color:var(--silver);font-size:15px}
.gig ul{list-style:none;font-size:15px;color:var(--silver)}
.gig ul b{color:var(--text);font-weight:600}
.empty{padding:22px;border:1px solid var(--line);border-radius:8px;background:rgba(34,52,74,.5);color:var(--silver);max-width:60ch}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:12px 26px;border-radius:999px;border:1px solid #DADEE3;background:var(--metal);color:#0B131D;font-weight:600;text-decoration:none;margin-top:16px}
footer{margin-top:clamp(64px,10vw,120px);padding:36px 0 48px;border-top:1px solid var(--line);color:var(--silver);font-size:15px}
footer p+p{margin-top:8px}
"""

T = {
    'it': dict(lang='it', path='/concerti/', other='/en/concerts/', other_label='EN', home='/',
               title="Concerti · Mòrk's Place · Jazz & Blues a Nizza Monferrato",
               desc="Tutti i concerti di Mòrk's Place, jazz e blues dal vivo a Nizza Monferrato (AT): "
                    "le serate in programma e l'archivio con le locandine.",
               h1='I concerti',
               lead="Due venerdì al mese Mòrk's Place ospita un concerto dal vivo, nella sala di Via Crova 11 "
                    "a Nizza Monferrato. Qui trovi le serate in programma e l'archivio di quelle passate, con le locandine.",
               next='In programma', past='Archivio',
               none="Il prossimo concerto lo annunciamo a breve sul canale WhatsApp, su Instagram e su Facebook.",
               book='Prenota un tavolo', book_href='/#prenota', back='← Torna al sito',
               poster='Locandina del concerto', with_='Con', at='ore',
               club="Circolo ARCI · Via Crova 11, 14049 Nizza Monferrato (AT)", privacy='Privacy e cookie',
               channel='Canale WhatsApp'),
    'en': dict(lang='en', path='/en/concerts/', other='/concerti/', other_label='IT', home='/en/',
               title="Concerts · Mòrk's Place · Live Jazz & Blues in Nizza Monferrato",
               desc="All concerts at Mòrk's Place, live jazz and blues in Nizza Monferrato (Asti, Piedmont): "
                    "upcoming nights and the archive with the posters.",
               h1='Concerts',
               lead="Two Fridays a month Mòrk's Place hosts a live concert in the room at Via Crova 11, "
                    "Nizza Monferrato. Here you will find the upcoming nights and the archive of past ones, with the posters.",
               next='Upcoming', past='Archive',
               none="We will announce the next concert soon on our WhatsApp channel, Instagram and Facebook.",
               book='Book a table', book_href='/en/#prenota', back='← Back to the website',
               poster='Concert poster', with_='With', at='',
               club="ARCI members' club · Via Crova 11, 14049 Nizza Monferrato (AT), Italy", privacy='Privacy and cookies',
               channel='WhatsApp channel'),
}


def fmt_date(d, lang, ora):
    if lang == 'it':
        s = '%s %d %s %d · ore %s' % (GIORNI[d.weekday()], d.day, MESI[d.month - 1], d.year, ora)
        return s[0].upper() + s[1:]
    h, m = map(int, ora.split(':'))
    t = '%d%s %s' % (h % 12 or 12, '' if m == 0 else ':%02d' % m, 'pm' if h >= 12 else 'am')
    return '%s %d %s %d · %s' % (DAYS[d.weekday()], d.day, MONTHS[d.month - 1], d.year, t)


def tz(d):
    """Fuso italiano: ora legale dall'ultima domenica di marzo all'ultima di ottobre."""
    def last_sunday(month):
        x = datetime.date(d.year, month + 1, 1) - datetime.timedelta(days=1)
        return x - datetime.timedelta(days=(x.weekday() + 1) % 7)
    return '+02:00' if last_sunday(3) <= d < last_sunday(10) else '+01:00'


def fine(c, d):
    """Ora di fine: campo 'fine' (HH:MM) se presente, altrimenti inizio + 'durata' minuti (default 150)."""
    h, m = map(int, c['ora'].split(':'))
    start = datetime.datetime(d.year, d.month, d.day, h, m)
    if c.get('fine'):
        fh, fm = map(int, c['fine'].split(':'))
        end = datetime.datetime(d.year, d.month, d.day, fh, fm)
        if end <= start:
            end += datetime.timedelta(days=1)
    else:
        end = start + datetime.timedelta(minutes=c.get('durata', 150))
    return end.strftime('%Y-%m-%dT%H:%M:00') + tz(d)


def event_ld(c, lang):
    d = datetime.date.fromisoformat(c['data'])
    k = 'it' if lang == 'it' else 'en'
    ev = {
        '@type': 'MusicEvent',
        'name': "%s · %s · Mòrk's Place" % (c['artista'], c['formazione_' + k]),
        'description': c['descrizione_' + k],
        'startDate': '%sT%s:00%s' % (c['data'], c['ora'], tz(d)),
        'endDate': fine(c, d),
        'eventStatus': 'https://schema.org/EventScheduled',
        'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode',
        'image': [SITE + '/' + c['locandina']],
        'url': SITE + T[lang]['path'] + '#' + c['data'] + '-' + c['slug'],
        'location': {'@type': 'MusicVenue', '@id': SITE + '/#locale', 'name': "Mòrk's Place",
                     'address': {'@type': 'PostalAddress', 'streetAddress': 'Via Crova 11', 'postalCode': '14049',
                                 'addressLocality': 'Nizza Monferrato', 'addressRegion': 'AT', 'addressCountry': 'IT'}},
        'organizer': {'@type': 'Organization', 'name': "Mòrk's Place", 'url': SITE + '/'},
        'performer': [{'@type': 'Person', 'name': m['nome']} for m in c['musicisti']],
    }
    if c.get('prezzo'):
        ev['offers'] = {'@type': 'Offer', 'price': c['prezzo'], 'priceCurrency': 'EUR',
                        'availability': 'https://schema.org/InStock', 'url': SITE + T[lang]['book_href'],
                        'validFrom': c.get('prevendita_dal', c['data'])}
    return ev


def card(c, lang):
    t = T[lang]
    k = 'it' if lang == 'it' else 'en'
    d = datetime.date.fromisoformat(c['data'])
    e = html.escape
    who = ''.join('<li><b>%s</b> · %s</li>' % (e(m['nome']), e(m['strumento_' + k])) for m in c['musicisti'])
    alt = '%s: %s, %s' % (t['poster'], c['artista'], c['formazione_' + k].lower())
    return ('<article class="gig" id="%s-%s" data-date="%s">'
            '<a class="poster" href="/%s"><img src="/%s" width="600" height="%d" alt="%s" loading="lazy" decoding="async"></a>'
            '<div><time datetime="%sT%s">%s</time><h3>%s</h3><p class="kind">%s</p></div>'
            '<p>%s</p><ul>%s</ul></article>') % (
        c['data'], c['slug'], c['data'], c['locandina'], c['locandina_piccola'],
        round(c['altezza'] * 600 / c['larghezza']), e(alt), c['data'], c['ora'], e(fmt_date(d, lang, c['ora'])),
        e(c['artista']), e(c['formazione_' + k]), e(c['descrizione_' + k]), who)


def tba(c, lang):
    """Data confermata, artista da annunciare: in concerti.json basta {"data": ..., "da_annunciare": true}."""
    d = datetime.date.fromisoformat(c['data'])
    if lang == 'it':
        s = '%s %d %s %d' % (GIORNI[d.weekday()], d.day, MESI[d.month - 1], d.year)
        s = '%s: concerto dal vivo. Chi suona lo annunciamo a breve sul canale WhatsApp, su Instagram e su Facebook.' % (s[0].upper() + s[1:])
    else:
        s = ('%s %d %s %d: live concert. We will announce who is playing soon on our WhatsApp channel, Instagram and Facebook.'
             % (DAYS[d.weekday()], d.day, MONTHS[d.month - 1], d.year))
    return '<p class="empty" data-tba="%s">%s</p>' % (c['data'], html.escape(s))


def build_concerts(lang, concerti, today):
    t = T[lang]
    e = html.escape
    attesa = sorted([c for c in concerti if c.get('da_annunciare') and c['data'] >= today], key=lambda c: c['data'])
    concerti = [c for c in concerti if not c.get('da_annunciare')]
    up = sorted([c for c in concerti if c['data'] >= today], key=lambda c: c['data'])
    past = sorted([c for c in concerti if c['data'] < today], key=lambda c: c['data'], reverse=True)
    ld = {'@context': 'https://schema.org', '@graph': [event_ld(c, lang) for c in concerti]}
    book, book_href = t['book'], t['book_href']
    if up and up[0].get('prevendita_dal'):  # concerto con prevendita: si prenota dalla sezione evento della home
        book = 'Prenota la prevendita' if lang == 'it' else 'Book your presale'
        book_href = t['home'] + '#evento'
    up_html = ('<div class="grid" id="next">%s</div>' % ''.join(card(c, lang) for c in up)) if up else \
        '<div class="grid" id="next"></div>' + ('' if attesa else '<p class="empty" id="none">%s</p>' % e(t['none']))
    up_html += ''.join(tba(c, lang) for c in attesa)
    page = """<!doctype html>
<!-- GENERATO da tools/build.py (dati in data/concerti.json): non modificare a mano -->
<html lang="%(lang)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="index,follow">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<meta name="theme-color" content="#0B131D">
<link rel="canonical" href="%(site)s%(path)s">
<link rel="alternate" hreflang="it" href="%(site)s/concerti/">
<link rel="alternate" hreflang="en" href="%(site)s/en/concerts/">
<link rel="alternate" hreflang="x-default" href="%(site)s/concerti/">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/img/icon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="/img/apple-touch-icon.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Mòrk's Place">
<meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(desc)s">
<meta property="og:url" content="%(site)s%(path)s">
<meta property="og:image" content="%(ogimg)s">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">%(ld)s</script>
<style>%(css)s</style>
</head>
<body>
<div class="wrap">
  <header class="top">
    <a class="mark" href="%(home)s"><img src="/img/logo.webp" width="1620" height="291" alt="Mòrk's Place, Jazz &amp; Blues House"></a>
    <nav><a href="%(home)s">%(back)s</a><a class="lg" href="%(other)s" hreflang="%(olang)s" lang="%(olang)s">%(other_label)s</a></nav>
  </header>
  <main>
    <h1>%(h1)s</h1>
    <p class="lead">%(lead)s</p>
    <h2>%(next)s</h2>
    %(up)s
    <a class="btn" id="book" href="%(book_href)s">%(book)s</a>
    <h2 id="archivio">%(past_t)s</h2>
    <div class="grid" id="past">%(past)s</div>
  </main>
  <footer>
    <p>Mòrk's Place Jazz &amp; Blues House · %(club)s</p>
    <p><a href="tel:+393532248598">353 224 8598</a> · <a href="tel:+393474513225">347 451 3225</a> ·
      <a href="%(ig)s" rel="me noopener" target="_blank">Instagram @morksplace</a> ·
      <a href="%(fb)s" rel="me noopener" target="_blank">Facebook @morksplace</a> ·
      <a href="%(wa)s" rel="noopener" target="_blank">%(channel)s</a> · <a href="/privacy.html">%(privacy)s</a></p>
  </footer>
</div>
<script>
/* le serate passate scendono da sole nell'archivio, anche prima della prossima ricostruzione */
(function(){var d=new Date(),t=d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2),
  n=document.getElementById('next'),p=document.getElementById('past');if(!n||!p)return;
  [].slice.call(n.querySelectorAll('.gig')).reverse().forEach(function(g){if(g.getAttribute('data-date')<t)p.insertBefore(g,p.firstChild)});
  [].slice.call(document.querySelectorAll('[data-tba]')).forEach(function(x){if(x.getAttribute('data-tba')<t)x.remove()});
  if(!n.querySelector('.gig')){var b=document.getElementById('book');b.textContent=%(book_js)s;b.href=%(book_href_js)s}
  if(!n.querySelector('.gig')&&!document.querySelector('[data-tba]')&&!document.getElementById('none')){var e=document.createElement('p');e.className='empty';e.textContent=%(none_js)s;n.after(e)}})();
</script>
</body>
</html>
""" % dict(t, site=SITE, ogimg=SITE + '/img/og-palco.jpg',
           ld=json.dumps(ld, ensure_ascii=False).replace('</', '<\\/'), css=CSS,
           olang='en' if lang == 'it' else 'it', up=up_html,
           past=''.join(card(c, lang) for c in past), past_t=t['past'], ig=INSTAGRAM, fb=FACEBOOK, wa=WA_CANALE,
           book_js=json.dumps(t['book'], ensure_ascii=False), book_href_js=json.dumps(t['book_href']),
           none_js=json.dumps(t['none'], ensure_ascii=False),
           title=e(t['title']), desc=e(t['desc']), book=e(book), book_href=book_href)
    write(t['path'].strip('/') + '/index.html', page)


# ---------------------------------------------------------------- sitemap
def build_sitemap(concerti, today):
    imgs_home = ['og-palco.jpg', 'piano-palco.webp', 'sala.webp', 'murale.webp', 'bar-cocktail.webp',
                 'piano-kawai-palco.webp', 'insegna.webp', 'seconda-1.webp']
    pairs = [('/', '/en/', ['/img/' + i for i in imgs_home]),
             ('/concerti/', '/en/concerts/', ['/' + c['locandina'] for c in concerti if not c.get('da_annunciare')])]
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
           'xmlns:xhtml="http://www.w3.org/1999/xhtml" '
           'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    for it, en, imgs in pairs:
        for loc in (it, en):
            out.append('  <url>')
            out.append('    <loc>%s%s</loc>' % (SITE, loc))
            out.append('    <lastmod>%s</lastmod>' % today)
            out.append('    <xhtml:link rel="alternate" hreflang="it" href="%s%s"/>' % (SITE, it))
            out.append('    <xhtml:link rel="alternate" hreflang="en" href="%s%s"/>' % (SITE, en))
            out.append('    <xhtml:link rel="alternate" hreflang="x-default" href="%s%s"/>' % (SITE, it))
            for i in imgs:
                out.append('    <image:image><image:loc>%s%s</image:loc></image:image>' % (SITE, i))
            out.append('  </url>')
    # solo in italiano
    out.append('  <url>')
    out.append('    <loc>%s/associazione/</loc>' % SITE)
    out.append('    <lastmod>%s</lastmod>' % today)
    out.append('  </url>')
    out.append('</urlset>')
    write('sitemap.xml', '\n'.join(out) + '\n')


if __name__ == '__main__':
    today = datetime.date.today().isoformat()
    concerti = json.loads(read('data/concerti.json'))
    build_home_en()
    build_concerts('it', concerti, today)
    build_concerts('en', concerti, today)
    build_sitemap(concerti, today)
