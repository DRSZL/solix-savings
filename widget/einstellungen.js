// Einstellungsseite im Widget. Sie liegt über den anderen Seiten und funktioniert auch, wenn die Solix-Seite nicht erreichbar ist.
(function () {
  if (window.top !== window) return;
  var root, el, send = function (m) { window.chrome.webview.postMessage(m); };
  var css = `
  #we{--f:#16262c;--k:#22363e;--t:#fff;--s:#b9cad4;--l:#ffffff1f;--r:#14232a;--h:#3f5863;--a:#ffc53d;--ab:#ffc53d2e;--an:#4cc983;--aus:#ffffff3d;
    position:fixed;inset:0;z-index:98;box-sizing:border-box;padding:11px 14px 0;display:flex;flex-direction:column;gap:8px;outline:none;background:var(--f);color:var(--t);
    font:600 12.5px/1.3 "Segoe UI Variable Text","Segoe UI",sans-serif;letter-spacing:0;text-align:left;user-select:none;-webkit-user-select:none;cursor:default;opacity:0;visibility:hidden;transition:opacity .16s,visibility .16s}
  html.hell #we{--f:#f1f4f6;--k:#fff;--t:#16242b;--s:#55656e;--l:#16242b1a;--r:#e3e9ec;--h:#fff;--a:#0b62a8;--ab:#0b62a81f;--an:#15924f;--aus:#16242b40}
  html.einst #we{opacity:1;visibility:visible}
  #we *{box-sizing:border-box}#we button{font:inherit;color:inherit;border:0;margin:0;background:none;cursor:pointer;letter-spacing:0}
  #we button:focus-visible{outline:2px solid var(--a);outline-offset:1px}
  #we header{display:flex;align-items:center;gap:10px;height:31px;font-size:13px}
  #we .pill{height:26px;padding:0 13px;border-radius:13px;background:var(--ab);color:var(--a);font-size:12px;white-space:nowrap}#we .pill:hover{filter:brightness(1.12)}#we .pill:disabled{background:var(--l);color:var(--s);cursor:default;filter:none}
  #we .card{background:var(--k);border-radius:14px;padding:0 14px}
  #we .seg{display:grid;grid-template-columns:repeat(3,1fr);flex:none;width:180px;padding:3px;border-radius:9px;background:var(--r)}
  #we .seg button{height:23px;padding:0;border-radius:7px;font-size:12px;font-weight:500;color:var(--s)}#we .seg button:hover{color:var(--t)}
  #we .seg button[aria-checked=true]{background:var(--h);color:var(--t);font-weight:600}
  #we .zeile{display:flex;align-items:center;justify-content:space-between;width:100%;height:42px;padding:0;text-align:left}
  #we .zeile+.zeile{border-top:1px solid var(--l)}#we .zeile small{display:block;font-size:11px;font-weight:400;color:var(--s)}
  #we .zeile i{flex:none;width:38px;height:22px;border-radius:11px;background:var(--aus);position:relative;transition:background .15s}
  #we .zeile i::after{content:"";position:absolute;left:2px;top:2px;width:18px;height:18px;border-radius:9px;background:#fff;transition:left .15s}
  #we .zeile[aria-checked=true] i{background:var(--an)}#we .zeile[aria-checked=true] i::after{left:18px}
  @media(prefers-reduced-motion:reduce){#we,#we i,#we i::after{transition:none!important}}`;
  var seg = function (key, title, list) { return '<div class="zeile"><div id="we-' + key + '">' + title + '</div><div class="seg" role="radiogroup" aria-labelledby="we-' + key + '">' + list.map(function (x) { return '<button role="radio" data-k="' + key + '" data-v="' + x[0] + '">' + x[1] + '</button>'; }).join('') + '</div></div>'; };
  var sw = function (key, title) { return '<button class="zeile" role="switch" data-k="' + key + '">' + title + '<i></i></button>'; };
  function open(on) {
    if (!el || root.classList.contains('einst') === on) return;
    root.classList.toggle('einst', on);
    ['live', 'wp', 'wd'].forEach(function (i) { var e = document.getElementById(i); if (e) e.inert = on; });
    if (on) el.focus({ preventScroll: true }); else if (document.activeElement) document.activeElement.blur();
  }
  function show(c) { // c = Stand aus dem Programm: groesse, thema, hell, vordergrund, autostart, standard
    root.classList.toggle('hell', c.hell === '1');
    [].forEach.call(el.querySelectorAll('[data-k]'), function (b) { b.setAttribute('aria-checked', c[b.dataset.k] === (b.dataset.v || '1')); });
    document.getElementById('we-pos').textContent = c.standard === '1' ? 'Standard, unten rechts' : 'Selbst verschoben';
    el.querySelector('[data-do=standard]').disabled = c.standard === '1';
  }
  function start() {
    root = document.documentElement; // gibt es beim Laden des Skripts noch nicht
    var s = document.createElement('style'); s.textContent = css; document.head.appendChild(s);
    el = document.createElement('section'); el.id = 'we'; el.tabIndex = -1; el.setAttribute('aria-label', 'Einstellungen');
    el.innerHTML = '<header><button class="pill" data-do="back">Zurück</button><span>Einstellungen</span></header>' +
      '<div class="card">' + seg('groesse', 'Größe', [['0.88', 'Klein'], ['1', 'Normal'], ['1.2', 'Groß']]) + seg('thema', 'Darstellung', [['Windows', 'Windows'], ['Hell', 'Hell'], ['Dunkel', 'Dunkel']]) + '</div>' +
      '<div class="card">' + sw('vordergrund', 'Immer im Vordergrund') + sw('autostart', 'Mit Windows starten') +
      '<div class="zeile"><span>Position<small id="we-pos"></small></span><button class="pill" data-do="standard">Zurücksetzen</button></div>' +
      '<div class="zeile"><span>Ganze Seite<small>Öffnet das Dashboard im Browser</small></span><button class="pill" data-do="page">Öffnen</button></div></div>';
    document.body.appendChild(el);
    el.addEventListener('click', function (e) { var b = e.target.closest('button'); if (!b) return;
      if (b.dataset.do === 'back') open(false); else if (b.dataset.do) send(b.dataset.do); else send(b.dataset.k + (b.dataset.v ? '=' + b.dataset.v : '')); });
    addEventListener('keydown', function (e) { if (e.key === 'Escape') open(false); });
    addEventListener('solix-einst', function (e) { open(e.detail === 'um' ? !root.classList.contains('einst') : true); });
    window.chrome.webview.addEventListener('message', function (e) { if (e.data === 'einst') open(true); else if (e.data && e.data.groesse) show(e.data); });
    send('ready');
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
