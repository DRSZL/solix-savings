"""Alexa-Skill "Solix": zeigt Energiefluss, Akku und Strompreis auf Echo-Geraeten mit Bildschirm.
Liest nur die Schnittstellen der Dashboard-Seite. Die Adresse steht in adresse.py."""
import json
import math
import random
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from adresse import BASIS

TAKT = 25000    # ms bis zur naechsten Aktualisierung (Amazon beendet die Sitzung sonst nach etwa 30 s)
RUNDEN = 34     # hoechstens so oft, danach blendet der Echo die Ansicht aus: rund 15 Minuten
WELT = 'Alexa.Presentation.APL.'
FARBE = {'VERY_CHEAP': '#1f9a55', 'CHEAP': '#4cc983', 'NORMAL': '#ffc53d', 'EXPENSIVE': '#ee6a5f', 'VERY_EXPENSIVE': '#c93434'}
STUFE = {'VERY_CHEAP': 'Sehr günstig', 'CHEAP': 'Günstig', 'NORMAL': 'Normal', 'EXPENSIVE': 'Teuer', 'VERY_EXPENSIVE': 'Sehr teuer'}


# ── Daten ────────────────────────────────────────────────────────
def holen(pfad):
    try:
        with urllib.request.urlopen(BASIS + pfad, timeout=5) as r:
            return json.loads(r.read().decode('utf-8'))
    except Exception as e:  # fehlt eine Quelle, bleibt nur dieser Teil leer
        print('Abruf', pfad, type(e).__name__)
        return None


def zeit(s):
    return datetime.strptime(s, '%Y-%m-%d %H:%M:%S')


def ortszeit(u):  # UTC -> deutsche Zeit mit Sommerzeit
    def letzter_sonntag(monat):
        d = datetime(u.year, monat, 31, 1)
        return d - timedelta(days=(d.weekday() + 1) % 7)
    return u + timedelta(hours=2 if letzter_sonntag(3) <= u < letzter_sonntag(10) else 1)


def zahl(v, stellen=0):
    return '{:,.{n}f}'.format(v, n=stellen).replace(',', ' ').replace('.', ',').replace(' ', '.').replace('-', '−')


def laden():
    with ThreadPoolExecutor(5) as ex:
        snap, preise, wetter, wallbox, stats = ex.map(holen, ['/api/snapshots?hours=1', '/api/prices?offset=0', '/api/weather', '/api/goe', '/api/stats'])
    if not snap:
        return None
    jetzt, l = datetime.fromtimestamp(time.time(), timezone.utc).replace(tzinfo=None), max(snap, key=lambda r: r['timestamp'])
    w = lambda k: round(l.get(k) or 0)
    auto = 0
    if wallbox and wallbox.get('timestamp') and jetzt - zeit(wallbox['timestamp']) < timedelta(minutes=10):
        auto = round(wallbox.get('power_w') or 0)
    # gleiche Aufteilung wie flowsOf() auf der Seite
    ins_haus = max(0, w('grid_to_home') - w('grid_to_bat'))
    haus = max(0, ins_haus + w('bat_to_home') - auto)
    akku_haus = min(w('bat_to_home'), haus)
    netz_haus = max(0, haus - akku_haus)
    d = {'pv': w('pv_production'), 'netz_akku': w('grid_to_bat'), 'akku': w('bat_to_home'), 'netz': w('grid_to_home'), 'haus': haus, 'akku_haus': akku_haus,
         'netz_haus': netz_haus, 'netz_auto': max(0, ins_haus - netz_haus), 'auto': auto, 'soc': l.get('soc') or 0,
         'stand': ortszeit(zeit(l['timestamp'])), 'alt': jetzt - zeit(l['timestamp']) > timedelta(minutes=10), 'jetzt': jetzt}
    d['bilanz'] = d['pv'] + d['netz_akku'] - d['akku']
    reihe = sorted(preise or [], key=lambda p: p['timestamp'])
    d['preise'] = [p for p in reihe if zeit(p['timestamp']) > jetzt - timedelta(minutes=15)][:6]
    if d['preise'] and zeit(d['preise'][0]['timestamp']) > jetzt:
        d['preise'] = []  # fuer jetzt liegt kein Preis vor
    d['wetter'] = (wetter or {}).get('current') or {}
    d['gespart'] = (stats or {}).get('gesamt_ersparnis')
    return d


def satz(d):
    if d['pv'] > 100 and d['pv'] >= d['haus']:
        return 'Die Sonne liefert mehr, als das Haus gerade braucht'
    if d['netz_akku'] > 50:
        return 'Der Akku lädt mit %s Watt aus dem Netz' % zahl(d['netz_akku'])
    if d['pv'] > 50:
        return 'Die Sonne liefert gerade %s Watt' % zahl(d['pv'])
    alles = d['haus'] + d['auto']
    q = min(100, math.floor(d['akku'] / alles * 100 + .5)) if alles else 0
    if q >= 97:
        return 'Dein Haus läuft gerade komplett aus dem Akku'
    if q > 0:
        return 'Der Akku deckt gerade %d %% deines Stroms' % q
    return 'Dein Strom kommt gerade aus dem Netz'


def ansage(d):
    t = satz(d) + '. Er ist zu %s Prozent voll.' % zahl(d['soc']) if 'Akku' in satz(d) else satz(d) + '. Der Akku ist zu %s Prozent voll.' % zahl(d['soc'])
    if d['preise']:
        t += ' Strom kostet %s Cent.' % zahl(d['preise'][0]['price'] * 100, 1)
    if d['alt']:
        t += ' Achtung, die Daten sind von %s Uhr.' % d['stand'].strftime('%H:%M')
    return t.replace(' %', ' Prozent')


# ── Bild ─────────────────────────────────────────────────────────
X0, BODEN = 338, 520          # Ausschnitt der Szene aus dem Dashboard (dort: x 338..1298, Boden bei 520)


def pfad(d, fill=None, stroke=None, breite=0, **k):
    p = {'type': 'path', 'pathData': d, 'fill': fill or 'transparent'}
    if stroke:
        p.update(stroke=stroke, strokeWidth=breite, strokeLineCap='round', strokeLineJoin='round')
    p.update(k)
    return p


def rechteck(x, y, b, h, r=0, **k):
    if not r:
        return pfad('M%g %gH%gV%gH%gZ' % (x, y, x + b, y + h, x), **k)
    return pfad('M{a} {y}H{b}A{r} {r} 0 0 1 {R} {c}V{e}A{r} {r} 0 0 1 {b} {B}H{a}A{r} {r} 0 0 1 {x} {e}V{c}A{r} {r} 0 0 1 {a} {y}Z'.format(
        x=x, y=y, r=r, a=x + r, b=x + b - r, R=x + b, B=y + h, c=y + r, e=y + h - r), **k)


def kreis(x, y, r, **k):
    return pfad('M%g %gA%g %g 0 1 1 %g %gA%g %g 0 1 1 %g %gZ' % (x - r, y, r, r, x + r, y, r, r, x - r, y), **k)


def himmel(d):
    w, icon = d['wetter'], str(d['wetter'].get('icon') or '03d')
    t, auf, ab = (d['jetzt'] - datetime(1970, 1, 1)).total_seconds(), w.get('sunrise'), w.get('sunset')
    tag = (auf % 86400 < t % 86400 < ab % 86400) if auf and ab else 7 <= d['stand'].hour < 19
    rand = bool(auf and ab) and min(abs(t % 86400 - auf % 86400), abs(t % 86400 - ab % 86400)) < 2400
    wolken = (w.get('clouds') or 0) / 100
    f = {'tag': tag, 'wolken': wolken, 'schnee': icon[:2] == '13', 'regen': icon[:2] in ('09', '10', '11')}
    if rand:
        f['farben'], f['h1'], f['h2'] = ['#1c3a66', '#5d6c94', '#cf9488'], '#4c5a78', '#2f4560'
    elif not tag:
        f['farben'], f['h1'], f['h2'] = ['#0a1a2e', '#17334f', '#2c4a66'], '#1a3148', '#14283c'
    elif wolken > .6 or f['regen'] or f['schnee']:
        f['farben'], f['h1'], f['h2'] = ['#2f5378', '#5d7f9c', '#a9bac6'], '#6a8ba0', '#41706f'
    else:
        f['farben'], f['h1'], f['h2'] = ['#17599f', '#4a95d3', '#b5daee'], '#6f9fb3', '#417a72'
    if f['schnee']:
        f['h1'], f['h2'] = ('#a9bccb', '#c3d0da') if tag else ('#4a6076', '#5f7689')
    if tag and not rand:
        f['wand'], f['schatten'], f['fenster'] = '#eef1f2', '#b8c4ca', '#33434f'
    else:
        f['wand'], f['schatten'], f['fenster'] = '#93a1b3', '#6b7a8d', '#ffd47a'
    return f


def szene(d, h, boden):
    """Landschaft als Vektorgrafik, 960 breit. boden = Hoehe der Erdlinie im Bild."""
    f, dy = himmel(d), boden - BODEN
    wa, sch, dach, linie = f['wand'], f['schatten'], '#39454e', '#1d2b35'
    s = [pfad('M-900 470C-600 380-420 430-200 400S140 330 330 392 640 420 820 372s300-40 470 14 260 20 420-22 500 20 800 40V900H-900Z', f['h1']),
         pfad('M-900 500C-500 440-240 492 0 462s260-40 420-6 280 40 460 14 330-46 520-4 400 24 1100 10V900H-900Z', f['h2']),
         pfad('M-900 520H2500V1100H-900Z', '#16282d')]
    hint = []
    if f['tag'] and f['wolken'] < .85:
        hint += [kreis(975, 200, 58, fill='#ffe7a6', fillOpacity=.25), kreis(975, 200, 32, fill='#ffe7a6')]
    if not f['tag']:
        r = random.Random(4)
        hint += [kreis(r.uniform(X0, 1298), r.uniform(100, 340), r.uniform(.8, 1.8), fill='#ffffff', fillOpacity=.8 * (1 - f['wolken'] * .8)) for _ in range(34)]
        if f['wolken'] < .85:
            hint += [kreis(1010, 170, 24, fill='#e9eef4')]
    if f['wolken'] > .2:
        o = .12 + .28 * f['wolken']
        hint += [pfad(p, '#ffffff' if f['tag'] else '#8fa5ba', fillOpacity=o) for p in (
            'M560 250q8-44 56-40 22-44 74-28 34 10 38 40 46-4 50 28Z', 'M1130 300q6-34 44-32 18-36 62-24 30 8 32 34 40-2 42 22Z', 'M900 220q5-24 32-22 14-26 44-16 22 6 24 24 28-2 30 14Z')]
    # Strommast
    s += [pfad('M385 520L412 330H428L455 520M392 470L448 420M448 470L392 420M402 400L438 366M438 400L402 366M362 368H478L428 342H412ZM374 408H466', stroke=linie, breite=5),
          pfad('M366 370Q100 430-300 350M474 370Q250 450-300 392', stroke=linie, breite=2)]
    # Akku
    fuell = 78 * max(0, min(100, d['soc'])) / 100
    farbe = '#36c98a' if d['soc'] >= 50 else '#ffc53d' if d['soc'] >= 20 else '#ff6b61'
    s += [rechteck(538, 418, 64, 102, 9, fill='#f3f6f8' if f['tag'] else '#c5d0da'), rechteck(551, 431, 38, 78, 5, fill='#1b2830')]
    if fuell > 2:
        s.append(rechteck(551, 509 - fuell, 38, fuell, min(5, fuell / 2), fill=farbe))
    s.append(pfad('M551 457H589M551 483H589', stroke='#1b2830', breite=3))
    # Haus
    zelle, rand = '#224570', '#8fb2d6'
    s += [pfad('M690 366h40v154h-40Z', sch), pfad('M716 366h196v154H716Z', wa), pfad('M668 372L716 268H896L936 372Z', dach),
          pfad('M707 354L740 282H802V354ZM810 354V282H874L902 354Z', zelle, rand, 1.6),
          pfad('M716 334H802M810 334H894M725 314H802M810 314H886M733 297H802M810 297H880M740 354L764 282M772 354L784 282M842 354V282M872 354L856 282', stroke=rand, breite=1.4),
          pfad('M738 398h46v44h-46ZM850 398h42v44h-42Z', f['fenster']), pfad('M761 398V442M871 398V442', stroke=wa, breite=3), pfad('M800 432h34v88h-34Z', '#5a3f34'), kreis(827, 478, 2.5, fill='#ffffff'),
          pfad('M912 428h138v92H912Z', sch), pfad('M908 420h150v11H908Z', dach), pfad('M932 452h96v68h-96Z', wa, fillOpacity=.55), pfad('M932 469H1028M932 486H1028M932 503H1028', stroke=sch, breite=3),
          pfad('M930 418L948 394H1036L1026 418Z', zelle, rand, 1.6), pfad('M958 418L972 394M988 418L998 394', stroke=rand, breite=1.2)]
    # Wallbox und Auto
    s += [rechteck(1052, 462, 16, 24, 4, fill='#f3f6f8')]
    if d['auto'] > 50:
        s.append(pfad('M1060 486Q1064 516 1094 496', stroke=linie, breite=4))
    s += [pfad('M1086 508V482Q1088 468 1108 465L1136 461Q1162 433 1188 433H1216Q1242 433 1260 461Q1278 465 1280 481V508Z', '#cc4a7c'), pfad('M1146 461Q1164 442 1186 442H1188V461ZM1196 442H1216Q1234 442 1248 461H1196Z', '#1c2c3a'), pfad('M1088 480h12v8h-12Z', '#fff6d8')]
    for x in (1124, 1240):
        s += [kreis(x, 508, 18, fill='#141d24'), kreis(x, 508, 8, fill='#aeb9c0')]
    if f['schnee']:
        we = '#f4f8fb'
        s += [pfad('M-900 526V516q90-8 190-2t210-1 220 1 200-2 210 2 190-2 210 1 220-1 200 2 230-2 210 1 220-1 290 2v12Z', we), pfad('M704 288Q708 264 720 262H892Q904 264 908 288Q898 293 890 284Q876 292 860 285Q842 292 826 285Q810 292 792 285Q774 292 758 285Q744 293 730 284Q716 292 704 288Z', we),
              pfad('M904 426Q903 413 916 412H1050Q1062 413 1061 426Q1051 430 1041 424Q1023 430 1007 424Q989 430 973 424Q955 430 939 424Q921 430 904 426Z', we), pfad('M536 424Q536 413 548 413H592Q604 413 604 424Q594 429 584 423Q570 429 558 423Q546 429 536 424Z', we),
              pfad('M1158 445Q1172 427 1192 427H1214Q1236 427 1248 445Q1236 448 1226 442Q1212 447 1202 442Q1190 447 1180 443Q1168 449 1158 445Z', we)]
        s.append({'type': 'group', 'translateX': 648, 'translateY': 522, 'scaleX': .62, 'scaleY': .62, 'items': [
            kreis(0, -25, 27, fill='#e6eef5'), kreis(0, -63, 20, fill='#eef4f9'), kreis(0, -97, 15, fill='#f6fafc'), pfad('M-17 -66L-40 -82M17 -66L40 -84', stroke='#5a3f34', breite=3),
            kreis(-5, -98, 2.2, fill=linie), kreis(5, -98, 2.2, fill=linie), kreis(0, -70, 2.2, fill=linie), kreis(0, -58, 2.2, fill=linie), pfad('M0 -95L17 -91L0 -88Z', '#ff8a3c'),
            pfad('M-14 -84Q0 -76 14 -84L15 -78Q0 -69 -15 -78ZM6 -79H15L17 -59L8 -58Z', '#d8453e'), pfad('M-19 -108H19V-104H-19ZM-12 -130H12V-107H-12Z', linie), pfad('M-12 -113H12V-108H-12Z', '#d8453e')]})
    return f, {'type': 'AVG', 'version': '1.2', 'width': 960, 'height': h, 'viewportWidth': 960, 'viewportHeight': h,
               'items': [{'type': 'group', 'translateX': -X0, 'translateY': dy, 'items': hint + s}]}


# Leitungen: gerade Stuecke in Szenen-Koordinaten
WEGE = [('netz_akku', 50, '#8f83d6', [(412, 520), (412, 562), (572, 562), (572, 520)], (492, 556)),
        ('netz_haus', 0, '#8f83d6', [(392, 520), (392, 588), (752, 588), (752, 520)], (660, 582)),
        ('netz_auto', 50, '#e0669a', [(376, 520), (376, 606), (1176, 606), (1176, 520)], (1040, 600)),
        ('akku_haus', 0, '#36a873', [(602, 494), (722, 494)], (660, 480)),
        ('pv', 0, '#d9a21b', [(716, 340), (604, 424)], (636, 372))]


def text(t, x, y, b, gr, k, farbe='#ffffff', fett='700', rechts=False, mitte=False, **mehr):
    c = {'type': 'Text', 'text': t, 'position': 'absolute', 'left': x * k, 'top': y * k, 'width': b * k, 'fontSize': gr * k, 'color': farbe, 'fontWeight': fett, 'lineHeight': 1.15,
         'textAlign': 'right' if rechts else 'center' if mitte else 'left'}
    c.update(mehr)
    return c


def rahmen(x, y, b, h, r, farbe, k, **mehr):
    c = {'type': 'Frame', 'position': 'absolute', 'left': x * k, 'top': y * k, 'width': b * k, 'height': h * k, 'borderRadius': r * k, 'backgroundColor': farbe}
    c.update(mehr)
    return c


MASSE = {'left', 'top', 'width', 'height', 'fontSize', 'borderRadius', 'borderWidth', 'translateX', 'translateY'}


# Zahlen (Szene ist 960 breit) in Anteile der Bildschirmbreite: die gemeldete Pixeldichte stimmt nicht immer
def in_breite(o):
    if isinstance(o, list):
        return [in_breite(x) for x in o]
    if not isinstance(o, dict):
        return o
    return {n: '%.4fvw' % (w / 9.6) if n in MASSE and isinstance(w, (int, float)) else in_breite(w) for n, w in o.items()}


def dokument(d, breite, hoehe, runde):
    H = 960 * hoehe / breite
    breite, hoehe, k = 960, H, 1
    boden = H - 190
    f, avg = szene(d, H, boden)
    teile, anim = [], []
    vektor = lambda quelle, **m: dict({'type': 'VectorGraphic', 'source': quelle, 'position': 'absolute', 'left': 0, 'top': 0, 'width': breite, 'height': hoehe, 'scale': 'fill'}, **m)
    teile.append(vektor('szene'))
    grafiken = {'szene': avg}
    # Leitungen mit wandernden Punkten: jedes gerade Stueck verschiebt seine Punkte um genau einen Abstand
    rohre, zahlen = [], []
    for name, ab, farbe, punkte, (tx, ty) in WEGE:
        watt = d[name]
        if watt <= ab:
            continue
        p = [(x - X0, y + boden - BODEN) for x, y in punkte]
        linie = 'M' + 'L'.join('%g %g' % q for q in p)
        rohre += [pfad(linie, stroke='#14222a', breite=15), pfad(linie, stroke=farbe, breite=10)]
        dauer = round(max(500, 1500 - watt / 2.5))
        for i, ((x1, y1), (x2, y2)) in enumerate(zip(p, p[1:])):
            n = max(1, round(math.hypot(x2 - x1, y2 - y1) / 20))
            sx, sy, kid = (x2 - x1) / n, (y2 - y1) / n, 'p_%s_%d' % (name, i)
            teile.append({'type': 'Container', 'id': kid, 'position': 'absolute', 'left': 0, 'top': 0, 'width': breite, 'height': hoehe,
                          'items': [rahmen(x1 + sx * j - 3, y1 + sy * j - 3, 6, 6, 3, '#ffffff', k) for j in range(n)]})
            anim.append({'type': 'AnimateItem', 'componentId': kid, 'duration': dauer, 'easing': 'linear', 'repeatCount': int(TAKT * 3 / dauer),
                         'value': [{'property': 'transform', 'from': [{'translateX': 0, 'translateY': 0}], 'to': [{'translateX': sx * k, 'translateY': sy * k}]}]})
        zahlen.append(text(zahl(watt) + ' W', tx - X0 - 60, ty + boden - BODEN - 25, 120, 17, k, mitte=True))
    grafiken['rohre'] = {'type': 'AVG', 'version': '1.2', 'width': 960, 'height': H, 'viewportWidth': 960, 'viewportHeight': H, 'items': rohre or [pfad('M0 0Z')]}
    teile.insert(1, vektor('rohre'))
    # Schnee und Regen: ein Muster in doppelter Hoehe, das endlos durchlaeuft
    if f['schnee'] or f['regen']:
        r, stuecke = random.Random(7), []
        for _ in range(70 if f['schnee'] else 60):
            x, y, g = r.uniform(0, 960), r.uniform(0, boden), r.uniform(1.4, 3.4)
            for o in (0, boden):
                stuecke.append(kreis(x, y + o, g, fill='#ffffff', fillOpacity=.85) if f['schnee'] else pfad('M%.0f %.0fl-3 16' % (x, y + o), stroke='#cfe2f2', breite=1.6, strokeOpacity=.6))
        grafiken['fall'] = {'type': 'AVG', 'version': '1.2', 'width': 960, 'height': 2 * boden, 'viewportWidth': 960, 'viewportHeight': 2 * boden, 'items': stuecke}
        dauer = 9000 if f['schnee'] else 1100
        teile.append({'type': 'Frame', 'position': 'absolute', 'left': 0, 'top': 0, 'width': breite, 'height': boden * k, 'overflow': 'hidden', 'backgroundColor': 'transparent',
                      'item': {'type': 'VectorGraphic', 'id': 'fall', 'source': 'fall', 'position': 'absolute', 'left': 0, 'top': -boden * k, 'width': breite, 'height': 2 * boden * k, 'scale': 'fill'}})
        anim.append({'type': 'AnimateItem', 'componentId': 'fall', 'duration': dauer, 'easing': 'linear', 'repeatCount': int(TAKT * 3 / dauer),
                     'value': [{'property': 'transform', 'from': [{'translateY': 0}], 'to': [{'translateY': boden * k}]}]})
    teile += zahlen
    # Kopf
    w, unter = d['wetter'], []
    if d['gespart'] is not None:
        unter.append('%s € gespart' % zahl(d['gespart'], 2))
    if w.get('temp') is not None:
        unter.append('%s °C, %s' % (zahl(w['temp'], 1), w.get('description', '')))
    teile += [text(satz(d), 28, 22, 560, 36, k, maxLines=2), text('  ·  '.join(unter), 28, 112, 560, 19, k, '#e3ecf2', '500', maxLines=1),
              text(('Achtung, Daten von ' if d['alt'] else 'Stand ') + d['stand'].strftime('%H:%M') + ' Uhr', 28, 138, 400, 16, k, '#ffc53d' if d['alt'] else '#c9d8e2', '500')]
    # Strompreis
    if d['preise']:
        p = d['preise']
        v = [q['price'] for q in p]
        lo, sp = min(v), (max(v) - min(v)) or .001
        teile += [rahmen(712, 20, 224, 158, 20, '#102033e0', k), text('Strompreis jetzt', 730, 30, 190, 15, k, '#dbe6ec', '500'), text(zahl(v[0] * 100, 1), 730, 48, 110, 36, k),
                  text('ct/kWh', 812, 66, 60, 15, k, '#dbe6ec', '500'), text(STUFE.get(p[0]['level'], ''), 730, 92, 190, 15, k)]
        for i, q in enumerate(p):
            bh = 14 + (q['price'] - lo) / sp * 32
            teile.append(rahmen(730 + i * 32, 164 - bh, 28, bh, 4, FARBE.get(q['level'], '#a9b2bb'), k, borderColor='#ffffff', borderWidth=2 * k if i == 0 else 0))
    # Werte
    z = 'lädt' if d['bilanz'] > 0 else 'entlädt' if d['bilanz'] < 0 else 'Ruhe'
    for i, (n, wert, zusatz, farbe) in enumerate([('PV Solar', d['pv'], '', '#ffc53d'), ('Haus', d['haus'], '', '#5fa8ff'), ('Stromnetz', d['netz'], '', '#a99cf5'), ('Batterie', abs(d['bilanz']), '%s, %s %%' % (z, zahl(d['soc'])), '#4cd39a')]):
        x = 22 + i * 224 - (6 * i if i < 3 else 18)
        b = 206 if i < 3 else 262
        teile += [rahmen(x, H - 92, b, 74, 16, '#102033e0', k), rahmen(x + 15, H - 77, 11, 11, 3, farbe, k), text(n, x + 34, H - 82, b - 40, 16, k, '#dbe6ec', '500'),
                  text(zahl(wert) + ' W', x + 15, H - 60, 130, 29, k)]
        if zusatz:
            teile.append(text(zusatz, x + 118, H - 51, b - 130, 17, k, '#e3ecf2', '500', rechts=True))
    # Eigene Spuren (sequencer): Befehle auf der Standard-Spur stoppt der Echo bei jeder Beruehrung
    folge, takt = [{'type': 'Parallel', 'sequencer': 'bewegung', 'commands': anim}] if anim else [], []
    if runde < RUNDEN:
        neu = lambda grund: {'type': 'SendEvent', 'sequencer': grund, 'arguments': [grund, runde + 1, '${environment.animation}']}
        folge.append({'type': 'Sequential', 'sequencer': 'neu', 'commands': [{'type': 'Idle', 'delay': TAKT}, neu('neu')]})
        # Rueckfall, falls die Befehle beim Anzeigen gar nicht gestartet sind
        takt = [{'minimumDelay': TAKT, 'when': '${elapsedTime > %d}' % (TAKT + 4000), 'commands': [neu('takt')]}]
    return {'type': 'APL', 'version': '1.6', 'theme': 'dark', 'settings': {'idleTimeout': TAKT * 3}, 'graphics': grafiken,
            'onMount': in_breite(folge), 'handleTick': takt,
            'mainTemplate': {'items': [{'type': 'Frame', 'width': '100vw', 'height': '100vh', 'backgroundColor': f['farben'][0],
                                        'background': {'type': 'linear', 'colorRange': f['farben'], 'inputRange': [0, .5, .85], 'angle': 180},
                                        'item': {'type': 'Container', 'width': '100vw', 'height': '100vh', 'items': in_breite(teile)}}]}}


# ── Alexa ────────────────────────────────────────────────────────
def bildschirm(event):
    c = event.get('context', {})
    if 'Alexa.Presentation.APL' not in c.get('System', {}).get('device', {}).get('supportedInterfaces', {}):
        return None
    v = c.get('Viewport') or {}  # nur das Seitenverhaeltnis zaehlt
    return v.get('currentPixelWidth') or v.get('pixelWidth') or 960, v.get('currentPixelHeight') or v.get('pixelHeight') or 600


def antwort(sprache=None, ende=None, direktiven=None):
    r = {}
    if sprache:
        r['outputSpeech'] = {'type': 'PlainText', 'text': sprache}
    if direktiven:
        r['directives'] = direktiven
    if ende is not None:  # ohne Angabe bleibt das Bild stehen und das Mikrofon aus
        r['shouldEndSession'] = ende
    return {'version': '1.0', 'response': r}


def lambda_handler(event, context):
    anfrage = event['request']
    art, absicht, runde = anfrage['type'], anfrage.get('intent', {}).get('name', ''), 0
    if art == 'SessionEndedRequest':
        print('Ende:', anfrage.get('reason'))
        if anfrage.get('error'):
            print('Fehler von Alexa:', json.dumps(anfrage['error']))
        return antwort()
    if absicht in ('AMAZON.StopIntent', 'AMAZON.CancelIntent', 'AMAZON.NavigateHomeIntent'):
        print('Ende durch Befehl:', absicht)
        return antwort(ende=True)
    if absicht == 'AMAZON.HelpIntent':
        return antwort('Ich zeige dir, woher dein Strom gerade kommt, wie voll der Akku ist und was Strom kostet. Sag einfach: Alexa, öffne mein Energiehaus.', True)
    if art == WELT + 'UserEvent':
        werte = anfrage.get('arguments') or ['', 0]
        runde = int(werte[1])
        if runde == 1 or werte[0] != 'neu':
            print('Aktualisierung:', json.dumps(werte))
    elif art not in ('LaunchRequest', 'IntentRequest'):
        if art == WELT + 'RuntimeError':
            print('Anzeigefehler:', json.dumps(anfrage.get('errors')))
        return antwort()
    d, schirm = laden(), bildschirm(event)
    if not d:
        return antwort(None if runde else 'Die Solix Seite ist gerade nicht erreichbar.', None if runde else True)
    if not schirm:
        return antwort(ansage(d), True)
    b, h = schirm
    if not runde:
        geraet = event['context']['System']['device']['supportedInterfaces']['Alexa.Presentation.APL']
        print('Bildschirm:', b, h, json.dumps(geraet))
    return antwort(None if runde else ansage(d), None, [{'type': WELT + 'RenderDocument', 'token': 'solix', 'document': dokument(d, b, h, runde)}])
