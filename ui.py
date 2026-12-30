"""GiftLedger dashboard: one server-rendered HTML page, inline CSS/JS only.

Modern holiday redesign: serif display headings, system sans body, tabular
numerals, cream cards on pine, one knit stripe, quiet snow, a live evidence
strip and per-row verdict badges.  No external fonts, scripts or images.
"""
from __future__ import annotations

import html

_CSS = r"""
:root{--pine:#0B3D2E;--pine2:#0F4A38;--holly:#0B6E3B;--snow:#FFF8EE;--paper:#FFFCF5;
--ink:#1B2A1F;--muted:#5B6B5F;--cranberry:#C8102E;--gold:#F2C14E;--line:rgba(27,42,31,.14);
--shadow:0 1px 2px rgba(11,61,46,.08),0 10px 28px rgba(11,61,46,.14);
--font-body:system-ui,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
--font-display:"Iowan Old Style","Palatino Linotype",Palatino,Georgia,serif;
--font-mono:ui-monospace,"Cascadia Mono",Consolas,monospace}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{font-family:var(--font-body);font-size:15px;line-height:1.5;color:var(--ink);
background:var(--pine);background:radial-gradient(1100px 520px at 50% -180px,#124C39 0%,var(--pine) 60%) fixed,var(--pine);
min-height:100vh;-webkit-font-smoothing:antialiased}
.knit{height:10px;background:repeating-linear-gradient(135deg,var(--cranberry) 0 12px,var(--snow) 12px 24px,var(--holly) 24px 36px,var(--gold) 36px 48px)}
.wrap{max-width:980px;margin:0 auto;padding:0 20px 36px}
.topbar{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:16px 0 6px;color:var(--snow)}
.wordmark{font-family:var(--font-display);font-size:19px;font-weight:700;letter-spacing:.06em}
.pills{display:flex;gap:8px;flex-wrap:wrap;margin-left:auto}
.pill{font-size:12px;padding:3px 10px;border-radius:999px;border:1px solid rgba(255,248,238,.28);
color:var(--snow);background:rgba(255,248,238,.06);white-space:nowrap}
.hero{padding:26px 0 8px;color:var(--snow)}
.eyebrow{margin:0;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--gold);font-weight:600}
.hero h1{font-family:var(--font-display);font-weight:700;letter-spacing:.10em;
font-size:clamp(34px,6vw,58px);line-height:1.05;margin:8px 0 6px}
.tagline{margin:0 0 18px;font-family:var(--font-display);font-style:italic;font-size:clamp(17px,2.4vw,22px);color:#F4E9CF}
.ctarow{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
#runbtn{font-family:var(--font-body);font-size:16px;font-weight:650;cursor:pointer;color:#fff;
background:linear-gradient(180deg,#0F7A3C,#0B6E3B);border:1px solid #0A5A30;border-radius:10px;
padding:11px 18px;box-shadow:0 2px 0 #083F22;transition:filter .12s ease,transform .12s ease}
#runbtn:hover{filter:brightness(1.07)}
#runbtn:active{transform:translateY(1px)}
#runbtn:disabled{opacity:.7;cursor:wait}
.btn2{display:inline-block;font-size:15px;color:var(--snow);text-decoration:none;padding:10px 14px;
border:1px solid rgba(255,248,238,.35);border-radius:10px;background:rgba(255,248,238,.06)}
.btn2:hover{background:rgba(255,248,238,.14)}
.ev{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:16px 0 0;padding:8px 12px;
font-family:var(--font-mono);font-size:12px;color:#DDE9DF;border-top:1px solid rgba(255,248,238,.16);
border-bottom:1px solid rgba(255,248,238,.16)}
.ev b{color:var(--snow);font-weight:600}
.ev .dot{margin-left:auto;font-style:normal;font-weight:700}
.ev .dot.live{color:#7BE495}
.ev .dot.warn{color:var(--gold)}
.ev .dot.off{color:#FF9A9A}
.proof{font-size:12.5px;color:rgba(255,248,238,.72);margin:8px 0 0}
.panel{background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:22px 24px;
margin:18px 0;box-shadow:var(--shadow)}
.panel h2{font-family:var(--font-display);font-size:21px;font-weight:700;letter-spacing:-.01em;
margin:0 0 14px;color:var(--pine)}
.badge{display:inline-block;margin:0 0 14px;padding:5px 12px;border-radius:999px;
background:var(--gold);color:var(--ink);font:600 12.5px/1.5 var(--font-mono);letter-spacing:.02em}
.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.stat{background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 14px}
.stat .num{display:block;font-family:var(--font-mono);font-variant-numeric:tabular-nums;
font-size:clamp(20px,3.2vw,28px);font-weight:700;color:var(--ink)}
.stat .lbl{display:block;margin-top:2px;font-size:11px;letter-spacing:.10em;text-transform:uppercase;color:var(--muted)}
.stat.over{border-color:var(--cranberry);background:#FFF1F1}
.stat.over .num{color:var(--cranberry)}
.bar{height:14px;border-radius:999px;background:#EADFCC;margin-top:14px;overflow:hidden}
.fill{height:100%;min-width:6px;border-radius:999px;background:linear-gradient(90deg,var(--holly),#2FA35A);transition:width .4s ease}
.fill.over{background:var(--cranberry)}
.barnote{margin:10px 0 0;font-size:14px;color:var(--ink)}
.loonie{margin:8px 0 0;font-size:14px;font-weight:600;color:var(--holly)}
.barnote .mono,.mono{font-family:var(--font-mono);font-variant-numeric:tabular-nums}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 14px}
.card h3{margin:0 0 2px;font-family:var(--font-display);font-size:19px;color:var(--pine)}
.card p{margin:2px 0;font-size:13.5px;color:var(--ink)}
.card .sub{color:var(--muted);font-size:12.5px}
.minibar{height:6px;border-radius:999px;background:#EFE5D2;margin:8px 0 6px;overflow:hidden}
.minibar i{display:block;height:100%;border-radius:999px;background:var(--holly)}
.idea{display:flex;align-items:center;gap:10px;flex-wrap:wrap;background:#fff;border:1px solid var(--line);
border-radius:10px;margin:8px 0;padding:9px 12px;font-size:14.5px}
.idea .who{font-weight:650}
.idea .grow{flex:1 1 auto}
.tag{font:600 11px/1.6 var(--font-mono);padding:1px 8px;border-radius:999px;white-space:nowrap}
.tag.fits{background:#DCFCE7;color:#166534}
.tag.over{background:#FEE2E2;color:#991B1B}
.tag.done{background:#FEF3C7;color:#92400E}
.tag.idea{background:#E0E7FF;color:#3730A3}
.quip{border-left:3px solid var(--holly);padding:4px 0 4px 12px;font-family:var(--font-display);
font-size:19px;line-height:1.35;margin:0 0 12px;color:var(--pine)}
.whywrap{font-size:13px;color:var(--muted)}
.tablewrap{overflow-x:auto}
.ledger{width:100%;border-collapse:collapse;font-size:14px}
.ledger th,.ledger td{border-bottom:1px solid var(--line);padding:8px 10px;text-align:left}
.ledger th{font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted);font-weight:600}
.ledger td.num{font-family:var(--font-mono);font-variant-numeric:tabular-nums;text-align:right}
.ledger th.num{text-align:right}
.muted{color:var(--muted);font-size:13px}
.wrap>p.muted,footer .muted{color:rgba(255,248,238,.75)}
.hist{display:flex;align-items:center;gap:5px;flex-wrap:wrap}
.hd{width:12px;height:16px;border-radius:3px;background:#D9CDB8;display:inline-block}
.hd.ok{background:var(--holly)}.hd.fail{background:var(--cranberry)}
.hist .muted{margin-left:8px}
details.panel summary{cursor:pointer;font-family:var(--font-display);font-size:19px;font-weight:700;color:var(--pine)}
details.help{margin:4px 0 12px;background:#fff;border:1px solid var(--line);border-radius:10px;padding:8px 12px}
details.help summary{cursor:pointer;font-weight:650;font-size:14px;color:var(--holly)}
details.help p{margin:6px 0;font-size:13.5px;color:var(--ink)}
.steps{margin:6px 0 12px;padding-left:22px}
.steps li{margin:5px 0;font-size:15px}
label[for=listtext]{display:block;margin:6px 0 2px;font-size:13px;color:var(--muted)}
textarea#listtext{width:100%;font-family:var(--font-mono);font-size:13.5px;color:var(--ink);
background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin:0 0 6px}
textarea#listtext:focus{outline:2px solid var(--holly);outline-offset:1px}
#listsave{font-family:var(--font-body);font-size:14px;font-weight:650;cursor:pointer;color:#fff;
background:linear-gradient(180deg,#0F7A3C,#0B6E3B);border:1px solid #0A5A30;border-radius:10px;
padding:8px 14px;box-shadow:0 2px 0 #083F22}
#listsave:disabled{opacity:.7;cursor:wait}
#listbytes{margin-left:10px;font-family:var(--font-mono);font-size:12px}
.files a{color:var(--holly);font-weight:650;text-decoration:none;font-family:var(--font-mono);font-size:14px}
.files a:hover{text-decoration:underline}
.logbox{background:#0E2A20;color:#CFEBD6;border-radius:10px;padding:12px 14px;
font-family:var(--font-mono);font-size:12.5px;line-height:1.55;white-space:pre-wrap;max-height:230px;overflow:auto}
.err{background:#FFF1F1;border:1px solid var(--cranberry);border-radius:10px;padding:10px 14px;
margin:12px 0;font-weight:600;color:#7A0D1C}
footer{text-align:center;color:rgba(255,248,238,.7);font-size:12.5px;padding:6px 12px 26px}
.snow{position:fixed;top:-12px;color:#fff;pointer-events:none;z-index:0;animation:fall linear infinite;opacity:.35;font-size:12px}
header,.topbar,.hero,.wrap,footer,.knit{position:relative;z-index:2}
@keyframes fall{to{transform:translateY(110vh)}}
.preview .badge{opacity:.9}
:focus-visible{outline:2px solid var(--holly);outline-offset:2px}
@media (max-width:640px){
 .wrap{padding:0 12px 28px}
 .panel{padding:16px 14px;border-radius:12px}
 .stats{grid-template-columns:repeat(2,minmax(0,1fr))}
 .pills{width:100%;margin-left:0}
 textarea#listtext{font-size:16px;height:180px}
 #runbtn{width:100%}
 #listbytes{display:block;margin:6px 0 0}
}
@media (prefers-reduced-motion: reduce){
 *{animation:none !important;transition:none !important}
 .snow{display:none}
}
"""

_JS = r"""
(function(){
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(!reduce){
    var flakes = ['\u2744','*','.','\u2745','\u2726'];
    for(var i=0;i<12;i++){
      var s=document.createElement('div');
      s.className='snow'; s.textContent=flakes[i%flakes.length];
      s.setAttribute('aria-hidden','true');
      s.style.left=(Math.random()*100)+'vw';
      s.style.fontSize=(9+Math.random()*9)+'px';
      s.style.animationDuration=(12+Math.random()*14)+'s';
      s.style.animationDelay=(-Math.random()*18)+'s';
      document.body.appendChild(s);
    }
  }
  var f = document.getElementById('runform');
  var b = document.getElementById('runbtn');
  if(f && b){
    var rm = document.getElementById('runmsg');
    if(!rm){ rm = document.createElement('p'); rm.id = 'runmsg'; rm.className = 'muted';
      rm.setAttribute('role', 'status'); f.parentNode.parentNode.appendChild(rm); }
    f.addEventListener('submit', function(e){
      e.preventDefault();
      b.disabled = true;
      b.textContent = 'Summoning...';
      if(rm) rm.textContent = '';
      fetch('/api/run', {method:'POST'}).then(function(r){
        return r.json().then(function(d){ return {ok: r.ok && !!d && d.ok === true, d: d || {}, status: r.status}; },
                             function(){ return {ok: false, d: {}, status: r.status}; });
      }).then(function(res){
        if(res.d && res.d.busy){ b.textContent = 'Elves are already busy...';
          if(rm) rm.textContent = 'An elf check is already running - reloading in a moment.';
          setTimeout(function(){ window.location.reload(); }, 1500); return; }
        if(!res.ok) throw new Error((res.d && res.d.error) || ('server answered HTTP ' + res.status));
        window.location.reload();
      }).catch(function(err){
        b.disabled = false; b.textContent = 'Summon the elves \uD83C\uDF81';
        if(rm) rm.textContent = 'Run failed: ' + (err && err.message ? err.message : err) + '. Try again.';
      });
    });
  }
  var t = document.getElementById('listtext'), m = document.getElementById('listmsg'),
      sb = document.getElementById('listsave'), bc = document.getElementById('listbytes'),
      dirty = false, enc = window.TextEncoder ? new TextEncoder() : null, MAX = 8192;
  if(t && sb){
    var bytes = function(){ return enc ? enc.encode(t.value).length : t.value.length; };
    var refresh = function(){
      var n = bytes();
      if(bc) bc.textContent = n + ' / ' + MAX + ' bytes' + (n > MAX ? ' - over by ' + (n - MAX) : '');
      sb.disabled = n > MAX;
    };
    t.addEventListener('input', function(){ dirty = true; refresh(); });
    refresh();
    sb.addEventListener('click', function(){
      if(bytes() > MAX){ refresh(); return; }
      sb.disabled = true; sb.textContent = 'Saving...';
      fetch('/api/list', {method:'POST', headers:{'Content-Type':'text/plain;charset=utf-8'}, body:t.value})
        .then(function(r){ return r.json().then(function(d){ return {ok:r.ok && !!d && d.ok === true, d:d || {}, status:r.status}; },
                                                   function(){ return {ok:false, d:{}, status:r.status}; }); })
        .then(function(res){
          if(!res.ok) throw new Error((res.d && res.d.error) || ('server answered HTTP ' + res.status));
          dirty = false; window.location.reload();
        })
        .catch(function(err){ sb.textContent = 'Save the list'; refresh();
          if(m){ m.textContent = 'Could not save: ' + (err && err.message ? err.message : err); } });
    });
  }
  window.addEventListener('beforeunload', function(e){ if(t && dirty){ e.preventDefault(); e.returnValue = ''; } });
})();
"""

_STARS = "\u2605"


def _money(x) -> str:
    try:
        v = float(x)
    except (TypeError, ValueError):
        v = 0.0
    return ("-" if v < 0 else "") + "${:,.2f}".format(abs(v))


def _cad(x) -> str:
    try:
        v = float(x)
    except (TypeError, ValueError):
        v = 0.0
    return ("-" if v < 0 else "") + "CA${:,.2f}".format(abs(v))


def _e(s) -> str:
    return html.escape(str(s), quote=True)


def _ugly_score(s: dict):
    """A completely unscientific, completely serious Ugly Sweater Score."""
    sc = 40 + 6 * len(s["ideas"]) + s["progress_pct"] // 4 - (35 if s["over_budget"] else 0)
    sc = max(0, min(100, sc))
    tier = ("Tasteful Cardigan", "Merry Mid", "Certified Yuletide Eyesore")[min(2, sc // 34)]
    return sc, tier


def _loonie_line(fx) -> str:
    """The Loonie lens line: the budget converted through the connector's rate."""
    if not isinstance(fx, dict) or not fx.get("rate"):
        return ""
    try:
        rate = float(fx["rate"])
    except (TypeError, ValueError, OverflowError):
        return ""
    text = "\U0001F1E8\U0001F1E6 Loonie lens: 1 %s = %.4f %s" % (
        fx.get("base") or "USD", rate, fx.get("quote") or "CAD")
    if fx.get("updated"):
        text += " (%s)" % fx["updated"]
    if not fx.get("ok", True):
        text += " (cached - connector unreachable last run)"
    return '<p class="loonie">%s</p>' % html.escape(text)


# --------------------------------------------------------------------------- #
#  hero + evidence
# --------------------------------------------------------------------------- #

def _evidence_strip(page: dict) -> str:
    fx = page.get("fx") if isinstance(page.get("fx"), dict) else {}
    runs = page.get("runs", 0)
    if fx.get("rate"):
        rate_txt = "1 %s = %.4f %s" % (fx.get("base") or "USD", float(fx["rate"]), fx.get("quote") or "CAD")
        when = _e(fx.get("updated") or "")
        state, dot = ("live", "LIVE") if fx.get("ok", True) else ("warn", "CACHED")
    else:
        rate_txt, when, state, dot = "rate not loaded yet", "", "off", "OFFLINE"
    return (
        '<div class="ev" aria-label="Live evidence">'
        '<b>open-er-api &middot; Custom API</b>'
        '<span>%s</span>%s<span>%d run%s</span>'
        '<i class="dot %s">&#9679; %s</i>'
        '</div>'
        % (_e(rate_txt),
           ("<time>%s</time>" % when) if when else "",
           runs, "" if runs == 1 else "s", state, dot)
    )


def _cta_row() -> str:
    return (
        '<div class="ctarow">'
        '<form id="runform" method="post" action="/api/run" style="margin:0">'
        '<button id="runbtn" type="submit">Summon the elves &#127873;</button>'
        '</form>'
        '<a class="btn2" href="#editlist">Edit the list</a>'
        '<a class="btn2" href="#files">Downloads</a>'
        '</div>'
    )


def _proof_line() -> str:
    return ('<p class="proof">no sign-up &middot; Python stdlib &middot; 32 smoke checks '
            '&middot; no keys on the Sprite</p>')


def _stats_and_badge(s: dict, fx) -> str:
    over = s["over_budget"]
    left_cls = "stat over" if over else "stat"
    left_label = "Over budget" if over else "Left"
    left_num = "-" + _money(abs(s["remaining"])) if over else _money(abs(s["remaining"]))
    note = ("Over budget by %s. Ho ho hold the sleigh." % _money(s["spent"] - s["budget"])
            if over else "%d%% of the budget spent - %s still under the tree."
            % (s["progress_pct"], _money(s["remaining"])))
    sc, tier = _ugly_score(s)
    fill_cls = "fill over" if over else "fill"
    extra = ""
    if isinstance(fx, dict) and fx.get("rate"):
        try:
            r = float(fx["rate"])
            extra = _loonie_line(fx)
            extra += ('<p class="barnote">In loonies: budget <b class="mono">%s</b> &middot; spent '
                      '<b class="mono">%s</b> &middot; left <b class="mono">%s</b></p>'
                      % (_cad(s["budget"] * r), _cad(s["spent"] * r), _cad(s["remaining"] * r)))
        except (TypeError, ValueError):
            extra = ""
    return (
        '<div class="badge">UGLY SWEATER SCORE %d/100 &middot; %s</div>'
        '<div class="stats">'
        '<div class="stat"><span class="num">%s</span><span class="lbl">Budget</span></div>'
        '<div class="stat"><span class="num">%s</span><span class="lbl">Spent</span></div>'
        '<div class="%s"><span class="num">%s</span><span class="lbl">%s</span></div>'
        '<div class="stat"><span class="num">%d/%d</span><span class="lbl">Gifts handled</span></div>'
        '</div>'
        '<div class="bar" role="progressbar" aria-label="Budget spent" aria-valuemin="0" '
        'aria-valuemax="100" aria-valuenow="%d"><div class="%s" style="width:%d%%"></div></div>'
        '<p class="barnote">%s</p>%s'
        % (sc, _e(tier), _money(s["budget"]), _money(s["spent"]), left_cls, left_num, left_label,
           s["done_count"], s["item_count"], s["progress_pct"], fill_cls, s["progress_pct"],
           _e(note), extra)
    )


def _hero(page: dict) -> str:
    s = page.get("summary")
    runs = page.get("runs", 0)
    last = page.get("last_run")
    right = _evidence_strip(page) if s else ""
    stats = _stats_and_badge(s, page.get("fx")) if s else ""
    return (
        '<header class="hero">'
        '<p class="eyebrow">Holiday gift budget tracker</p>'
        '<h1>GIFT LEDGER</h1>'
        '<p class="tagline">Nice list. Naughty budget.</p>'
        '%s%s'
        '<p class="muted" style="color:rgba(255,248,238,.72);font-size:12.5px;margin:8px 0 0">'
        '%s</p>'
        '%s'
        '</header>'
        % (_cta_row(), _proof_line(), _e("Ledger last written %s" % (last or "never") if s else "No runs yet"),
           (right + ('<div class="panel" style="margin-top:18px">%s</div>' % stats)) if stats else "")
    )


# --------------------------------------------------------------------------- #
#  panels
# --------------------------------------------------------------------------- #

def _cards_panel(s: dict) -> str:
    cards = []
    for p in s["people"]:
        planned = float(p.get("planned") or 0)
        spent = float(p.get("spent") or 0)
        pct = 0 if planned <= 0 else max(0, min(100, int(round(spent / planned * 100))))
        sub = "%d gift%s &middot; %d done" % (p["items"], "" if p["items"] == 1 else "s", p["done"])
        cards.append(
            '<div class="card"><h3>%s</h3>'
            '<p class="sub">%s</p>'
            '<div class="minibar"><i style="width:%d%%"></i></div>'
            '<p><span class="mono">%s</span> spent &middot; <span class="mono">%s</span> planned</p>'
            '<p class="sub">%s</p></div>'
            % (_e(p["recipient"]), sub, pct, _money(p["spent"]), _money(p["planned"]),
               ("all wrapped - nice!" if p["ideas"] == 0 else "%d still an idea - no pressure" % p["ideas"]))
        )
    if not cards:
        cards.append('<p class="muted">No one on the nice list yet. Add a name below.</p>')
    return (
        '<section class="panel" id="people">'
        '<h2>Nice list, naughty budget</h2>'
        '<div class="cards">%s</div>'
        '</section>' % "".join(cards)
    )


def _ideas_panel(s: dict) -> str:
    remaining = float(s.get("remaining") or 0)
    rows = []
    for i in s["ideas"]:
        price = float(i.get("price") or 0)
        if price <= remaining:
            tag = '<span class="tag fits">FITS</span>'
        else:
            tag = '<span class="tag over">OVER BUDGET</span>'
        rows.append(
            '<div class="idea"><span class="who">%s</span>'
            '<span class="grow">%s</span>'
            '<span class="mono">%s</span>%s</div>'
            % (_e(i["recipient"]), _e(i["gift"] or "(no gift named)"), _money(price), tag)
        )
    body = "".join(rows) or '<p class="muted">No open ideas. Everything is bought, wrapped or given.</p>'
    return (
        '<section class="panel" id="ideas">'
        '<h2>Still just an idea (%d)</h2>%s'
        '</section>' % (len(s["ideas"]), body)
    )


def _table_panel(s: dict) -> str:
    rows = []
    for p in s["people"]:
        rows.append(
            '<tr><td>%s</td><td class="num">%d</td><td class="num">%d</td>'
            '<td class="num">%s</td><td class="num">%s</td></tr>'
            % (_e(p["recipient"]), p["items"], p["done"], _money(p["spent"]), _money(p["planned"]))
        )
    warn = ""
    if s.get("warnings"):
        warn = '<p class="muted">Elf notes: %s</p>' % _e("; ".join(s["warnings"]))
    return (
        '<section class="panel" id="table">'
        '<h2>The ledger</h2>'
        '<div class="tablewrap"><table class="ledger">'
        '<tr><th>Recipient</th><th class="num">Gifts</th><th class="num">Done</th>'
        '<th class="num">Spent</th><th class="num">Planned</th></tr>%s</table></div>%s'
        '</section>' % ("".join(rows), warn)
    )


def _wisdom_panel(w) -> str:
    if not isinstance(w, dict) or not w.get("one_liner"):
        return ""
    rows = []
    for sug in w.get("suggestions") or []:
        rows.append(
            '<div class="idea"><span class="who">%s</span><span class="grow">%s</span>'
            '<span class="whywrap">%s</span></div>'
            % (_e(sug.get("recipient", "")), _e(sug.get("gift", "")), _e(sug.get("why", "")))
        )
    body = "".join(rows) or '<p class="muted">No open ideas to pick from - go wrap something.</p>'
    return (
        '<section class="panel" id="wisdom">'
        '<h2>Elf Wisdom</h2>'
        '<p class="quip">%s</p>%s'
        '<p class="muted">House rules, no model needed - every word comes from your ledger numbers.</p>'
        '</section>' % (_e(w.get("one_liner", "")), body)
    )


def _editor_panel(list_text: str) -> str:
    return (
        '<section class="panel" id="editlist">'
        '<h2>Edit the list</h2>'
        '<p class="muted" id="listhelp">One gift per line: <code>recipient,gift,price,status</code>.</p>'
        '<details class="help"><summary>How do I format gift-list.csv?</summary>'
        '<p>One gift per line: <code>recipient,gift,price,status</code>.</p>'
        '<p>Status: <code>idea</code>, <code>bought</code>, <code>wrapped</code> or <code>given</code>.</p>'
        '<p>Everything except <code>idea</code> counts as spent.</p>'
        '<p>Set the budget with a line like <code># budget: 300</code>.</p>'
        '<p>Prices may include <code>$</code> and commas. Max 8 KB, 500 rows.</p>'
        '</details>'
        '<label for="listtext"><b>data/gift-list.csv on the Sprite</b></label>'
        '<textarea id="listtext" rows="12" maxlength="8192" spellcheck="false" '
        'autocomplete="off" aria-describedby="listhelp listmsg">%s</textarea>'
        '<p id="listmsg" class="muted" role="status"></p>'
        '<button id="listsave" type="button">Save the list</button>'
        '<span id="listbytes" class="muted" role="status"></span>'
        '</section>' % _e(list_text)
    )


def _files_panel(has_summary: bool) -> str:
    if not has_summary:
        return ""
    return (
        '<section class="panel files" id="files">'
        '<h2>Ledger files</h2>'
        '<p><a href="/files/gift-ledger.md" download>gift-ledger.md</a> &nbsp;&middot;&nbsp; '
        '<a href="/files/gift-ledger.json" download>gift-ledger.json</a></p>'
        '</section>'
    )


def _history_panel(history) -> str:
    tiles = []
    for h in (history or [])[-10:]:
        ok = bool(h.get("ok")) if isinstance(h, dict) else False
        ts = str(h.get("ts") or "") if isinstance(h, dict) else ""
        spent = h.get("spent") if isinstance(h, dict) else None
        tip = ts + ((" - spent " + _money(spent)) if spent is not None else "")
        tiles.append('<i class="hd %s" title="%s"></i>' % ("ok" if ok else "fail", _e(tip)))
    if not tiles:
        return ""
    return (
        '<section class="panel" id="history">'
        '<h2>Run history</h2>'
        '<div class="hist">%s<span class="muted">last 10 runs, oldest first</span></div>'
        '</section>' % "".join(tiles)
    )


def banner(page: dict) -> str:
    out = []
    if page.get("error"):
        out.append('<div class="err">&#9888; %s</div>' % _e(page["error"]))
    return "".join(out)


def _welcome_panel(preview: dict | None) -> str:
    return (
        '<section class="panel" id="welcome">'
        '<h2>No ledger yet. Let\'s change that.</h2>'
        '<ol class="steps">'
        '<li><b>Edit the CSV:</b> change a row in the list below.</li>'
        '<li><b>Save the list:</b> your changes stick.</li>'
        '<li><b>Summon the elves:</b> totals, cards and picks appear.</li>'
        '</ol>'
        '<p class="muted">First run plants a starter gift-list.csv if none exists.</p>'
        '<p class="muted">Each run writes gift-ledger.md and gift-ledger.json.</p>'
        '<p class="muted">Loonie lens converts totals via the Custom API connector.</p>'
        '</section>'
    )


def render(page: dict) -> str:
    """Full dashboard page.  page = state summary + display fields."""
    summary = page.get("summary")
    preview = page.get("preview")
    runs = page.get("runs", 0)
    log_lines = page.get("log") or []

    if summary:
        body = (
            _cards_panel(summary) + _ideas_panel(summary) + _table_panel(summary)
        )
        wisdom = _wisdom_panel(page.get("wisdom"))
    else:
        body = ""
        if preview:
            body = (
                '<section class="panel"><h2>Sample preview</h2>'
                '<div class="preview">%s%s</div>'
                '<p class="muted">Sample data - your own list replaces it after the first run.</p>'
                '</section>' % (_cards_panel(preview), _ideas_panel(preview))
            )
        body = _welcome_panel(preview) + body
        wisdom = ""

    log_text = _e("\n".join(log_lines[-30:])) if log_lines else "(quiet - the elves are sipping cocoa)"

    return (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
        "<title>GiftLedger - nice list, naughty budget</title>\n"
        "<meta name=\"description\" content=\"GiftLedger: a tacky-sweater gift ledger on a Fly Sprite. "
        "Edit gift-list.csv, hit Summon the elves, and see budget, spent, per-person cards, "
        "deterministic Elf Wisdom and a live USD-to-CAD Loonie lens.\">\n"
        "<meta name=\"theme-color\" content=\"#0B3D2E\">\n"
        "<style>%s</style>\n</head>\n<body>\n"
        "<div class=\"knit\" aria-hidden=\"true\"></div>\n"
        "<div class=\"wrap\">\n"
        "<div class=\"topbar\"><span class=\"wordmark\">GiftLedger</span>"
        "<div class=\"pills\"><span class=\"pill\">Live on one Fly.io Sprite</span>"
        "<span class=\"pill\">Python stdlib &middot; zero deps</span>"
        "<span class=\"pill\">No sign-up &middot; zero keys</span>"
        "<span class=\"pill\">Loonie lens &middot; USD&rarr;CAD</span></div></div>\n"
        "%s\n"
        "\n"
        "%s\n"
        "%s\n"
        "%s\n"
        "%s\n"
        "%s\n"
        "%s\n"
        "<section class=\"panel\" id=\"log\"><h2>Elf chatter</h2>"
        "<div class=\"logbox\" role=\"log\" aria-label=\"Elf chatter\">%s</div></section>\n"
        "<footer>Built on a Fly.io Sprite &middot; Fly.io Hack-mas 2026 &middot; "
        "Loonie lens via a Sprites Custom API connector (open-er-api)</footer>\n"
        "</div>\n<script>%s</script>\n</body>\n</html>"
    ) % (
        _CSS,
        _hero(page),
        banner(page),
        body,
        wisdom,
        _editor_panel(page.get("list_text") or ""),
        _history_panel(page.get("history")),
        _files_panel(bool(summary)),
        log_text,
        _JS,
    )
