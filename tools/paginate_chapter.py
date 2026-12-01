#!/usr/bin/env python3
"""Turn a one-page E Pluribus Unum chapter into a paged book inside the same HTML file.

The file stays a single HTML page. The script adds:
  * a fixed navigation sidebar (chapter pages, the current page's parts and
    headings, the section's activities, and chapter resources),
  * "pages": the opener, each section, the case study and the chapter review are
    shown one at a time, chosen by the URL hash (#s1, #case, #t-stamp-act ...),
  * Previous / Next buttons at the bottom of every page.

Without JavaScript, or when printing, the whole chapter still shows top to bottom.

Usage:  python3 tools/paginate_chapter.py unit-1/chapter-1/chapter-1-roots-of-the-republic.html
"""
import html
import pathlib
import re
import sys

MARK = "<!-- paged-book -->"

ACTIVITY_ORDER = ["order-and-explain", "case-file", "voice-check",
                  "caption-and-defend", "showdown", "chronicle-clip"]


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def esc(s):
    return html.escape(s, quote=True)


def title_of(path):
    m = re.search(r"<title>(.*?)</title>", path.read_text(encoding="utf-8", errors="ignore")[:20000], re.S)
    return html.unescape(m.group(1)).strip() if m else path.stem


CSS = r"""
<style id="paged-book">
/* ---------- paged book: sidebar + one page at a time ---------- */
:root{--sn-w:292px}
[id]{scroll-margin-top:64px}
.sidenav{position:fixed;top:0;left:0;bottom:0;width:var(--sn-w);z-index:60;background:var(--unit-dk);color:var(--cream);font-family:var(--sans);overflow-y:auto;overscroll-behavior:contain;border-right:4px solid var(--pale);scrollbar-width:thin;scrollbar-color:rgba(255,255,255,.25) transparent}
.sn-head{padding:18px 18px 16px;border-bottom:1px solid rgba(255,255,255,.12)}
.sn-unit{display:block;font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--unit-mid);text-decoration:none;margin-bottom:12px}
.sn-unit:hover{color:#fff}
.sn-chap{display:flex;gap:12px;align-items:center}
.sn-chap .n{font-family:var(--cond);font-weight:800;font-size:58px;line-height:.8;color:var(--pale)}
.sn-chap small{display:block;font-family:var(--cond);letter-spacing:.28em;font-size:12.5px;color:var(--pale);font-weight:600}
.sn-chap b{display:block;font-family:var(--cond);font-size:24px;line-height:1.02;color:#fff;font-weight:700}
.sn-pages{padding:8px 0 10px}
.sn-page{display:block;text-decoration:none;color:var(--cream);padding:9px 18px 9px 15px;border-left:3px solid transparent}
.sn-page:hover{background:rgba(255,255,255,.07)}
.sn-page .t{display:block;font-family:var(--cond);font-weight:700;font-size:12.5px;letter-spacing:.16em;color:var(--unit-mid)}
.sn-page .h{display:block;font-size:14px;font-weight:600;line-height:1.3}
.sn-page.cs .t{color:#e9a08f}
.sn-page.on{background:rgba(255,255,255,.1);border-left-color:var(--pale)}
.sn-page.on .t{color:var(--pale)}
.sn-page.on .h{color:#fff}
.sn-sub{display:none;list-style:none;margin:0;padding:2px 0 10px;background:rgba(0,0,0,.16)}
.sn-sub.on{display:block}
.sn-sub a{display:block;text-decoration:none;color:#c9d1dd;font-size:13px;line-height:1.3;padding:5px 16px 5px 30px;border-left:3px solid transparent}
.sn-sub a:hover{color:#fff;background:rgba(255,255,255,.06)}
.sn-sub a.part{font-family:var(--cond);font-weight:700;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--pale);padding-top:10px;padding-left:22px}
.sn-sub a.part i{display:block;font-style:normal;font-family:var(--sans);font-size:13px;letter-spacing:0;text-transform:none;color:var(--cream);font-weight:600}
.sn-sub a.cur{color:#fff;border-left-color:var(--pale);background:rgba(255,255,255,.06)}
.sn-sub .grp{font-family:var(--cond);font-weight:700;font-size:12px;letter-spacing:.18em;color:var(--pale);padding:12px 16px 3px 22px}
.sn-sub a.act-link::before{content:"\2197\00a0";color:var(--pale)}
.sn-res{padding:12px 18px 26px;border-top:1px solid rgba(255,255,255,.12)}
.sn-res h4{margin:4px 0 8px;font-family:var(--cond);letter-spacing:.2em;font-size:13px;color:var(--pale)}
.sn-res a{display:block;text-decoration:none;color:var(--cream);font-size:13px;line-height:1.3;padding:6px 0;border-bottom:1px solid rgba(255,255,255,.08)}
.sn-res a:hover{color:#fff}
.sn-res a small{display:block;font-family:var(--cond);font-weight:700;letter-spacing:.14em;font-size:11.5px;color:var(--unit-mid)}
.sn-toggle{display:none;align-items:center;gap:6px;background:var(--pale);color:var(--unit-dk);border:0;border-radius:6px;font-family:var(--cond);font-weight:700;font-size:15px;letter-spacing:.1em;padding:5px 12px;cursor:pointer;margin-right:10px}
.sn-scrim{display:none}
.topnav .where{color:var(--cream);font-family:var(--sans);font-size:13px;opacity:.9;overflow:hidden;text-overflow:ellipsis}
/* pager */
.pager{display:grid;grid-template-columns:1fr 1fr;gap:16px;padding:26px 56px 6px;background:var(--paper);color:var(--ink)}
.pager a{display:block;text-decoration:none;border:2px solid var(--unit);border-radius:12px;padding:12px 18px;background:#fff;color:var(--unit-dk)}
.pager a:hover{background:var(--unit-lt)}
.pager a small{display:block;font-family:var(--cond);font-weight:700;letter-spacing:.2em;font-size:13px;color:var(--amber-dk)}
.pager a b{display:block;font-family:var(--cond);font-size:22px;line-height:1.1}
.pager a.next{grid-column:2;text-align:right}
/* paging only when the script runs */
.paged .page{display:none}
.paged .page.active{display:block}
@media (min-width:1101px){
  body{padding-left:var(--sn-w)}
}
@media (max-width:1100px){
  .sidenav{transform:translateX(-105%);transition:transform .25s ease;box-shadow:6px 0 24px rgba(0,0,0,.35)}
  .sn-open .sidenav{transform:none}
  .sn-open .sn-scrim{display:block;position:fixed;inset:0;z-index:55;background:rgba(0,0,0,.45)}
  .sn-toggle{display:inline-flex}
}
@media (max-width:900px){.pager{padding:20px 20px 4px;grid-template-columns:1fr}.pager a.next{grid-column:1}}
@media (max-width:700px){.topnav .where{display:none}}
@media print{
  body{padding-left:0}
  .sidenav,.sn-scrim,.sn-toggle,.pager{display:none!important}
  .paged .page{display:block!important}
}
</style>
"""

JS = r"""
<script id="paged-book-js">
(function(){
  var root=document.documentElement, body=document.body;
  var pages=[].slice.call(document.querySelectorAll('.page'));
  if(!pages.length) return;
  root.classList.add('paged');
  var baseTitle=document.title, bar=document.getElementById('bar'), where=document.getElementById('sn-where');
  var links=[].slice.call(document.querySelectorAll('.sn-page')), subs=[].slice.call(document.querySelectorAll('.sn-sub'));
  var spy=[], current=null;
  function pageOf(el){while(el&&!(el.classList&&el.classList.contains('page')))el=el.parentNode;return el;}
  function progress(){var m=root.scrollHeight-root.clientHeight;if(bar)bar.style.width=(m>0?(root.scrollTop/m*100):0)+'%';}
  function spyUpdate(){
    var cur=null;
    for(var i=0;i<spy.length;i++){if(spy[i].el.getBoundingClientRect().top<120)cur=spy[i];else break;}
    spy.forEach(function(s){s.a.classList.toggle('cur',s===cur);});
  }
  function show(hash){
    var id=''; try{id=decodeURIComponent((hash||'').replace(/^#/,''));}catch(e){}
    var el=id?document.getElementById(id):null, pg=el?pageOf(el):null;
    if(!pg){pg=pages[0];el=null;}
    var turned=pg!==current; current=pg;
    pages.forEach(function(p){p.classList.toggle('active',p===pg);});
    links.forEach(function(a){var on=a.getAttribute('data-page')===pg.id;a.classList.toggle('on',on);if(on)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});
    subs.forEach(function(s){s.classList.toggle('on',s.getAttribute('data-for')===pg.id);});
    spy=[].slice.call(document.querySelectorAll('.sn-sub.on a[href^="#"]')).map(function(a){return {a:a,el:document.getElementById(a.getAttribute('href').slice(1))};}).filter(function(s){return s.el;});
    var label=pg.getAttribute('data-title')||'';
    document.title=label&&pg!==pages[0]?label+' · '+baseTitle:baseTitle;
    if(where)where.textContent=label;
    if(!el||el===pg){window.scrollTo({top:0,left:0,behavior:'instant'});}
    else{el.scrollIntoView({behavior:turned?'instant':'smooth'});}
    body.classList.remove('sn-open');
    var on=document.querySelector('.sn-page.on');
    if(on&&turned){var sn=document.getElementById('sidenav'),r=on.getBoundingClientRect();if(r.top<0||r.bottom>window.innerHeight)sn.scrollTop+=r.top-80;}
    progress();spyUpdate();
  }
  if('scrollRestoration' in history)history.scrollRestoration='manual';
  window.addEventListener('hashchange',function(){show(location.hash);});
  window.addEventListener('popstate',function(){show(location.hash);});
  window.addEventListener('load',function(){if(location.hash)show(location.hash);});
  document.addEventListener('click',function(e){
    if(e.defaultPrevented||e.button!==0||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
    var a=e.target.closest?e.target.closest('a[href^="#"]'):null;
    if(!a)return;
    var h=a.getAttribute('href');
    if(h.length<2||!document.getElementById(h.slice(1)))return;
    e.preventDefault();
    if(h!==location.hash)history.pushState(null,'',h);
    show(h);
  });
  window.addEventListener('scroll',function(){progress();spyUpdate();},{passive:true});
  var t=document.querySelector('.sn-toggle'), sc=document.querySelector('.sn-scrim');
  if(t)t.addEventListener('click',function(){body.classList.toggle('sn-open');});
  if(sc)sc.addEventListener('click',function(){body.classList.remove('sn-open');});
  document.addEventListener('keydown',function(e){if(e.key==='Escape')body.classList.remove('sn-open');});
  window.addEventListener('beforeprint',function(){pages.forEach(function(p){p.classList.add('active');});});
  window.addEventListener('afterprint',function(){show(location.hash);});
  show(location.hash);
})();
</script>
"""


def main(path):
    path = pathlib.Path(path)
    src = path.read_text(encoding="utf-8")
    if MARK in src:
        sys.exit(f"{path} is already paged")
    folder = path.parent

    # ---- chapter facts from the opener ----
    chapnum = re.search(r'<div class="chapnum">(.*?)</div>', src).group(1).strip()
    chaptitle = strip_tags(re.search(r'<header class="opener".*?<h1>(.*?)</h1>', src, re.S).group(1))
    unitline = strip_tags(re.search(r'<div class="unitline">(.*?)</div>', src).group(1))
    seclist = dict()
    for href, tag, ttl in re.findall(
            r'<a href="#([^"]+)"[^>]*><span class="sl-tag">(.*?)</span><span class="sl-title">(.*?)</span></a>', src):
        seclist[href] = (strip_tags(tag), strip_tags(ttl))

    # ---- find the pages: the opener header and every top-level section ----
    page_re = re.compile(r'<(header|section) class="([^"]*)" id="([^"]+)">')
    pages = []
    for m in page_re.finditer(src):
        if m.group(1) == "header" and "opener" not in m.group(2):
            continue
        pages.append(m)
    info = []
    for m in pages:
        pid = m.group(3)
        if pid == "opener":
            tag, ttl = "START HERE", "Chapter Opener"
        else:
            tag, ttl = seclist.get(pid, ("", pid))
        info.append(dict(id=pid, tag=tag, title=ttl, cls=m.group(2), kind=m.group(1)))

    # ---- rebuild the document page by page ----
    out = []
    pos = 0
    for i, m in enumerate(pages):
        out.append(src[pos:m.start()])
        end_tag = f"</{m.group(1)}>"
        end = src.index(end_tag, m.end())
        body = src[m.end():end]
        p = info[i]
        pid = p["id"]

        # ids for parts and headings, collected for the sidebar
        items = []
        counters = {"p": 0, "h": 0}

        def add_id(mm):
            whole, kind = mm.group(0), mm.group(1)
            if 'id="' in whole.split(">")[0]:
                return whole
            key = "p" if kind == "act" else "h"
            counters[key] += 1
            return whole.replace(f'class="{kind}"', f'class="{kind}" id="{pid}-{key}{counters[key]}"', 1)

        body = re.sub(r'<(?:div|h3) class="(act|head)"', add_id, body)
        for mm in re.finditer(r'<div class="act" id="([^"]+)"><span>(.*?)</span><b>(.*?)</b></div>'
                              r'|<h3 class="head" id="([^"]+)">(.*?)</h3>', body, re.S):
            if mm.group(1):
                items.append(("part", mm.group(1), strip_tags(mm.group(2)), strip_tags(mm.group(3))))
            else:
                items.append(("head", mm.group(4), "", strip_tags(mm.group(5))))
        p["items"] = items

        # previous / next buttons
        prev_a = next_a = ""
        if i > 0:
            q = info[i - 1]
            prev_a = (f'<a class="prev" href="#{q["id"]}"><small>&larr; PREVIOUS</small>'
                      f'<b>{esc(q["tag"].title())}: {esc(q["title"])}</b></a>')
        if i + 1 < len(pages):
            q = info[i + 1]
            next_a = (f'<a class="next" href="#{q["id"]}"><small>NEXT &rarr;</small>'
                      f'<b>{esc(q["tag"].title())}: {esc(q["title"])}</b></a>')
        pager = f'<nav class="pager" aria-label="Previous and next page">{prev_a}{next_a}</nav>\n'
        rf = body.rfind('<div class="runfoot">')
        body = body[:rf] + pager + "  " + body[rf:] if rf != -1 else body + pager

        label = f'{p["tag"].title()}: {p["title"]}' if pid != "opener" else "Chapter Opener"
        open_tag = m.group(0).replace(f'class="{m.group(2)}"', f'class="{m.group(2)} page"', 1)
        open_tag = open_tag[:-1] + f' data-title="{esc(label)}">'
        out.append(open_tag + body + end_tag)
        pos = end + len(end_tag)
    out.append(src[pos:])
    doc = "".join(out)

    # ---- sidebar ----
    sn = [f'{MARK}\n<aside class="sidenav" id="sidenav" aria-label="Chapter {chapnum} navigation">',
          '<div class="sn-head">',
          f'<a class="sn-unit" href="../index.html">&larr; {esc(unitline)}</a>',
          f'<div class="sn-chap"><span class="n">{esc(chapnum)}</span><div><small>CHAPTER</small><b>{esc(chaptitle)}</b></div></div>',
          '</div>', '<nav class="sn-pages">']
    for p in info:
        cs = " cs" if "case" in p["cls"] else ""
        sn.append(f'<a class="sn-page{cs}" href="#{p["id"]}" data-page="{p["id"]}">'
                  f'<span class="t">{esc(p["tag"])}</span><span class="h">{esc(p["title"])}</span></a>')
        subs = []
        for kind, iid, tag, text in p["items"]:
            if kind == "part":
                subs.append(f'<li><a class="part" href="#{iid}">{esc(tag.split("·")[-1].strip())}<i>{esc(text)}</i></a></li>')
            else:
                subs.append(f'<li><a href="#{iid}">{esc(text)}</a></li>')
        # section activities, e.g. section-1.1/section-1-1-showdown.html
        sm = re.match(r"SECTION (\d+\.\d+)", p["tag"])
        if sm:
            num = sm.group(1)
            d = folder / f"section-{num}"
            files = sorted(d.glob("*.html"), key=lambda f: next(
                (k for k, s in enumerate(ACTIVITY_ORDER) if f.stem.endswith(s)), 99)) if d.is_dir() else []
            if files:
                subs.append('<li class="grp">SECTION ACTIVITIES</li>')
                for f in files:
                    t = title_of(f)
                    name, _, kind_ = t.rpartition(" · ")
                    kind_ = re.sub(r"\s+\d+\.\d+$", "", kind_) if name else ""
                    text = f"{kind_}: {name}" if name else t
                    subs.append(f'<li><a class="act-link" href="section-{num}/{f.name}">{esc(text)}</a></li>')
        if subs:
            sn.append(f'<ol class="sn-sub" data-for="{p["id"]}">' + "".join(subs) + "</ol>")
    sn.append("</nav>")

    res = []
    for pat, label in (("lecture-slides-*.html", "LECTURE SLIDES"), ("chapter-*-review.html", "CHAPTER REVIEW"),
                       ("american-chronicles-*.html", "AMERICAN CHRONICLES")):
        for f in sorted(folder.glob(pat)):
            t = title_of(f)
            t = re.sub(r"^(Lecture Slides \d+ - |American Chronicles: )", "", t)
            t = re.sub(r"( · Chapter \d+ Review| \| E Pluribus Unum.*)$", "", t)
            res.append(f'<a href="{f.name}"><small>{label}</small>{esc(t)}</a>')
    if res:
        sn.append('<div class="sn-res"><h4>CHAPTER RESOURCES</h4>' + "".join(res) + "</div>")
    sn.append('</aside>\n<div class="sn-scrim" aria-hidden="true"></div>\n')
    sidebar = "\n".join(sn)

    # ---- top bar: brand + current page + menu button (sidebar replaces the link row) ----
    doc = re.sub(r'(<nav class="topnav"[^>]*>)\s*(<span class="brand">.*?</span>).*?</nav>',
                 lambda mm: (f'{mm.group(1)}\n  <button class="sn-toggle" type="button" aria-controls="sidenav">'
                             f'&#9776; CONTENTS</button>{mm.group(2)}<span class="where" id="sn-where"></span>\n</nav>'),
                 doc, count=1, flags=re.S)

    doc = doc.replace('<body>\n', '<body>\n' + sidebar, 1)
    doc = doc.replace("</head>", CSS + "</head>", 1)
    # the old progress-bar script is replaced by the paging script
    doc = re.sub(r"<script>\s*\(function\(\)\{var b=document\.getElementById\('bar'\).*?</script>\n?", "", doc, flags=re.S)
    doc = doc.replace("</body>", JS + "</body>", 1)
    path.write_text(doc, encoding="utf-8")
    print(f"paged {path}: {len(info)} pages")


if __name__ == "__main__":
    for a in sys.argv[1:]:
        main(a)
