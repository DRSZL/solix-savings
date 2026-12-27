// Weitere Widget-Seiten (Strompreis, Akku, Heute, Ersparnis). Liest nur mit, was die Dashboard-Seite ohnehin lädt: keine zusätzlichen Abfragen.
(function () {
  if (window.top !== window || !/^https?:$/.test(location.protocol)) return;
  var D = {}, el = {}, cur = 0, N = 5, busy = 0;
  var names = ['Live', 'Strompreis', 'Akku', 'Heute', 'Ersparnis'];
  var keep = { '/api/stats': 'stats', '/api/prices?offset=0': 'prices', '/api/snapshots?hours=24': 'day', '/api/snapshots?hours=1': 'last', '/api/bat_ratio': 'ratio', '/api/breakeven': 'be', '/api/weather': 'wx' };
  var orig = window.fetch;
  window.fetch = function (u) {
    var p = orig.apply(this, arguments), k = keep[String(u).replace(location.origin, '')];
    if (k) p.then(function (r) { return r.ok ? r.clone().json() : null; }).then(function (j) { if (j && !j.error) { D[k] = j; draw(); } }).catch(function () {});
    return p;
  };
  var css = `
  html{--w-t:#fff;--w-s:#c9d8e2;--w-m:#dbe6ec;--w-kf:#0b1a24b8;--w-bg:linear-gradient(#1f4468,#16262c 72%);--w-n:#ffffff59;--w-g:#ffffff2e;--w-gain:#4cc983;--w-loss:#f27a72;--w-u:#16262c}
  html.hell{--w-t:#16242b;--w-s:#4c5d67;--w-m:#3a4b55;--w-kf:#ffffffd9;--w-bg:linear-gradient(#cfe3f1,#eef3f5 72%);--w-n:#16242b73;--w-g:#16242b24;--w-gain:#1f9a55;--w-loss:#d2453b;--w-u:#eef3f5}
  #wp{position:fixed;inset:0;z-index:50;pointer-events:none;overflow:hidden}
  #live,.wp{transition:transform .38s cubic-bezier(.3,.7,.2,1),visibility .38s}
  .wp{position:absolute;inset:0;box-sizing:border-box;padding:13px 30px 12px 16px;display:flex;flex-direction:column;color:var(--w-t);background:var(--w-bg);pointer-events:auto;font-variant-numeric:tabular-nums}
  .wp.off,#live.off{visibility:hidden}
  .wp h2{margin:0;font-size:13px;font-weight:600;line-height:1.3;color:var(--w-s);letter-spacing:0}
  .wp .big{margin:1px 0 0;font-size:30px;font-weight:700;line-height:1.15;letter-spacing:-.03em}.wp .big small{font-size:14px;font-weight:600;letter-spacing:0;margin-left:5px;color:var(--w-m)}
  .wp .say{margin:3px 0 0;font-size:13px;line-height:1.35;color:var(--w-m);min-height:18px}.wp .say b{color:var(--w-t)}
  .wp .plot{flex:1;min-height:0;margin:8px 0 0;position:relative}.wp .plot svg{position:absolute;inset:0;width:100%;height:100%;display:block}
  .wp .plot text{fill:var(--w-s);font-size:11px}.wp .plot .jetzt{fill:var(--w-t);font-weight:700}
  .wp .row{display:grid;grid-auto-flow:column;grid-auto-columns:auto;gap:6px;margin:9px -16px 0 0}
  .wp .row div{background:var(--w-kf);border-radius:11px;padding:6px 8px 7px;min-width:0}.wp .row span{display:block;font-size:11px;color:var(--w-s);white-space:nowrap}.wp .row b{font-size:15px;white-space:nowrap;letter-spacing:-.01em}.wp .row b small{font-size:11px;font-weight:600;margin-left:2px}
  .wp .bar{height:8px;border-radius:4px;background:var(--w-g);margin-top:9px;overflow:hidden}.wp .bar i{display:block;height:100%;border-radius:4px;background:var(--w-gain)}
  #wd{position:fixed;right:0;top:50%;transform:translateY(-50%);z-index:98;display:flex;flex-direction:column;padding:4px 0;border-radius:12px 0 0 12px;background:#0b1a2880}
  #wd button{width:20px;height:19px;padding:0;border:0;background:none;display:grid;place-items:center;cursor:pointer;outline:none}
  #wd button i{width:7px;height:7px;border-radius:5px;background:#ffffff80;transition:height .25s,background .25s}#wd button:hover i{background:#fff}#wd button:focus-visible i{outline:2px solid #fff;outline-offset:2px}
  #wd button[aria-current=true] i{height:15px;background:#fff}
  @media(prefers-reduced-motion:reduce){#live,.wp,#wd button i{transition:none}}`;
  var LVN = { VERY_CHEAP: 'sehr günstig', CHEAP: 'günstig', NORMAL: 'normal', EXPENSIVE: 'teuer', VERY_EXPENSIVE: 'sehr teuer' }, LVC = { VERY_CHEAP: '#1f9a55', CHEAP: '#4cc983', NORMAL: '#e3ab2b', EXPENSIVE: '#ee6a5f', VERY_EXPENSIVE: '#c93434' };
  var GAIN = 'var(--w-gain)', LOSS = 'var(--w-loss)', WD = ['So', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa'], MO = ['Jan', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun', 'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez'];
  var utc = function (s) { return +new Date(s.replace(' ', 'T') + 'Z'); }, p2 = function (n) { return (n < 10 ? '0' : '') + n; };
  var hm = function (t) { t = new Date(t); return p2(t.getHours()) + ':' + p2(t.getMinutes()); }, iso = function (d) { return d.getFullYear() + '-' + p2(d.getMonth() + 1) + '-' + p2(d.getDate()); };
  var fx = function (v, d) { return v == null || !isFinite(v) ? '–' : Number(v).toLocaleString('de-DE', { minimumFractionDigits: d, maximumFractionDigits: d }).replace('-', '−'); };
  var sg = function (v, d) { var t = fx(v, d); return /^[−–]/.test(t) ? t : '+' + t; }, sum = function (a, k) { return a.reduce(function (s, r) { return s + (r[k] || 0); }, 0); };
  var day = function (t) { var d = new Date(t), n = new Date(), m = new Date(n); m.setDate(n.getDate() + 1); return iso(d) === iso(n) ? 'heute' : iso(d) === iso(m) ? 'morgen' : WD[d.getDay()]; };
  var tile = function (n, v, u) { return '<div><span>' + n + '</span><b>' + v + (u ? '<small>' + u + '</small>' : '') + '</b></div>'; };
  var html = function (i, h, b, s, plot, row) { el[i].innerHTML = '<h2>' + h + '</h2><p class="big">' + b + '</p><p class="say">' + s + '</p>' + plot + (row ? '<div class="row">' + row + '</div>' : ''); };
  var box = function (i) { var p = el[i].querySelector('.plot'); return p && p.clientHeight > 20 ? { p: p, w: p.clientWidth, h: p.clientHeight } : null; };
  // Balken um die Nulllinie: a = [{v, c, t(Hinweis), l(Achse), on}]
  function bars(i, a, zero, gap, now) { // now = Lage von „Jetzt“ in Balken
    var b = box(i); if (!b) return; var hi = Math.max.apply(null, a.map(function (x) { return x.v; }).concat(0)), lo = Math.min.apply(null, a.map(function (x) { return x.v; }).concat(0));
    if (!zero) lo = 0; var H = b.h - 17, r = hi - lo || 1, y = function (v) { return 2 + (hi - v) / r * (H - 4); }, w = b.w / a.length, s = '';
    a.forEach(function (x, k) { if (x.v == null) return; var t = Math.min(y(x.v), y(0)), h = Math.max(2, Math.abs(y(x.v) - y(0)));
      s += '<rect data-k="' + k + '" x="' + (k * w + gap / 2).toFixed(1) + '" y="' + t.toFixed(1) + '" width="' + Math.max(1, w - gap).toFixed(1) + '" height="' + h.toFixed(1) + '" rx="' + Math.min(4, w / 4).toFixed(1) + '" style="fill:' + x.c + (x.past ? ';opacity:.38' : '') + '"/>'; });
    var nx = now == null ? -99 : Math.max(17, Math.min(b.w - 17, now * w));
    a.forEach(function (x, k) { if (x.l && (now == null || k * w < nx - 56 || k * w > nx + 22)) s += '<text text-anchor="' + (zero ? 'middle' : 'start') + '" x="' + ((k + (zero ? .5 : 0)) * w).toFixed(1) + '" y="' + (b.h - 3) + '">' + x.l + '</text>'; });
    s += '<path d="M0 ' + y(0).toFixed(1) + 'H' + b.w + '" style="stroke:var(--w-n)"/>';
    if (now != null) { var lx = Math.max(5, now * w).toFixed(1); s += '<path d="M' + lx + ' 4V' + H + '" style="stroke:var(--w-u);stroke-width:5"/><path d="M' + lx + ' 4V' + H + '" style="stroke:var(--w-t);stroke-width:2"/><circle cx="' + lx + '" cy="4" r="4" style="fill:var(--w-t);stroke:var(--w-u);stroke-width:1.5"/><text class="jetzt" text-anchor="middle" x="' + nx.toFixed(1) + '" y="' + (b.h - 3) + '">Jetzt</text>'; }
    b.p.innerHTML = '<svg>' + s + '</svg>'; hover(i, b, function (px) { var x = a[Math.max(0, Math.min(a.length - 1, Math.floor(px / w)))]; return x && x.t; });
  }
  function hover(i, b, f) { var say = el[i].querySelector('.say'), old = say.innerHTML; b.p.onmousemove = function (e) { var t = f(e.clientX - b.p.getBoundingClientRect().left); if (t) say.innerHTML = t; }; b.p.onmouseleave = function () { say.innerHTML = old; }; }
  var wait = function (i, t) { html(i, names[i], '–', t || 'Daten werden geladen …', '', ''); };

  function pPrice() {
    var Q = 9e5, n = Date.now(), a = (D.prices || []).map(function (r) { return { t: utc(r.timestamp), v: r.price * 100, lv: r.level }; }).sort(function (x, y) { return x.t - y.t; }), past = a.filter(function (r) { return r.t + Q <= n && r.t > n - 6 * 36e5; });
    a = a.filter(function (r) { return r.t + Q > n; });
    if (!a.length || a[0].t > n) return wait(1, D.prices ? 'Für jetzt liegt kein Preis vor.' : '');
    var best = null, W = 8; for (var k = 0; k + W <= a.length; k++) { if (a[k + W - 1].t - a[k].t !== (W - 1) * Q) continue; var m = 0; for (var j = 0; j < W; j++) m += a[k + j].v / W; if (!best || m < best.m - 1e-9) best = { m: m, t: a[k].t }; }
    var mx = a.reduce(function (x, y) { return y.v > x.v ? y : x; }), mn = a.reduce(function (x, y) { return y.v < x.v ? y : x; });
    html(1, 'Strompreis jetzt', fx(a[0].v, 1) + '<small>ct/kWh, ' + (LVN[a[0].lv] || '') + '</small>', best ? 'Günstigste 2 Stunden: <b>' + day(best.t) + ' ' + hm(best.t) + ' bis ' + hm(best.t + W * Q) + '</b>, Ø ' + fx(best.m, 1) + ' ct' : '', '<div class="plot"></div>',
      tile('Tiefster, ' + day(mn.t) + ' ' + hm(mn.t), fx(mn.v, 1), 'ct') + tile('Höchster, ' + day(mx.t) + ' ' + hm(mx.t), fx(mx.v, 1), 'ct'));
    var all = past.concat(a), step = all.length > 80 ? 6 : 3; // die letzten 6 Stunden abgeblendet, danach der Marker „Jetzt“
    bars(1, all.map(function (r, k) { var d = new Date(r.t), h = d.getHours(); return { v: r.v, past: k < past.length, c: LVC[r.lv] || '#a9b2bb', l: d.getMinutes() === 0 && h % step === 0 && k > 0 && k < all.length - 6 ? (h ? h + ' Uhr' : WD[d.getDay()]) : '', t: day(r.t) + ' ' + hm(r.t) + ' Uhr: <b>' + fx(r.v, 1) + ' ct</b>, ' + (LVN[r.lv] || '') }; }), false, all.length > 90 ? .6 : 1, past.length + (n - a[0].t) / Q);
  }
  function pBat() {
    var a = (D.day || []).map(function (r) { return { t: utc(r.timestamp), v: r.soc }; }).filter(function (r) { return r.v != null && r.t > Date.now() - 864e5; }).sort(function (x, y) { return x.t - y.t; });
    var L = (D.last || []).concat(D.day || []).reduce(function (x, y) { return !x || y.timestamp > x.timestamp ? y : x; }, null); if (!L) return wait(2);
    var cap = 5.4, k = L.soc / 100 * cap, ch = L.pv_production || 0, out = L.bat_discharge || 0, s = 'Der Akku ist gerade in Ruhe.', dur = function (h) { var m = Math.round(h * 60); return (m >= 60 ? Math.floor(m / 60) + ' h ' : '') + m % 60 + ' min'; };
    if (out > 0) s = 'Gibt <b>' + fx(out, 0) + ' W</b> ab, reicht noch etwa <b>' + dur(Math.max(k - .05 * cap, 0) / (out / 1000)) + '</b>';
    else if (L.grid_to_bat > 0) s = 'Lädt mit <b>' + fx(L.grid_to_bat, 0) + ' W</b> aus dem Netz';
    else if (ch > 0) s = 'Solar liefert gerade <b>' + fx(ch, 0) + ' W</b>';
    var old = a.length ? a[0] : null, R = D.ratio && D.ratio.solar_ratio != null ? D.ratio.solar_ratio * 100 : null;
    html(2, 'Akku', fx(L.soc, 0) + '<small>% voll</small>', s, '<div class="plot"></div>', tile('Gespeichert', fx(k, 1), '/ ' + fx(cap, 1) + ' kWh') + tile('Davon Solar', fx(R, 0), '%') + (a.length ? tile('24 h tief/hoch', fx(Math.min.apply(null, a.map(function (r) { return r.v; })), 0) + ' / ' + fx(Math.max.apply(null, a.map(function (r) { return r.v; })), 0), '%') : ''));
    var b = box(2); if (!b || !old || a.length < 2) return; var x0 = a[0].t, x1 = a[a.length - 1].t, H = b.h - 17, X = function (t) { return (t - x0) / (x1 - x0) * b.w; }, Y = function (v) { return 3 + (100 - v) / 100 * (H - 5); }, step = Math.max(1, Math.floor(a.length / 400)), d = '', g = '', last = 0;
    a.forEach(function (r, i) { if (i % step && i !== a.length - 1) return; d += (d && r.t - last < 18e5 ? 'L' : 'M') + X(r.t).toFixed(1) + ' ' + Y(r.v).toFixed(1); last = r.t; });
    [0, 50, 100].forEach(function (v) { g += '<path d="M0 ' + Y(v) + 'H' + b.w + '" style="stroke:var(--w-g)"/>'; }); g += '<text x="0" y="' + (Y(100) + 11) + '">100 %</text><text x="0" y="' + (Y(50) + 11) + '">50 %</text>';
    var q = new Date(x0); q.setMinutes(0, 0, 0); for (var t = +q; t < x1; t += 36e5) { var h = new Date(t).getHours(); if (t > x0 && h % 6 === 0 && X(t) < b.w - 34) g += '<text x="' + X(t).toFixed(1) + '" y="' + (b.h - 3) + '">' + (h ? h + ' Uhr' : WD[new Date(t).getDay()]) + '</text>'; }
    b.p.innerHTML = '<svg>' + g + '<path d="' + d + '" fill="none" style="stroke:' + GAIN + '" stroke-width="2.5" stroke-linejoin="round"/></svg>';
    hover(2, b, function (px) { var t = x0 + px / b.w * (x1 - x0), r = a.reduce(function (x, y) { return Math.abs(y.t - t) < Math.abs(x.t - t) ? y : x; }); return day(r.t) === 'heute' ? 'Heute ' + hm(r.t) + ' Uhr: <b>' + fx(r.v, 0) + ' %</b>' : WD[new Date(r.t).getDay()] + ' ' + hm(r.t) + ' Uhr: <b>' + fx(r.v, 0) + ' %</b>'; });
  }
  function byDate() { var m = {}; D.stats.daily.forEach(function (d) { m[d.date] = d; }); return m; }
  function pToday() {
    if (!D.stats || !D.stats.daily) return wait(3); var m = byDate(), n = new Date(), t = m[iso(n)], a = [];
    for (var i = 6; i >= 0; i--) { var d = new Date(n.getFullYear(), n.getMonth(), n.getDate() - i), r = m[iso(d)], v = r ? r.gesamt_ersparnis : null; a.push({ v: v, c: v < 0 ? LOSS : GAIN, l: i ? WD[d.getDay()] : 'Heute', t: (i ? WD[d.getDay()] + ' ' + d.getDate() + '.' + (d.getMonth() + 1) + '.' : 'Heute') + ': <b>' + (v == null ? 'keine Daten' : sg(v, 2) + ' €') + '</b>' }); }
    if (!t) return wait(3, 'Für heute gibt es noch keine Daten.');
    html(3, 'Heute gespart', sg(t.gesamt_ersparnis, 2) + '<small>€</small>', 'Solar <b>' + sg(t.pv_ersparnis, 2) + ' €</b>, Laden und Entladen <b>' + sg(t.netz_arbitrage, 2) + ' €</b>', '<div class="plot"></div>', tile('Solar', fx(t.solar_kwh, 1), 'kWh') + tile('Verbrauch', fx(t.total_home_kwh, 1), 'kWh') + tile('Autarkie', fx(t.autarkie_pct, 0), '%'));
    bars(3, a, true, 10);
  }
  function pAll() {
    if (!D.stats || !D.stats.daily) return wait(4); var g = {}, n = new Date(), all = D.stats.daily; all.forEach(function (d) { var k = d.date.slice(0, 7); g[k] = (g[k] || 0) + d.gesamt_ersparnis; });
    var ks = Object.keys(g).sort().slice(-12), cm = iso(n).slice(0, 7), bm = Object.keys(g).reduce(function (x, y) { return g[y] > g[x] ? y : x; }), s = '', b = D.be, plus = '', first = all.reduce(function (x, y) { return y.date < x ? y.date : x; }, '9999');
    if (b && b.kaufpreis) { var got = b.bereits_amortisiert + b.eigen_gesamt, pc = got / b.kaufpreis * 100, r = b.eigen_pro_tag * 30.44, mo = 1; while (mo <= 600 && mo * r < b.restbetrag) mo++;
      s = '<b>' + fx(got, 0) + ' €</b> von ' + fx(b.kaufpreis, 0) + ' € Kaufpreis zurück (' + fx(pc, 0) + ' %)'; plus = '<div class="bar"><i style="width:' + Math.max(0, Math.min(100, pc)) + '%"></i></div>'; var e = new Date(2026, 2 + mo, 1); b = mo > 600 ? 'über 50 Jahre' : MO[e.getMonth()] + ' ' + e.getFullYear(); } else b = '–';
    html(4, 'Gespart seit ' + Number(first.slice(8)) + '. ' + MO[first.slice(5, 7) - 1] + ' ' + first.slice(0, 4), fx(sum(all, 'gesamt_ersparnis'), 2) + '<small>€</small>', s, plus + '<div class="plot"></div>', tile('Dieser Monat', sg(g[cm], 2), '€') + tile('Bester: ' + MO[bm.slice(5) - 1] + ' ' + bm.slice(2, 4), sg(g[bm], 2), '€') + tile('Bezahlt ab ca.', b, ''));
    bars(4, ks.map(function (k) { var v = g[k]; return { v: v, c: v < 0 ? LOSS : GAIN, l: MO[k.slice(5) - 1], t: MO[k.slice(5) - 1] + ' ' + k.slice(0, 4) + ': <b>' + sg(v, 2) + ' €</b>' }; }), true, 8);
  }
  function draw() { if (!el[1]) return; [pPrice, pBat, pToday, pAll].forEach(function (f, i) { if (el[i + 1].querySelector('.plot:hover')) return; try { f(); } catch (e) { console.error('Widget-Seite:', e); wait(i + 1, 'Diese Daten kann ich gerade nicht anzeigen.'); } }); }

  function go(n, quick) {
    n = Math.max(0, Math.min(N - 1, n)); cur = n;
    for (var i = 0; i < N; i++) { el[i].style.transform = i === n ? 'none' : 'translateY(' + (i < n ? -100 : 100) + '%)'; el[i].classList.toggle('off', i !== n); }
    [].forEach.call(document.querySelectorAll('#wd button'), function (b, i) { b.setAttribute('aria-current', i === n); });
    try { sessionStorage.setItem('wp', n); } catch (e) {}
  }
  function start() {
    var s = document.createElement('style'); s.textContent = css; document.head.appendChild(s);
    var w = document.createElement('div'), d = document.createElement('div'); w.id = 'wp'; d.id = 'wd'; el[0] = document.getElementById('live');
    for (var i = 0; i < N; i++) (function (i) {
      if (i) { el[i] = document.createElement('section'); el[i].className = 'wp off'; el[i].setAttribute('aria-label', names[i]); w.appendChild(el[i]); }
      var b = document.createElement('button'); b.title = names[i]; b.setAttribute('aria-label', 'Seite ' + names[i]); b.innerHTML = '<i></i>'; b.onclick = function () { go(i); }; d.appendChild(b); })(i);
    document.body.appendChild(w); document.body.appendChild(d);
    var acc = 0, lastT = 0; // ein Radklick oder eine Wischbewegung = eine Seite
    var set = function () { return document.documentElement.classList.contains('einst'); }; // Einstellungen offen: nicht blättern
    addEventListener('wheel', function (e) { e.preventDefault(); if (e.ctrlKey || set()) return; var t = Date.now(), quiet = t - lastT; lastT = t; if (quiet > 160) acc = 0; if (t < busy) return; acc += e.deltaY; if (Math.abs(acc) >= 40) { go(cur + (acc > 0 ? 1 : -1)); acc = 0; busy = t + 420; } }, { passive: false });
    addEventListener('keydown', function (e) { var k = { ArrowDown: cur + 1, PageDown: cur + 1, ArrowUp: cur - 1, PageUp: cur - 1, Home: 0, End: N - 1 }[e.key]; if (k != null && !set()) { e.preventDefault(); go(k); } });
    addEventListener('resize', draw); setInterval(draw, 60000);
    var n = 0; try { n = +sessionStorage.getItem('wp') || 0; } catch (e) {} go(n); draw();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
