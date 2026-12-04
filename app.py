"""Local tutor demo: multi-tenant RAG + Socratic prompt + vision routing, all local (Ollama).
  python3 app.py ingest   # PDFs -> per-school index
  python3 app.py          # serve http://localhost:8000
"""
import base64, glob, json, math, os, re, subprocess, sys, time, urllib.request
from collections import Counter
from http.server import BaseHTTPRequestHandler, HTTPServer

OLLAMA = "http://localhost:11434/api/chat"
TEXT_MODEL = os.getenv("TEXT_MODEL", "qwen3.5:4b")   # cheap path: every text question
VISION_MODEL = os.getenv("VISION_MODEL", "qwen3.5:9b")  # only when a student uploads an image
HEAD = re.compile(r"^(Chapter \d+:.*|\d+\.\d+ .*)$")
tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())

# ---- ingest: pdf -> pages -> chunks keyed by heading path; one index file PER SCHOOL ----
def ingest():
    for sdir in glob.glob("schools/*"):
        chunks = []
        for pdf in glob.glob(f"{sdir}/books/*.pdf"):
            pages = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout.split("\f")
            chap = sec = ""
            for pno, page in enumerate(pages, 1):
                for para in re.split(r"\n\s*\n", page):
                    lines = [l.strip() for l in para.strip().split("\n") if l.strip()]
                    body = []
                    for l in lines:
                        if HEAD.match(l):
                            if l.startswith("Chapter"): chap, sec = l, ""
                            else: sec = l
                        else: body.append(l)
                    if body:
                        chunks.append({"book": os.path.basename(pdf), "page": pno, "path": f"{chap} > {sec}".strip(" >"), "text": " ".join(body)})
        json.dump(chunks, open(f"{sdir}/index.json", "w"))
        print(sdir, len(chunks), "chunks")

# ---- retrieve: BM25 inside ONE school's index (isolation = separate file, never a shared filter) ----
STOP = set("what does the of a is are to in how why and or it mean do i can you my me this that when with for".split())
def search(school, query, k=4):
    chunks = json.load(open(f"schools/{school}/index.json"))
    docs = [tok(c["path"] + " " + c["text"]) for c in chunks]
    N, avg = len(docs), sum(map(len, docs)) / len(docs)
    df = Counter(t for d in docs for t in set(d))
    def score(d):
        tf, s = Counter(d), 0.0
        for t in set(tok(query)) - STOP:
            if t in tf: s += math.log(1 + (N - df[t] + .5) / (df[t] + .5)) * tf[t] * 2.5 / (tf[t] + 1.5 * (.25 + .75 * len(d) / avg))
        return s
    ranked = sorted(zip(map(score, docs), chunks), key=lambda x: -x[0])
    return [c for s, c in ranked[:k] if s > 0]

def llm(model, messages):
    req = urllib.request.Request(OLLAMA, json.dumps({"model": model, "messages": messages, "stream": False, "think": False}).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=300))["message"]["content"].strip()

SOCRATIC = ("You are a Socratic tutor for a school student. Use ONLY the textbook excerpts below. "
 "Do not hand over the final answer. Reply in at most 4 short sentences: give one hint from the excerpt, "
 "then ask ONE guiding question that moves the student a step closer. Cite the source like [Book p.N]. "
 "If the excerpts do not cover the question, say it is not in this school's textbooks and suggest asking the teacher.")

def chat(school, message, history, image_b64):
    t0, used = time.time(), [TEXT_MODEL]
    query, seen = message, ""
    if image_b64:  # vision is the expensive step: run once, turn the picture into text, then everything else is cheap text
        seen = llm(VISION_MODEL, [{"role": "user", "content": "Describe this diagram/graph for a tutor: axes, labels, values, shape of lines. Be factual, max 80 words.", "images": [image_b64]}])
        query, used = f"{message} {seen}", [VISION_MODEL, TEXT_MODEL]
    hits = search(school, query)
    ctx = "\n\n".join(f"[{h['book']} p.{h['page']}] ({h['path']}) {h['text']}" for h in hits) or "(no matching excerpts)"
    sys_msg = f"{SOCRATIC}\n\nTEXTBOOK EXCERPTS:\n{ctx}" + (f"\n\nThe student uploaded an image. What it shows: {seen}" if seen else "")
    reply = llm(TEXT_MODEL, [{"role": "system", "content": sys_msg}] + history[-6:] + [{"role": "user", "content": message}])
    return {"reply": reply, "sources": [f"{h['book']} p.{h['page']} · {h['path']}" for h in hits], "models": used, "seen": seen, "secs": round(time.time() - t0, 1)}

PAGE = """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Textbook tutor</title>
<style>
*{box-sizing:border-box}body{margin:0;font:16px/1.5 system-ui,-apple-system,sans-serif;background:#f5f6fa;color:#1b1f2a;height:100vh;display:flex;flex-direction:column}
header{background:#fff;border-bottom:1px solid #e3e6ee;padding:14px 24px;display:flex;align-items:center;gap:20px;flex-wrap:wrap}
header b{font-size:20px;color:#4a3fd6}header span{color:#6b7280;font-size:13px}
.tabs{margin-left:auto;display:flex;gap:6px}.tabs button{border:1px solid #d5d9e5;background:#fff;padding:8px 16px;border-radius:999px;cursor:pointer;font:inherit;font-size:14px}
.tabs button.on{background:#4a3fd6;color:#fff;border-color:#4a3fd6}
#log{flex:1;overflow-y:auto;padding:24px;max-width:820px;width:100%;margin:0 auto}
.m{max-width:85%;margin:12px 0;padding:12px 16px;border-radius:16px;white-space:pre-wrap}
.u{background:#4a3fd6;color:#fff;margin-left:auto;border-bottom-right-radius:4px}
.a{background:#fff;border:1px solid #e3e6ee;border-bottom-left-radius:4px}
.u img{max-width:220px;border-radius:8px;display:block;margin-bottom:8px}
details{margin-top:10px;font-size:13px;color:#6b7280}summary{cursor:pointer}details p{margin:6px 0;white-space:pre-wrap}
.empty{color:#6b7280;text-align:center;margin-top:40px}.chips{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin-top:14px}
.chips button{border:1px solid #d5d9e5;background:#fff;padding:8px 14px;border-radius:12px;cursor:pointer;font:inherit;font-size:14px}.chips button:hover{border-color:#4a3fd6}
footer{background:#fff;border-top:1px solid #e3e6ee;padding:14px 24px}
form{max-width:820px;margin:0 auto;display:flex;gap:10px;align-items:center}
#q{flex:1;padding:14px 16px;font:inherit;border:1px solid #cdd2e0;border-radius:12px;outline:none}#q:focus{border-color:#4a3fd6;box-shadow:0 0 0 3px #4a3fd622}
.btn{padding:13px 20px;border:0;border-radius:12px;font:inherit;cursor:pointer;background:#4a3fd6;color:#fff}.btn:disabled{opacity:.5;cursor:wait}
.att{background:#fff;color:#1b1f2a;border:1px solid #cdd2e0}
#chip{max-width:820px;margin:0 auto 8px;font-size:13px;color:#4a3fd6;display:none}
</style>
<header><b>Textbook tutor</b><span>AI tutor demo · local Qwen3.5 via Ollama · sample textbooks</span><div class=tabs id=tabs></div></header>
<div id=log></div>
<footer><div id=chip></div>
<form id=form><input id=file type=file accept=image/* hidden><button type=button class="btn att" id=att title="Attach a diagram or graph">📎 Attach image</button>
<input id=q autocomplete=off autofocus placeholder="Ask about your textbook..."><button class=btn id=send>Ask</button></form></footer>
<script>
const $=id=>document.getElementById(id),SUG={greenfield:["What does the slope of a velocity-time graph tell me?","How do I calculate acceleration?"],riverside:["Why does photosynthesis slow down on a cloudy day?","What does a velocity-time graph show?"]};
let school,hist=[],img=null;
fetch('/schools').then(r=>r.json()).then(l=>{$('tabs').innerHTML=l.map(s=>`<button data-s=${s}>${s[0].toUpperCase()+s.slice(1)} School</button>`).join('');
 $('tabs').onclick=e=>e.target.dataset.s&&pick(e.target.dataset.s);pick(l[0])});
function pick(s){school=s;hist=[];clearImg();[...$('tabs').children].forEach(b=>b.classList.toggle('on',b.dataset.s==s));
 $('log').innerHTML=`<div class=empty>Ask a question about the ${s} textbook.<div class=chips>${SUG[s].map(t=>`<button>${t}</button>`).join('')}</div></div>`;
 $('log').querySelector('.chips').onclick=e=>e.target.tagName=='BUTTON'&&send(e.target.textContent);$('q').focus()}
function clearImg(){img=null;$('file').value='';$('chip').style.display='none'}
$('att').onclick=()=>$('file').click();
$('file').onchange=()=>{const f=$('file').files[0];if(!f)return;const r=new FileReader();r.onload=()=>{img=r.result;$('chip').textContent='📎 '+f.name+' attached (click Ask to send)';$('chip').style.display='block'};r.readAsDataURL(f)};
function bubble(c,t){const d=document.createElement('div');d.className='m '+c;if(t)d.textContent=t;$('log').append(d);$('log').scrollTop=1e9;return d}
$('form').onsubmit=e=>{e.preventDefault();send($('q').value)};
async function send(m){m=m.trim();if(!m&&!img)return;m=m||'What does this show?';if($('log').querySelector('.empty'))$('log').innerHTML='';
 const u=bubble('u');if(img){const i=document.createElement('img');i.src=img;u.append(i)}u.append(m);
 const sent=img;img=null;$('chip').style.display='none';$('file').value='';$('q').value='';$('send').disabled=true;
 const w=bubble('a','Thinking...');
 try{const r=await(await fetch('/chat',{method:'POST',body:JSON.stringify({school,message:m,history:hist,image:sent&&sent.split(',')[1]})})).json();
  w.textContent=r.reply;const d=document.createElement('details');
  d.innerHTML=`<summary>${r.models.join(' + ')} · ${r.secs}s · ${r.sources.length} sources</summary>${r.seen?`<p><b>Vision read:</b> ${r.seen}</p>`:''}<p><b>Sources:</b>\\n${r.sources.join('\\n')||'none found'}</p>`;
  w.append(d);hist.push({role:'user',content:m},{role:'assistant',content:r.reply})}
 catch(err){w.textContent='Error: '+err}
 $('send').disabled=false;$('q').focus();$('log').scrollTop=1e9}
</script>
"""

class H(BaseHTTPRequestHandler):
    def _send(self, body, ctype="application/json"):
        self.send_response(200); self.send_header("Content-Type", ctype); self.end_headers(); self.wfile.write(body if isinstance(body, bytes) else body.encode())
    def do_GET(self):
        if self.path == "/schools": self._send(json.dumps(sorted(os.path.basename(p) for p in glob.glob("schools/*"))))
        else: self._send(PAGE, "text/html")
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        try: out = chat(d["school"], d["message"], d.get("history", []), d.get("image"))
        except Exception as e: out = {"reply": f"error: {e}", "sources": [], "models": [], "seen": "", "secs": 0}
        self._send(json.dumps(out))

if __name__ == "__main__":
    if sys.argv[1:] == ["ingest"]: ingest()
    else: print("http://localhost:8000"); HTTPServer(("", 8000), H).serve_forever()
