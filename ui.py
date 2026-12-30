"""GiftLedger dashboard: one server-rendered HTML page, inline CSS/JS only.

Gloriously tacky holiday-sweater skin on top of a genuinely readable ledger.
No external fonts, scripts, images or CDNs: everything is inline.
"""
from __future__ import annotations

import html

_CSS = r"""
:root{--holly:#0B6E3B;--pine:#0B3D2E;--cranberry:#C8102E;--snow:#FFF8EE;
--ginger:#B5651D;--gold:#F2C14E;--ink:#1B2A1F;}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{font-family:"Comic Sans MS","Chalkboard SE","Comic Neue",cursive;
background:var(--holly);color:var(--ink);min-height:100vh;overflow-x:hidden}
.knit{height:22px;background:repeating-linear-gradient(135deg,
var(--cranberry) 0 14px,var(--snow) 14px 28px,var(--holly) 28px 42px,var(--gold) 42px 56px)}
.lights{display:flex;justify-content:center;flex-wrap:wrap;gap:16px;padding:8px 0;background:var(--pine)}
.lights i{width:14px;height:14px;border-radius:50%;display:inline-block;
background:radial-gradient(circle at 35% 35%,#fff,var(--gold));
animation:blink 1.1s infinite;box-shadow:0 0 10px 2px rgba(255,230,120,.8)}
.lights i:nth-child(2n){background:radial-gradient(circle at 35% 35%,#fff,var(--cranberry));animation-delay:.35s}
.lights i:nth-child(3n){background:radial-gradient(circle at 35% 35%,#fff,#39c5bb);animation-delay:.7s}
@keyframes blink{0%,100%{opacity:1}50%{opacity:.25;box-shadow:none}}
.marquee{overflow:hidden;white-space:nowrap;background:var(--cranberry);color:var(--snow);
border-top:2px dashed var(--gold);border-bottom:2px dashed var(--gold);font-weight:bold}
.marquee span{display:inline-block;padding-left:100%;animation:scroll 26s linear infinite}
@keyframes scroll{0%{transform:translateX(0)}100%{transform:translateX(-100%)}}
header{text-align:center;padding:14px 10px 4px;color:var(--snow)}
header h1{margin:0;font-size:clamp(30px,6vw,54px);letter-spacing:2px;
text-shadow:3px 3px 0 var(--cranberry),6px 6px 0 var(--gold)}
header .tag{margin:6px 0 0;font-size:clamp(14px,2.4vw,20px);color:#FFE08A;font-weight:bold}
header,.marquee,.wrap,footer,.knit,.lights{position:relative;z-index:2}
.wrap{max-width:980px;margin:0 auto;padding:0 14px 30px}
.panel{background:var(--snow);border:4px solid var(--ginger);border-radius:16px;
padding:16px 18px;margin:16px 0;box-shadow:0 7px 0 rgba(0,0,0,.28)}
.panel h2{margin:0 0 10px;font-size:22px;color:var(--cranberry)}
details.panel summary{cursor:pointer;font-size:19px;font-weight:bold;color:var(--cranberry)}
.steps{margin:6px 0 10px;padding-left:26px}
.steps li{margin:4px 0;font-size:16px}
details.help{margin:6px 0 10px;background:#fff;border:2px dashed var(--holly);
border-radius:10px;padding:8px 12px}
details.help summary{cursor:pointer;font-weight:bold;color:var(--holly)}
details.help p{margin:6px 0;font-size:14px}
.stat{flex:1 1 150px;background:#fff;border:3px solid var(--holly);border-radius:12px;
padding:8px 12px;text-align:center}
.stats{display:flex;flex-wrap:wrap;gap:12px;justify-content:space-between}
.stat .num{display:block;font-size:30px;font-weight:bold}
.stat .lbl{font-size:13px;text-transform:uppercase;letter-spacing:1px}
.stat.over{border-color:var(--cranberry);background:#ffe9e9}
.stat.over .num{color:var(--cranberry)}
.bar{height:28px;border:3px solid var(--ink);border-radius:14px;background:#e8e0d0;
overflow:hidden;margin-top:12px}
.fill{height:100%;min-width:6px;background:repeating-linear-gradient(45deg,
var(--cranberry) 0 12px,var(--gold) 12px 24px);transition:width .6s}
.ledger{width:100%;border-collapse:collapse;background:#fff}
.ledger th,.ledger td{border:1px solid #c9bfa8;padding:6px 8px;text-align:left}
.ledger th{background:var(--gold);text-align:left}
.tablewrap{overflow-x:auto}
.wrap>p.muted{color:var(--snow)}
.badge{display:inline-block;margin:0 0 10px;padding:6px 12px;font-weight:bold;
border:3px dashed var(--holly);border-radius:10px;
background:repeating-linear-gradient(135deg,var(--cranberry) 0 10px,var(--snow) 10px 20px,var(--gold) 20px 30px);
color:var(--ink);text-shadow:1px 1px 0 #fff}
.barnote{margin:6px 0 0;font-size:14px}
.loonie{margin:8px 0 0;font-size:15px;font-weight:bold;color:var(--holly)}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(215px,1fr));gap:12px}
.card{background:#fff;border:3px dashed var(--holly);border-radius:12px;padding:10px 12px}
.card h3{margin:0 0 4px;font-size:19px;color:var(--holly)}
.card p{margin:2px 0;font-size:14px}
.card .who{font-size:22px}
.idea{background:#fff;border-left:8px solid var(--cranberry);margin:6px 0;padding:6px 10px;
border-radius:0 8px 8px 0}
.idea b{color:var(--holly)}
.quip{border-left-color:var(--holly);font-weight:bold;font-size:17px}
.muted{color:#5a5a4a;font-size:14px}
.runrow{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
#runbtn,#listsave{font-family:inherit;font-size:22px;font-weight:bold;cursor:pointer;
background:linear-gradient(180deg,#2fbf5b,#0B6E3B);color:#fff;
border:4px solid var(--ink);border-radius:14px;padding:12px 22px;
box-shadow:4px 4px 0 var(--ink);text-shadow:1px 1px 0 #000}
#listsave{font-size:18px;padding:8px 16px}
#runbtn:hover{animation:wobble .35s infinite}
#runbtn:disabled,#listsave:disabled{opacity:.7;cursor:wait;animation:none}
@keyframes wobble{0%,100%{transform:rotate(-1.5deg)}50%{transform:rotate(1.5deg)}}
textarea#listtext{width:100%;font-family:ui-monospace,Consolas,monospace;font-size:14px;
background:#fff;border:3px solid var(--holly);border-radius:10px;padding:8px;margin:6px 0}
.logbox{background:#10241a;color:#c9f2d0;border-radius:10px;padding:10px 12px;
font-family:ui-monospace,Consolas,monospace;font-size:13px;white-space:pre-wrap;
max-height:240px;overflow:auto}
.err{background:#ffe2e2;border:3px solid var(--cranberry);border-radius:10px;
padding:10px 14px;margin:10px 0;font-weight:bold;color:#7a0d1c}
a{color:#0a53a8}
footer{text-align:center;color:var(--snow);font-size:13px;padding:8px 12px 26px}
.snow{position:fixed;top:-12px;color:#fff;pointer-events:none;z-index:0;
animation:fall linear infinite;opacity:.85;font-size:14px}
@keyframes fall{to{transform:translateY(110vh)}}
.preview{opacity:.82}
.files a{font-weight:bold}
@media (prefers-reduced-motion: reduce){
  *{animation:none !important;transition:none !important}
  .snow{display:none}
  .marquee{white-space:normal;text-align:center}
  .marquee span{padding-left:0;display:inline;animation:none}
}
"""

_JS = r"""
(function(){
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(!reduce){
    var flakes = ['\u2744','*','.','\u2745','\u2726'];
    for(var i=0;i<36;i++){
      var s=document.createElement('div');
      s.className='snow'; s.textContent=flakes[i%flakes.length];
      s.style.left=(Math.random()*100)+'vw';
      s.style.fontSize=(9+Math.random()*14)+'px';
      s.style.animationDuration=(6+Math.random()*9)+'s';
      s.style.animationDelay=(-Math.random()*12)+'s';
      document.body.appendChild(s);
    }
  }
  var f = document.getElementById('runform');
  var b = document.getElementById('runbtn');
  if(f && b){
    var rm = document.getElementById('runmsg');
    if(!rm){ rm = document.createElement('p'); rm.id = 'runmsg'; rm.setAttribute('role', 'status');
      f.parentNode.insertBefore(rm, f.nextSibling); }
    f.addEventListener('submit', function(e){
      e.preventDefault();
      b.disabled = true;
      b.textContent = 'Elves at work...';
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

_LIGHTS = "".join("<i></i>" for _ in range(15))


def _money(x: float) -> str:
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


def _totals_panel(s: dict, fx=None) -> str:
    over = s["over_budget"]
    left_cls = "stat over" if over else "stat"
    left_label = "Over budget" if over else "Left"
    left_num = "-" + _money(abs(s["remaining"])) if over else _money(abs(s["remaining"]))
    note = ("Over budget by %s. Ho ho hold the sleigh." % _money(s["spent"] - s["budget"])
            if over else "%d%% of the budget spent - %s still under the tree."
            % (s["progress_pct"], _money(s["remaining"])))
    sc, tier = _ugly_score(s)
    extra = ""
    if isinstance(fx, dict) and fx.get("rate"):
        try:
            r = float(fx["rate"])
            extra = _loonie_line(fx)
            extra += ('<p class="barnote">In loonies: budget <b>%s</b> &middot; spent <b>%s</b> '
                      '&middot; left <b>%s</b></p>'
                      % (_cad(s["budget"] * r), _cad(s["spent"] * r), _cad(s["remaining"] * r)))
        except (TypeError, ValueError):
            extra = ""
    return f"""
<section class="panel" id="totals">
  <h2>Christmas Math</h2>
  <div class="badge">UGLY SWEATER SCORE {sc}/100 &middot; {tier}</div>
  <div class="stats">
    <div class="stat"><span class="num">{_money(s['budget'])}</span><span class="lbl">Budget</span></div>
    <div class="stat"><span class="num">{_money(s['spent'])}</span><span class="lbl">Spent</span></div>
    <div class="{left_cls}"><span class="num">{left_num}</span><span class="lbl">{left_label}</span></div>
    <div class="stat"><span class="num">{s['done_count']}/{s['item_count']}</span><span class="lbl">Gifts handled</span></div>
  </div>
  <div class="bar"><div class="fill" style="width:{s['progress_pct']}%"></div></div>
  <p class="barnote">{_e(note)}</p>
  {extra}
</section>"""


def _cards_panel(s: dict) -> str:
    cards = []
    for p in s["people"]:
        sub = "%d gift%s, %d done" % (p["items"], "" if p["items"] == 1 else "s", p["done"])
        cards.append(
            '<div class="card"><h3><span class="who">%s</span></h3>'
            '<p>%s</p><p>%s spent &middot; %s planned</p>'
            '<p>%s</p></div>'
            % (_e(p["recipient"]), sub, _money(p["spent"]), _money(p["planned"]),
               ("all wrapped - nice!" if p["ideas"] == 0 else "%d still an idea - no pressure" % p["ideas"]))
        )
    if not cards:
        cards.append('<p class="muted">No one on the nice list yet. Add a name below.</p>')
    return """
<section class="panel" id="people">
  <h2>Nice list, naughty budget</h2>
  <div class="cards">%s</div>
</section>""" % "".join(cards)


def _ideas_panel(s: dict) -> str:
    rows = []
    for i in s["ideas"]:
        rows.append('<div class="idea"><b>%s</b> &mdash; %s &middot; %s</div>'
                    % (_e(i["recipient"]), _e(i["gift"] or "(no gift named)"), _money(i["price"])))
    body = "".join(rows) or '<p class="muted">No open ideas. Everything is bought, wrapped or given.</p>'
    return """
<section class="panel" id="ideas">
  <h2>Still just an idea (%d)</h2>
  %s
</section>""" % (len(s["ideas"]), body)


def _table_panel(s: dict) -> str:
    rows = []
    for p in s["people"]:
        rows.append("<tr><td>%s</td><td>%d</td><td>%d</td><td>%s</td><td>%s</td></tr>" % (
            _e(p["recipient"]), p["items"], p["done"], _money(p["spent"]), _money(p["planned"])))
    warn = ""
    if s.get("warnings"):
        warn = '<p class="muted">Elf notes: %s</p>' % _e("; ".join(s["warnings"]))
    return """
<section class="panel" id="table">
  <h2>The ledger</h2>
  <div class="tablewrap"><table class="ledger">
    <tr><th>Recipient</th><th>Gifts</th><th>Done</th><th>Spent</th><th>Planned</th></tr>
    %s
  </table></div>
  %s
</section>""" % ("".join(rows), warn)


def _wisdom_panel(w) -> str:
    if not isinstance(w, dict) or not w.get("one_liner"):
        return ""
    rows = []
    for sug in w.get("suggestions") or []:
        rows.append('<div class="idea"><b>%s</b> &mdash; %s <span class="muted">(%s)</span></div>'
                    % (_e(sug.get("recipient", "")), _e(sug.get("gift", "")), _e(sug.get("why", ""))))
    body = "".join(rows) or '<p class="muted">No open ideas to pick from - go wrap something.</p>'
    return """
<section class="panel" id="wisdom">
  <h2>Elf Wisdom</h2>
  <p class="idea quip">%s</p>
  %s
  <p class="muted">House rules, no model needed - every word comes from your ledger numbers.</p>
</section>""" % (_e(w.get("one_liner", "")), body)


def _editor_panel(list_text: str) -> str:
    return """
<section class="panel" id="editlist">
  <h2>Edit the list</h2>
  <p class="muted" id="listhelp">One gift per line: <code>recipient,gift,price,status</code>.</p>
  <details class="help">
    <summary>How do I format gift-list.csv?</summary>
    <p>One gift per line: <code>recipient,gift,price,status</code>.</p>
    <p>Status: <code>idea</code>, <code>bought</code>, <code>wrapped</code> or <code>given</code>.</p>
    <p>Everything except <code>idea</code> counts as spent.</p>
    <p>Set the budget with a line like <code># budget: 300</code>.</p>
    <p>Prices may include <code>$</code> and commas. Max 8 KB, 500 rows.</p>
  </details>
  <label for="listtext"><b>data/gift-list.csv on the Sprite</b></label>
  <textarea id="listtext" rows="12" maxlength="8192" spellcheck="false"
    autocomplete="off" aria-describedby="listhelp listmsg">%s</textarea>
  <p id="listmsg" class="muted" role="status"></p>
  <button id="listsave" type="button">Save the list</button>
  <span id="listbytes" class="muted"></span>
</section>""" % _e(list_text)


def _files_panel(has_summary: bool) -> str:
    if not has_summary:
        return ""
    return """
<section class="panel files" id="files">
  <h2>Ledger files</h2>
  <p><a href="/files/gift-ledger.md">gift-ledger.md</a> &middot;
     <a href="/files/gift-ledger.json">gift-ledger.json</a></p>
</section>"""


def banner(page: dict) -> str:
    out = []
    if page.get("error"):
        out.append('<div class="err">&#9888; %s</div>' % _e(page["error"]))
    return "".join(out)


def render(page: dict) -> str:
    """Full dashboard page.  page = state summary + display fields."""
    summary = page.get("summary")
    preview = page.get("preview")
    runs = page.get("runs", 0)
    last_run = page.get("last_run")
    log_lines = page.get("log") or []
    fx = page.get("fx")

    if summary:
        body = _totals_panel(summary, fx) + _cards_panel(summary) + _ideas_panel(summary) + _table_panel(summary)
        headline = "Ledger last written %s" % (last_run or "just now")
    else:
        pv = ""
        if preview:
            pv = ('<div class="preview">' + _totals_panel(preview) + _cards_panel(preview)
                  + _ideas_panel(preview) + '</div>')
        body = """
<section class="panel" id="welcome">
  <h2>No ledger yet. Let's change that.</h2>
  <ol class="steps">
    <li><b>Edit the CSV:</b> change a row in the list below.</li>
    <li><b>Save the list:</b> your changes stick.</li>
    <li><b>Summon the elves:</b> totals, cards and picks appear.</li>
  </ol>
  <p class="muted">First run plants a starter gift-list.csv if none exists.</p>
  <p class="muted">Each run writes gift-ledger.md and gift-ledger.json.</p>
  <p class="muted">Loonie lens converts totals via the Custom API connector.</p>
</section>""" + ('<section class="panel"><h2>Sample preview</h2>%s<p class="muted">Sample data - '
                 'your own list replaces it after the first run.</p></section>' % pv if pv else "")
        headline = "No runs yet"

    log_text = _e("\n".join(log_lines[-30:])) if log_lines else "(quiet - the elves are sipping cocoa)"

    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>GiftLedger - nice list, naughty budget</title>
<style>%(css)s</style>
</head>
<body>
<div class="knit"></div>
<div class="lights">%(lights)s</div>
<div class="marquee"><span>&#127873; GiftLedger - nice list, naughty budget - edit gift-list.csv - Loonie lens via a Sprites Custom API connector - Ho Ho Ho &#127873;</span></div>
<header>
  <h1>&#127876; GIFT LEDGER &#127876;</h1>
  <p class="tag">"Nice list. Naughty budget."</p>
</header>
<div class="wrap">
  %(banner)s
  %(body)s
  %(wisdom)s
  %(editor)s
  <section class="panel" id="run">
    <h2>Make the elves work</h2>
    <form id="runform" class="runrow" method="post" action="/api/run">
      <button id="runbtn" type="submit">Summon the elves &#127873;</button>
      <div>
        <div><b>%(headline)s</b></div>
        <div class="muted">%(runs)d run%(s)s &middot; last run: %(last_run)s</div>
      </div>
    </form>
  </section>
  %(files)s
  <section class="panel" id="log">
    <h2>Elf chatter</h2>
    <div class="logbox">%(log)s</div>
  </section>
  <p class="muted" style="text-align:center">
    Custom API connector (exchange rates) &middot; Sprites gateway &middot; no credentials on this Sprite &middot; Fly.io Hack-mas 2026
  </p>
</div>
<footer>No reindeer were overworked in this ledger. &middot; Built on a Fly.io Sprite.</footer>
<script>%(js)s</script>
</body>
</html>""" % {
        "css": _CSS,
        "js": _JS,
        "lights": _LIGHTS,
        "banner": banner(page),
        "body": body,
        "wisdom": _wisdom_panel(page.get("wisdom")) if summary else "",
        "editor": _editor_panel(page.get("list_text") or ""),
        "files": _files_panel(bool(summary)),
        "headline": _e(headline),
        "runs": runs,
        "s": "" if runs == 1 else "s",
        "last_run": _e(last_run or "never"),
        "log": log_text,
    }
