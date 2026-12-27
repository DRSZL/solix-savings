// Macht aus der Dashboard-Seite die kompakte Widget-Ansicht. Wird nur im Widget geladen, die Seite selbst bleibt unverändert.
(function () {
  if (window.top !== window) return;
  var page = /^https?:$/.test(location.protocol); // sonst steht hier der Hinweis „nicht erreichbar“, der nur Leiste und Ziehen braucht
  var css = !page ? '' : `
  html,body{overflow:hidden!important;height:100%;background:#16262c!important;user-select:none;-webkit-user-select:none;cursor:default}
  nav,main,footer,.replay,#top,#six,#nx,#price span,#price #lvl,#c-car{display:none!important}
  #live{height:100vh}
  #live>.w{width:auto!important;height:100vh;margin:0!important;padding:0 14px;display:flex;flex-direction:column;box-sizing:border-box}
  #live .lead{flex-direction:row!important;justify-content:space-between;gap:10px!important;padding-top:13px!important}
  #live h1{font-size:16px!important;line-height:1.17!important;letter-spacing:-.02em!important;min-height:0!important;max-width:190px!important}
  #live .lead>div:first-child{min-width:0;flex:1}#live .lead p{width:284px;max-width:none!important;font-size:12px!important;margin-top:4px!important;line-height:1.35}
  #live.lang .lead p{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#live:has(#stale[style*=block]) .lead p{display:none}
  #flows .ft{font-size:42px;stroke-width:9px}
  #price{display:block!important;width:auto!important;padding:4px 10px 5px!important;border-radius:11px!important;align-self:flex-start;flex:none}
  #price strong{font-size:17px!important;white-space:nowrap}#price strong small{font-size:11px!important;margin-left:3px!important}
  #stale{font-size:12px!important;padding:6px 10px!important;margin-top:8px!important;border-radius:9px!important}
  #live .stage{margin-top:auto;padding-top:0!important;height:auto!important}
  #chips{grid-template-columns:1fr 1fr!important;gap:6px!important;margin-inline:-14px!important;padding:2px 10px 10px!important}
  #live .chip{position:relative!important;left:auto!important;top:auto!important;padding:6px 9px 7px!important;border-radius:11px!important;grid-column:auto!important;min-width:0}
  #live .chip span{font-size:11px!important;gap:5px!important}#live .chip span i{width:7px!important;height:7px!important}
  #live .chip b{font-size:16px!important}#live .chip b small{font-size:11px!important}
  #live .chip em{display:none!important}#live #c-bat em{display:block!important;position:absolute;right:9px;top:6px;font-size:11px!important}`;
  css += `
  #wb{position:fixed;top:9px;right:24px;z-index:99;display:flex;gap:2px;padding:3px;border-radius:12px;background:#0b1a28f2;opacity:0;transition:opacity .15s}
  html.einst #wb{right:8px}
  html:hover #wb,#wb:focus-within{opacity:1}
  #wb button{width:28px;height:28px;border:0;border-radius:9px;background:none;color:#fff;display:grid;place-items:center;cursor:pointer}
  #wb button:hover,#wb button:focus-visible{background:#ffffff2b;outline:none}#wb button.on,html.einst #wb #wb-menu{color:#ffc53d}
  #wb svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}`;
  var send = function (m) { window.chrome.webview.postMessage(m); };
  var panel = function (how) { dispatchEvent(new CustomEvent('solix-einst', { detail: how })); };
  // Eigener Ausschnitt der Szene: alles vom Mast bis zum Auto passt neben die Seitenpunkte, Sonne und Mond ziehen rechts neben dem Haus durch den freien Himmel.
  // Die Funktionen der Seite sind von hier aus nicht erreichbar, deshalb werden ihre fertigen Werte nach jeder Änderung angepasst.
  function szene() {
    var $ = function (i) { return document.getElementById(i); }, sc = $('scene'), li = $('lines'), box = '';
    if (!sc || !li || !$('sunG') || !$('moonG') || !$('man')) return;
    function ausschnitt() {
      var W = $('live').clientWidth, H = parseFloat(sc.style.height); if (!W || !H) return;
      var k = W / 1040, boden = H - 150 * W / 950; // Bodenlinie dort lassen, wo die Seite Regen und Schnee auftreffen lässt
      box = '325 ' + (520 - boden / k).toFixed(1) + ' 1040 ' + (H / k).toFixed(1);
      [sc, li].forEach(function (e) { if (e.getAttribute('viewBox') !== box) e.setAttribute('viewBox', box); });
      $('man').style.transform = 'translate(1019px,520px) scale(.9)'; // dort, wohin die Flocken fliegen
    }
    function himmel() {
      [['sunG', 1], ['moonG', 1.45]].forEach(function (x) {
        var e = $(x[0]), m = /translate\(([-\d.]+)/.exec(e.getAttribute('transform') || ''); if (!m) return;
        var q = (m[1] - 330) / 1000; e.style.transform = 'translate(' + (985 + q * 240) + 'px,' + (400 - Math.sin(Math.PI * q) * 145) + 'px) scale(' + x[1] + ')';
      });
    }
    new MutationObserver(ausschnitt).observe(sc, { attributes: true, attributeFilter: ['viewBox', 'style'] });
    var o = new MutationObserver(himmel); [$('sunG'), $('moonG')].forEach(function (e) { o.observe(e, { attributes: true, attributeFilter: ['transform'] }); });
    // Watt-Zahlen an freie Stellen: Solar links neben dem Dach, alles andere in der Erde neben seiner Leitung. Erkannt werden sie an der Stelle, die die Seite ihnen gibt.
    function zahlen() {
      var t = {}; [].forEach.call(document.querySelectorAll('#flows .ft'), function (e) { t[e.getAttribute('x')] = e; });
      function an(e, x, y, a) { if (e) { e.setAttribute('x', x); e.setAttribute('y', y); e.style.textAnchor = a; } }
      var sonne = t[678], akkuHaus = t[647], netzAkku = t[501], netzHaus = t[690], akkuAuto = t[900], netzAuto = t[740];
      an(sonne, 640, 335, 'end'); an(netzAkku, 578, 565, 'start'); an(netzHaus, 824, 598, 'start');
      if (netzAkku) an(akkuHaus, 824, 558, 'start'); else an(akkuHaus, 678, 565, 'middle');
      an(akkuAuto, 1096, 563, 'start'); an(netzAuto, 1096, akkuAuto ? 608 : 585, 'start');
    }
    new MutationObserver(zahlen).observe($('flows'), { childList: true });
    ausschnitt(); himmel(); zahlen();
  }
  function start() {
    var s = document.createElement('style'); s.textContent = css; document.head.appendChild(s);
    var b = document.createElement('div'); b.id = 'wb';
    [['vordergrund', 'Immer im Vordergrund', '<path d="M7 3h6l-1 6 3 3H5l3-3zM10 12v6"/>'], ['page', 'Ganze Seite öffnen', '<path d="M8 4H4v12h12v-4M11 3h6v6M17 3l-8 8"/>'], ['menu', 'Einstellungen', '<path d="M4 6h12M4 10h12M4 14h12"/>'], ['hide', 'Ausblenden (Symbol neben der Uhr holt es zurück)', '<path d="M5 5l10 10M15 5L5 15"/>']].forEach(function (x) {
      var e = document.createElement('button'); e.title = x[1]; e.setAttribute('aria-label', x[1]); e.id = 'wb-' + x[0]; e.innerHTML = '<svg viewBox="0 0 20 20">' + x[2] + '</svg>'; e.onclick = function () { if (x[0] === 'menu') panel('um'); else send(x[0]); }; b.appendChild(e); });
    document.body.appendChild(b);
    window.chrome.webview.addEventListener('message', function (e) { if (e.data && e.data.groesse) document.getElementById('wb-vordergrund').classList.toggle('on', e.data.vordergrund === '1'); });
    addEventListener('mousedown', function (e) { if (e.button === 0 && !e.target.closest('#wb,#wd,#we button')) { e.preventDefault(); send('drag'); } });
    addEventListener('contextmenu', function (e) { e.preventDefault(); panel('auf'); });
    if (page) { // dreizeilige Überschrift: Zeile darunter kürzen, damit sie nicht auf dem Dach liegt
      var h = document.querySelector('#live h1'); if (h) new ResizeObserver(function () { document.getElementById('live').classList.toggle('lang', h.offsetHeight > 45); }).observe(h);
      szene(); dispatchEvent(new Event('resize'));
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
