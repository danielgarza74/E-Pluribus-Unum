#!/usr/bin/env python3
"""Turn a chapter's Case Study into an assignment, inside the chapter page itself.

It works like the American Chronicles assignments: a name row, an answer box under
every Analyze question and under the Synthesis Task, and Save Progress / Load
Progress / Finished buttons. Finished downloads a .json file that the student
uploads to Canvas. Answers are also kept in the browser (localStorage) as the
student types, so leaving the page and coming back does not lose work.

Only the Case Study section changes. Everything else in the chapter stays as it is.
Running the script again on a file that already has the assignment does nothing.

Usage:  python3 tools/case_study_assignment.py unit-1/chapter-1/chapter-1-roots-of-the-republic.html [...]
"""
import html
import json
import pathlib
import re
import sys

MARK = "<!-- case-study-assignment -->"

CSS = """<style id="case-asg-css">
/* Case Study assignment (same controls as the American Chronicles assignments) */
.cs-asg .namerow{display:grid;grid-template-columns:1fr 1fr 110px 170px;gap:10px;margin:22px 0 10px;font-family:var(--sans)}
.cs-asg label.nm{display:block;font-family:var(--cond);font-weight:700;font-size:14px;letter-spacing:.14em;color:var(--unit);margin-bottom:3px}
.cs-asg input[type=text],.cs-asg textarea{width:100%;font:16px/1.45 var(--serif);color:var(--ink);background:#fff;border:2px solid var(--unit-mid);border-radius:8px;padding:8px 10px}
.cs-asg input[readonly]{background:var(--unit-lt)}
.cs-asg textarea{display:block;min-height:110px;resize:vertical;margin:8px 0 4px}
.cs-asg textarea.syn{min-height:240px}
.cs-asg .bad{border-color:var(--coral)!important;background:#fff3f0!important}
.cs-asg input:focus-visible,.cs-asg textarea:focus-visible,.cs-asg .btn:focus-visible{outline:3px solid var(--pale);outline-offset:2px}
.cs-asg .asg-note{font-family:var(--sans);font-size:14.5px;line-height:1.5;background:#fff;border:1px dashed var(--unit-mid);border-radius:8px;padding:10px 14px;margin:0 0 8px}
.cs-asg .asg-note b{font-family:var(--cond);letter-spacing:.14em;color:var(--unit)}
.cs-asg .btns{display:flex;flex-wrap:wrap;gap:10px;margin:22px 0 6px}
.cs-asg .btn{font:700 15px var(--sans);border:2px solid var(--unit);background:#fff;color:var(--unit);border-radius:8px;padding:11px 16px;cursor:pointer}
.cs-asg .btn.pri{background:var(--unit);color:#fff}
.cs-asg .btn:disabled{background:#cfcaba;border-color:#b7b29f;color:#6a6a60;cursor:not-allowed}
.cs-asg .msg{font:14.5px/1.45 var(--sans);min-height:20px;margin:6px 0}
.cs-asg .msg.err{color:var(--coral);font-weight:700}.cs-asg .msg.ok{color:var(--sage);font-weight:700}
@media (max-width:700px){.cs-asg .namerow{grid-template-columns:1fr 1fr}}
@media print{.cs-asg .btns,.cs-asg .msg,.cs-asg .asg-note{display:none}}
</style>
"""

NAMEROW = """<div class="namerow"><div><label class="nm" for="cs-fn">FIRST NAME</label><input type="text" id="cs-fn" autocomplete="given-name"></div><div><label class="nm" for="cs-ln">LAST NAME</label><input type="text" id="cs-ln" autocomplete="family-name"></div><div><label class="nm" for="cs-pd">PERIOD</label><input type="text" id="cs-pd" inputmode="numeric"></div><div><label class="nm" for="cs-dt">DATE</label><input type="text" id="cs-dt" readonly></div></div>
    <p class="asg-note"><b>ASSIGNMENT</b> Type your answer in the box under each question and under the Synthesis Task. Your work is kept in this browser as you type. Use Save Progress to keep a copy you can load later. When every box is filled, press Finished and upload the file it downloads to Canvas.</p>
"""

BUTTONS = """
    <div class="btns">
      <button type="button" class="btn" id="cs-savep">Save Progress</button>
      <button type="button" class="btn" id="cs-loadp">Load Progress</button>
      <input type="file" id="cs-loadf" accept=".json,application/json" hidden>
      <button type="button" class="btn pri" id="cs-finish" disabled>Finished — Download File to Submit</button>
    </div>
    <div class="msg" id="cs-msg" role="status" aria-live="polite"></div>"""

JS = """<script id="case-asg-js">
(function(){
const CFG=__CFG__;
const box=document.getElementById("case");if(!box)return;
const $=s=>box.querySelector(s),$$=s=>Array.from(box.querySelectorAll(s));
function nm(){return{first:$("#cs-fn").value.trim(),last:$("#cs-ln").value.trim(),period:$("#cs-pd").value.trim()}}
function answers(){const a={};$$("[data-f]").forEach(el=>a[el.dataset.f]=el.value);return a}
function complete(){const n=nm();return !!(n.first&&n.last&&n.period)&&$$("[data-f]").every(el=>el.value.trim())}
function render(){$("#cs-finish").disabled=!complete()}
const today=()=>new Date().toLocaleDateString("en-US",{year:"numeric",month:"long",day:"numeric"});
function payload(done){const n=nm();return{packet:CFG.packet,course:CFG.course,version:1,saved:new Date().toISOString(),completed:!!done,student:{first:n.first,last:n.last,period:n.period,date:done?$("#cs-dt").value:""},answers:answers()}}
function save(){try{localStorage.setItem(CFG.store,JSON.stringify(payload(false)))}catch(e){}}
function fname(n,suffix){const base=(n.last+"_"+n.first).normalize("NFD").replace(/[\\u0300-\\u036f]/g,"").replace(/[^A-Za-z0-9_\\-]+/g,"_");return base+"-"+CFG.packet+suffix+".json"}
function dl(obj,name){const b=new Blob([JSON.stringify(obj,null,2)],{type:"application/json"}),a=document.createElement("a");a.href=URL.createObjectURL(b);a.download=name;document.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},500)}
function say(t,c){const m=$("#cs-msg");m.textContent=t;m.className="msg "+(c||"")}
function apply(d){const a=d.answers||{};$$("[data-f]").forEach(el=>{if(a[el.dataset.f]!=null)el.value=a[el.dataset.f]});const s=d.student||{};$("#cs-fn").value=s.first||"";$("#cs-ln").value=s.last||"";$("#cs-pd").value=s.period||"";$("#cs-dt").value=(d.completed&&s.date)?s.date:"";render()}
box.addEventListener("input",()=>{render();save()});
$("#cs-dt").value="";$("#cs-dt").placeholder="Fills in when you finish";
$("#cs-savep").addEventListener("click",()=>{const n=nm();if(!n.first||!n.last){say("Type your first and last name first, then save.","err");[$("#cs-fn"),$("#cs-ln")].forEach(i=>{if(!i.value.trim())i.classList.add("bad")});return}dl(payload(false),fname(n,"-PROGRESS"));say("Saved. Keep that file. Use Load Progress later. Do not upload it to Canvas until you are finished.","ok")});
$("#cs-loadp").addEventListener("click",()=>$("#cs-loadf").click());
$("#cs-loadf").addEventListener("change",ev=>{const f=ev.target.files[0];if(!f)return;const r=new FileReader();r.onload=()=>{try{const d=JSON.parse(r.result);if(d.packet!==CFG.packet)throw 0;apply(d);say("Progress loaded.","ok");save()}catch(x){say("That file does not match this assignment. Choose the -PROGRESS file you saved from this Case Study.","err")}};r.readAsText(f);ev.target.value=""});
$("#cs-finish").addEventListener("click",()=>{if(!complete()){say("Not finished yet. Fill in your name, period, and every answer box.","err");return}$("#cs-dt").value=today();const name=fname(nm(),"");dl(payload(true),name);say("Done. Your file "+name+" was downloaded. Upload that file to Canvas.","ok");try{localStorage.setItem(CFG.store,JSON.stringify(payload(true)))}catch(e){}});
["#cs-fn","#cs-ln","#cs-pd"].forEach(i=>$(i).addEventListener("input",e=>e.target.classList.remove("bad")));
try{const raw=localStorage.getItem(CFG.store);if(raw){const d=JSON.parse(raw);if(d.packet===CFG.packet)apply(d)}}catch(e){}
render();
})();
</script>
"""


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def convert(path):
    p = pathlib.Path(path)
    src = p.read_text(encoding="utf-8")
    if MARK in src:
        return "already done"

    m = re.search(r'<section class="case section page" id="case" data-title="([^"]*)">', src)
    if not m:
        raise SystemExit(f"{path}: no Case Study section found")
    start = m.start()
    end = src.index("</section>", start) + len("</section>")
    case = src[start:end]
    title = html.unescape(m.group(1)).replace("Case Study: ", "", 1)

    um = re.search(r"unit-(\d+)/chapter-(\d+)/", p.as_posix())
    unit, chap = um.group(1), um.group(2)

    # 1. mark the section and add the name row at the top of its content
    case = case.replace('class="case section page"', 'class="case section page cs-asg"', 1)
    case = case.replace('<div class="content">', '<div class="content">\n    ' + NAMEROW, 1)

    # 2. an answer box under every Analyze question, named by document letter
    def doc_sub(dm):
        block = dm.group(0)
        letter = re.search(r'<div class="letter">([A-Z])</div>', block).group(1)
        n = 0

        def think_sub(tm):
            def li_sub(lm):
                nonlocal n
                n += 1
                q = strip_tags(lm.group(1))
                q = re.sub(r"\s+", " ", q)[:120]
                fid = f"{letter.lower()}{n}"
                return (f'<li>{lm.group(1)}<textarea data-f="{fid}" rows="4" '
                        f'aria-label="Document {letter}, question {n}: {html.escape(q, quote=True)}"></textarea></li>')
            return re.sub(r"<li>(.*?)</li>", li_sub, tm.group(0), flags=re.S)

        return re.sub(r'<div class="think">.*?</div>', think_sub, block, flags=re.S)

    case, ndocs = re.subn(r'<div class="doc">.*?<div class="think">.*?</div>', doc_sub, case, flags=re.S)
    if ndocs < 3:
        raise SystemExit(f"{path}: expected at least 3 documents, found {ndocs}")

    # 3. the Synthesis Task box, then the buttons
    sm = re.search(r'(<div class="thinking"[^>]*><b class="t">SYNTHESIS TASK</b>.*?</ul>)(\s*</div>)', case, flags=re.S)
    if not sm:
        raise SystemExit(f"{path}: no Synthesis Task found")
    syn = ('\n      <textarea class="syn" data-f="synthesis" rows="10" '
           'aria-label="Synthesis Task paragraph"></textarea>')
    case = case[:sm.end(1)] + syn + sm.group(2) + BUTTONS + case[sm.end():]

    nboxes = case.count("<textarea")
    cfg = {
        "packet": f"EPU_{chap}_CASE_STUDY",
        "store": f"epu_{chap}_case_study",
        "course": f"E PLURIBUS UNUM · UNIT {unit} · CHAPTER {chap} · CASE STUDY: {title.upper()}",
    }
    js = JS.replace("__CFG__", json.dumps(cfg, ensure_ascii=False))

    src = src[:start] + MARK + "\n" + case + src[end:]
    src = src.replace("</head>", CSS + "</head>", 1)
    i = src.rindex("</body>")
    src = src[:i] + js + src[i:]
    p.write_text(src, encoding="utf-8")
    return f"{ndocs} documents, {nboxes} answer boxes"


if __name__ == "__main__":
    for a in sys.argv[1:]:
        print(a, "->", convert(a))
