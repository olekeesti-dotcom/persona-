import io, re, uuid, time, secrets, hashlib, difflib, ipaddress, socket
from datetime import datetime, timezone
from urllib.parse import urlparse
from typing import Any
import httpx
from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from fastapi import FastAPI, Request, Response, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel, Field
from pypdf import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

VERSION="0.2.0"; MAX_UPLOAD=5*1024*1024; MAX_TEXT=250000; COOKIE="persona_guest"
app=FastAPI(title="PERSONA",version=VERSION,docs_url=None,redoc_url=None)
SESSIONS:dict[str,dict[str,Any]]={}
CASES={
"harbor":{"id":"harbor","title":"The Harbor Procurement File","topic":"Procurement integrity","synthetic":True,
"summary":"Reconcile conflicting delivery records and a public procurement statement.",
"documents":[
{"id":"D-01","title":"Tender summary","date":"2026-03-04","source":"Synthetic procurement portal","text":"The Harbor Renewal tender was awarded on 4 March 2026 for EUR 1.8 million.","hash":"h1"},
{"id":"D-02","title":"Supplier delivery note","date":"2026-03-16","source":"Synthetic supplier record","text":"The supplier states that the first shipment was delivered on 16 March 2026. The note lists 120 units and EUR 410,000.","hash":"h2"},
{"id":"D-03","title":"Copied delivery note","date":"2026-03-16","source":"Synthetic supplier record","text":"The supplier states that the first shipment was delivered on 16 March 2026. The note lists 120 units and EUR 410,000.","hash":"h2"},
{"id":"D-04","title":"Committee minutes","date":"2026-04-02","source":"Synthetic committee minutes","text":"Committee members were told that the first shipment had not arrived by 25 March. Members requested an independent receiving log.","hash":"h4"}],
"claims":[
{"id":"C-01","text":"The tender was awarded on 4 March 2026.","status":"supported","basis":"D-01","note":"Directly stated in the tender summary."},
{"id":"C-02","text":"The first shipment was delivered on 16 March 2026.","status":"disputed","basis":"D-02; D-04","note":"Supplier note says delivered; later minutes report non-arrival by 25 March."},
{"id":"C-03","text":"The first shipment contained 120 units.","status":"single-source","basis":"D-02","note":"Only one unique source record supports the quantity."}],
"timeline":[{"date":"2026-03-04","event":"Tender awarded","source":"D-01"},{"date":"2026-03-16","event":"Supplier records first shipment","source":"D-02"},{"date":"2026-03-25","event":"Committee told shipment had not arrived by this date","source":"D-04"},{"date":"2026-04-02","event":"Committee requests receiving log","source":"D-04"}],
"edges":[{"from":"D-01","to":"C-01","type":"supports"},{"from":"D-02","to":"C-02","type":"supports"},{"from":"D-04","to":"C-02","type":"contradicts"},{"from":"D-02","to":"C-03","type":"supports"},{"from":"D-02","to":"D-03","type":"duplicate"}],
"report":"A supplier note records delivery on 16 March, while committee minutes say the shipment had not arrived by 25 March. The documents do not independently establish physical receipt. Obtain the signed receiving log, warehouse intake record and payment approval trail. D-02 and D-03 are exact duplicates and count as one underlying record."},
"climate":{"id":"climate","title":"The Climate Grant Review","topic":"Grant reporting","synthetic":True,
"summary":"Distinguish forecasts, revised estimates and measured outcomes.",
"documents":[
{"id":"D-01","title":"Initial proposal","date":"2025-10-02","source":"Synthetic grant application","text":"The proposal estimates annual emissions reductions of 12,000 tonnes after full operation.","hash":"c1"},
{"id":"D-02","title":"Engineering revision","date":"2026-01-19","source":"Synthetic engineering memo","text":"The revised model estimates annual reductions of 8,400 tonnes, subject to commissioning and baseline validation.","hash":"c2"},
{"id":"D-03","title":"Public update","date":"2026-02-12","source":"Synthetic public update","text":"The project has already reduced annual emissions by 12,000 tonnes, according to the progress page.","hash":"c3"},
{"id":"D-04","title":"Independent review","date":"2026-02-26","source":"Synthetic review note","text":"No post-commissioning measurement dataset was provided. The 8,400 tonne figure remains modelled, not observed.","hash":"c4"}],
"claims":[
{"id":"C-01","text":"The proposal forecast 12,000 tonnes of annual reductions.","status":"supported","basis":"D-01","note":"A forecast is not an achieved result."},
{"id":"C-02","text":"The revised model estimated 8,400 tonnes annually.","status":"supported","basis":"D-02; D-04","note":"The figure is modelled and awaits measurement."},
{"id":"C-03","text":"The project had already reduced emissions by 12,000 tonnes.","status":"disputed","basis":"D-03; D-04","note":"Public statement conflicts with the absence of a measured dataset."}],
"timeline":[{"date":"2025-10-02","event":"Initial forecast submitted","source":"D-01"},{"date":"2026-01-19","event":"Engineering model revised","source":"D-02"},{"date":"2026-02-12","event":"Public update describes reductions as achieved","source":"D-03"},{"date":"2026-02-26","event":"Review finds no measurement dataset","source":"D-04"}],
"edges":[{"from":"D-01","to":"C-01","type":"supports"},{"from":"D-02","to":"C-02","type":"supports"},{"from":"D-04","to":"C-02","type":"supports"},{"from":"D-03","to":"C-03","type":"supports"},{"from":"D-04","to":"C-03","type":"contradicts"}],
"report":"The analytical issue is a category shift from forecast to achieved impact. The original 12,000-tonne figure was a proposal estimate. A later model reduced the estimate to 8,400 tonnes, still conditional and unverified by measurements. Request baseline methodology, commissioning records, monitoring data and an assurance statement."},
"research":{"id":"research","title":"The Research Citation Trail","topic":"Research integrity","synthetic":True,
"summary":"Trace how a cautious finding becomes an overconfident secondary claim.",
"documents":[
{"id":"D-01","title":"Primary study abstract","date":"2024-05-10","source":"Synthetic journal abstract","text":"The study reports an association between intervention and outcome in an observational cohort. The authors note that the design cannot establish causation.","hash":"r1"},
{"id":"D-02","title":"Blog summary","date":"2024-06-03","source":"Synthetic blog post","text":"A new intervention causes the outcome, researchers say. The summary links to a study but omits design limitations.","hash":"r2"},
{"id":"D-03","title":"Newsletter excerpt","date":"2024-06-08","source":"Synthetic newsletter","text":"A new intervention causes the outcome, researchers say. The summary links to a study but omits design limitations.","hash":"r2"},
{"id":"D-04","title":"Methods commentary","date":"2024-06-15","source":"Synthetic methods note","text":"The primary paper is observational and reports association, not a causal estimate. Confounding remains plausible.","hash":"r4"}],
"claims":[
{"id":"C-01","text":"The primary study reports an association.","status":"supported","basis":"D-01; D-04","note":"Consistent with both sources."},
{"id":"C-02","text":"The intervention causes the measured outcome.","status":"disputed","basis":"D-02; D-01; D-04","note":"Secondary summary overstates the primary design."},
{"id":"C-03","text":"The blog and newsletter repeat the same wording.","status":"supported","basis":"D-02; D-03","note":"Exact text match; not independent corroboration."}],
"timeline":[{"date":"2024-05-10","event":"Primary observational study published","source":"D-01"},{"date":"2024-06-03","event":"Blog summarizes the study as causal","source":"D-02"},{"date":"2024-06-08","event":"Newsletter repeats the wording","source":"D-03"},{"date":"2024-06-15","event":"Methods commentary explains causal limitation","source":"D-04"}],
"edges":[{"from":"D-01","to":"C-01","type":"supports"},{"from":"D-04","to":"C-01","type":"supports"},{"from":"D-02","to":"C-02","type":"overstates"},{"from":"D-01","to":"C-02","type":"contradicts"},{"from":"D-04","to":"C-02","type":"contradicts"},{"from":"D-02","to":"D-03","type":"duplicate"}],
"report":"The citation chain shows how an observational finding can become a causal headline through secondary summaries. The blog and newsletter use identical wording and should not be counted as independent confirmation. Return to the primary methods and distinguish association, causation and replication."}
}
class Submission(BaseModel):
 text:str=Field(min_length=1,max_length=MAX_TEXT)
 title:str=Field(default="Pasted text",max_length=160)
 consent:bool=False

def prune():
 now=time.time()
 for sid in list(SESSIONS):
  if now-SESSIONS[sid]["created"]>7*86400: del SESSIONS[sid]
def sid_for(request:Request)->str:
 sid=request.cookies.get(COOKIE)
 if not sid or sid not in SESSIONS:
  sid=secrets.token_urlsafe(24); SESSIONS[sid]={"created":time.time(),"records":{},"events":[]}
 return sid
def rate_guard(sid:str):
 now=time.time(); events=[x for x in SESSIONS[sid].get("events",[]) if now-x<3600]
 if len(events)>=30: raise HTTPException(429,"Guest session limit: 30 submissions per hour.")
 if len(SESSIONS[sid]["records"])>=20: raise HTTPException(429,"Guest session limit: 20 analyses. Delete older records to continue.")
 events.append(now); SESSIONS[sid]["events"]=events
def dates(text:str)->list[str]:
 return sorted(set(re.findall(r"\b(?:19|20)\d{2}[-/](?:0?[1-9]|1[0-2])[-/](?:0?[1-9]|[12]\d|3[01])\b",text)))
def language(text:str)->str:
 if re.search(r"[\u0400-\u04ff]",text): return "Cyrillic (heuristic)"
 if re.search(r"\b(the|and|with|from|this|that)\b",text,re.I): return "English (heuristic)"
 return "Undetermined"
def claims_from(text:str)->list[dict[str,str]]:
 s=[x.strip() for x in re.split(r"(?<=[.!?])\s+|\n+",text) if len(x.strip())>=35]
 return [{"id":"C-%02d"%i,"text":x[:600],"status":"unreviewed","basis":"Submitted document","note":"Automatically extracted candidate; verify against original context."} for i,x in enumerate(s[:30],1)]
def add_record(text:str,title:str,source:str,sid:str)->dict:
 if len(text)>MAX_TEXT: raise HTTPException(413,"Text exceeds the analysis limit.")
 digest=hashlib.sha256(text.encode()).hexdigest(); docid="D-"+uuid.uuid4().hex[:8].upper()
 doc={"id":docid,"title":title,"source":source,"length":len(text),"sha256":digest,"language":language(text),"dates":dates(text),"excerpt":text[:1000]}
 exact=[]; similar=[]
 for r in SESSIONS[sid]["records"].values():
  for old in r["documents"]:
   if old.get("sha256")==digest: exact.append(old["id"])
   elif difflib.SequenceMatcher(None,text[:4000].lower(),old.get("_text","")[:4000].lower()).ratio()>=.92: similar.append(old["id"])
 doc["duplicate_of"]=exact[0] if exact else None; doc["similar_to"]=similar
 cs=claims_from(text)
 timeline=[{"date":d,"event":"Date mention extracted (not independently verified)","source":docid} for d in doc["dates"]]
 report={"title":title,"created_at":datetime.now(timezone.utc).isoformat(),"assessment":"Unreviewed analytical leads — not verified findings","summary":"Processed %s characters; extracted %s candidate claims and %s distinct date mentions."%(format(len(text),","),len(cs),len(timeline)),
 "method":"Deterministic text processing. No external LLM. Candidate claims require human review.",
 "caveats":["Language detection is heuristic.","Date mentions are not verified events.","URL reachability does not establish source reliability.","Duplicate similarity is a review signal, not proof of copying."]}
 rec={"id":uuid.uuid4().hex[:10],"title":title,"documents":[{**doc,"_text":text}],"claims":cs,"timeline":timeline,"edges":[{"from":docid,"to":c["id"],"type":"candidate"} for c in cs],"report":report,"created":time.time()}
 SESSIONS[sid]["records"][rec["id"]]=rec
 return public_record(rec)
def public_record(r:dict)->dict:
 clean={k:v for k,v in r.items() if k not in ("created",)}
 clean["documents"]=[{k:v for k,v in d.items() if k != "_text"} for d in clean.get("documents",[])]
 return clean
def own_record(request:Request,rid:str):
 sid=request.cookies.get(COOKIE)
 if not sid or sid not in SESSIONS or rid not in SESSIONS[sid]["records"]: raise HTTPException(404,"Analysis not found in this guest session.")
 return sid,SESSIONS[sid]["records"][rid]
def safe_host(host:str):
 try: ips={x[4][0] for x in socket.getaddrinfo(host,None,type=socket.SOCK_STREAM)}
 except OSError: raise HTTPException(400,"Could not resolve source host.")
 if not ips: raise HTTPException(400,"No source address found.")
 for raw in ips:
  ip=ipaddress.ip_address(raw)
  if not ip.is_global: raise HTTPException(400,"Private, local and reserved network addresses are blocked.")
def pdf_for(r:dict)->bytes:
 out=io.BytesIO(); p=canvas.Canvas(out,pagesize=A4); w,h=A4; y=h-48
 p.setTitle("PERSONA report"); p.setFont("Helvetica-Bold",17); p.drawString(44,y,"PERSONA | Analytical report"); y-=28; p.setFont("Helvetica",9)
 lines=["Case: "+r["title"],"Created: "+r["report"]["created_at"],r["report"]["assessment"],"",r["report"]["summary"],"","DOCUMENTS"]
 for d in r["documents"]: lines += [d["id"]+" — "+d["title"],"Source: "+d["source"],"SHA-256: "+d["sha256"]]
 lines += ["","CANDIDATE CLAIMS"]
 for c in r["claims"]: lines += [c["id"]+" ["+c["status"]+"]: "+c["text"],"Basis: "+c["basis"]+" | "+c["note"]]
 lines += ["","TIMELINE"]
 for t in r["timeline"]: lines += [t["date"]+": "+t["event"]+" ("+t["source"]+")"]
 lines += ["","METHOD AND LIMITATIONS",r["report"]["method"]]+r["report"]["caveats"]+["","This report is an analytical aid, not a determination of truth."]
 for line in lines:
  chunks=[line[i:i+110] for i in range(0,max(1,len(line)),110)]
  for chunk in chunks:
   if y<45: p.showPage(); y=h-48; p.setFont("Helvetica",9)
   p.drawString(44,y,chunk.encode("latin-1","replace").decode("latin-1")); y-=12
 p.save(); return out.getvalue()
@app.middleware("http")
async def headers(req:Request,call_next):
 prune(); resp=await call_next(req)
 resp.headers["X-Content-Type-Options"]="nosniff"; resp.headers["X-Frame-Options"]="DENY"; resp.headers["Referrer-Policy"]="no-referrer"; resp.headers["Permissions-Policy"]="camera=(), microphone=(), geolocation=()"
 if req.url.path!="/healthz": resp.headers["Cache-Control"]="no-store"
 return resp
@app.get("/healthz")
def health(): return {"status":"ok","version":VERSION}
@app.get("/api/cases")
def cases(): return [{"id":k,"title":v["title"],"topic":v["topic"],"summary":v["summary"],"synthetic":True} for k,v in CASES.items()]
@app.get("/api/cases/{cid}")
def case(cid:str):
 if cid not in CASES: raise HTTPException(404,"Case not found.")
 return CASES[cid]
@app.post("/api/analyze/text")
def analyze_text(body:Submission,request:Request,response:Response):
 if not body.consent: raise HTTPException(400,"Explicit consent is required.")
 sid=sid_for(request); rate_guard(sid); result=add_record(body.text,body.title,"User-submitted text",sid)
 response.set_cookie(COOKIE,sid,httponly=True,secure=request.url.scheme=="https",samesite="strict",max_age=7*86400)
 return result
@app.post("/api/analyze/upload")
async def analyze_upload(request:Request,response:Response,consent:bool=Form(False),file:UploadFile=File(...)):
 if not consent: raise HTTPException(400,"Explicit consent is required.")
 name=(file.filename or "upload").strip(); ext=name.rsplit(".",1)[-1].lower() if "." in name else ""
 if ext not in {"txt","md","csv","json","html","htm","pdf","docx"}: raise HTTPException(415,"Allowed: TXT, MD, CSV, JSON, HTML, PDF, DOCX.")
 raw=await file.read(MAX_UPLOAD+1)
 if len(raw)>MAX_UPLOAD: raise HTTPException(413,"Upload limit is 5 MB.")
 try:
  if ext in {"txt","md","csv","json"}: text=raw.decode("utf-8-sig")
  elif ext in {"html","htm"}: text=BeautifulSoup(raw.decode("utf-8","replace"),"html.parser").get_text(" ",strip=True)
  elif ext=="pdf": text="\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(raw)).pages[:100])
  else: text="\n".join(p.text for p in DocxDocument(io.BytesIO(raw)).paragraphs)
 except Exception as e: raise HTTPException(400,"Could not parse document: "+str(e)[:120])
 if not text.strip(): raise HTTPException(400,"No extractable text found.")
 sid=sid_for(request); rate_guard(sid); result=add_record(text,name,"User upload",sid); result["documents"][0]["format"]=ext
 response.set_cookie(COOKIE,sid,httponly=True,secure=request.url.scheme=="https",samesite="strict",max_age=7*86400); return result
@app.post("/api/analyze/url")
async def analyze_url(request:Request,response:Response,body:dict):
 if not body.get("consent"): raise HTTPException(400,"Explicit consent is required.")
 url=str(body.get("url","")).strip(); u=urlparse(url)
 if u.scheme not in ("http","https") or not u.hostname or u.username or u.password: raise HTTPException(400,"Enter a valid public HTTP(S) URL.")
 safe_host(u.hostname)
 try:
  async with httpx.AsyncClient(timeout=8,follow_redirects=False,headers={"User-Agent":"PERSONA research preview"}) as c: r=await c.get(url)
 except Exception: raise HTTPException(400,"Could not retrieve public URL.")
 if r.is_redirect: raise HTTPException(400,"Redirects are disabled; submit the final public URL.")
 if r.status_code>=400: raise HTTPException(400,"Source returned HTTP "+str(r.status_code))
 if len(r.content)>2*1024*1024: raise HTTPException(413,"Public source exceeds 2 MB.")
 typ=r.headers.get("content-type","").lower()
 if "text/html" in typ: text=BeautifulSoup(r.text,"html.parser").get_text(" ",strip=True)
 elif "text/plain" in typ: text=r.text
 else: raise HTTPException(415,"Only public HTML and plain-text sources are supported.")
 sid=sid_for(request); rate_guard(sid); result=add_record(text,url[:150],url,sid); result["documents"][0]["url"]=url
 response.set_cookie(COOKIE,sid,httponly=True,secure=request.url.scheme=="https",samesite="strict",max_age=7*86400); return result
@app.get("/api/analysis")
def analyses(request:Request):
 sid=request.cookies.get(COOKIE)
 if not sid or sid not in SESSIONS: return []
 return [{"id":r["id"],"title":r["title"],"created":r["report"]["created_at"]} for r in SESSIONS[sid]["records"].values()]
@app.get("/api/analysis/{rid}")
def get_analysis(rid:str,request:Request): return public_record(own_record(request,rid)[1])
@app.delete("/api/analysis/{rid}")
def del_analysis(rid:str,request:Request):
 sid,_=own_record(request,rid); del SESSIONS[sid]["records"][rid]; return {"deleted":True}
@app.delete("/api/session")
def del_session(request:Request,response:Response):
 sid=request.cookies.get(COOKIE)
 if sid: SESSIONS.pop(sid,None)
 response.delete_cookie(COOKIE); return {"deleted":True}
@app.get("/api/analysis/{rid}/report.pdf")
def report(rid:str,request:Request):
 r=own_record(request,rid)[1]
 return StreamingResponse(io.BytesIO(pdf_for(r)),media_type="application/pdf",headers={"Content-Disposition":'attachment; filename="persona-report.pdf"'})
@app.get("/",response_class=HTMLResponse)
def home(): return HTMLResponse(HTML)

HTML=r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PERSONA | Research Workbench</title><style>
:root{--bg:#101923;--panel:#172431;--panel2:#1d2d3c;--line:#2a3d4e;--text:#e8eff4;--muted:#9eb0bf;--accent:#8bd3c7;--warn:#e8bd79}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 system-ui,Segoe UI,sans-serif}.shell{display:grid;grid-template-columns:235px 1fr;min-height:100vh}.side{padding:22px 15px;background:#0c151e;border-right:1px solid var(--line)}.brand{font-size:23px;letter-spacing:.16em;font-weight:800;margin:0 10px}.sub,.small,.muted{color:var(--muted)}.sub{font-size:11px;margin:0 10px 24px}.nav{display:grid;gap:5px}.nav button{background:transparent;text-align:left;border-color:transparent;color:var(--muted)}.nav button.active{background:var(--panel);color:var(--text);border-color:var(--line)}button,input,textarea{font:inherit}button{padding:10px 13px;color:var(--text);background:var(--panel2);border:1px solid var(--line);border-radius:9px;cursor:pointer}button.primary{background:var(--accent);color:#11242b;border-color:var(--accent);font-weight:700}button:disabled{opacity:.5}.main{padding:32px clamp(16px,4vw,55px);max-width:1400px;width:100%;margin:auto}.eyebrow,.tag{font-size:11px;letter-spacing:.13em;text-transform:uppercase;color:var(--accent)}h1{font-size:clamp(28px,4vw,42px);line-height:1.1;margin:8px 0}.lead{color:var(--muted);margin-bottom:25px}.grid{display:grid;grid-template-columns:repeat(12,1fr);gap:15px}.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:19px;min-width:0}.s12{grid-column:span 12}.s8{grid-column:span 8}.s6{grid-column:span 6}.s4{grid-column:span 4}.section{display:none}.section.active{display:block}.nav button{text-align:left}.row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.between{display:flex;justify-content:space-between;align-items:center;gap:12px}.pill{border:1px solid var(--line);border-radius:999px;padding:3px 9px;font-size:11px;color:var(--muted)}.field{display:grid;gap:7px;margin:12px 0}input,textarea{width:100%;padding:11px;color:var(--text);background:#0c151e;border:1px solid var(--line);border-radius:9px}textarea{min-height:170px}.item{border:1px solid var(--line);border-radius:10px;padding:13px;margin:9px 0;background:#13202c}.small{font-size:12px}.demo{border-left:3px solid var(--accent)}.node{display:inline-block;border:1px solid #4d7384;border-radius:8px;padding:9px;margin:4px;font-size:12px}.claim{border-color:#668c80}.toast{display:none;padding:10px;border:1px solid var(--line);border-radius:8px;margin:8px 0}.toast.show{display:block}.footer{font-size:11px;color:var(--muted);margin-top:30px}@media(max-width:820px){.shell{grid-template-columns:1fr}.side{border-right:0;border-bottom:1px solid var(--line);padding:12px}.brand,.sub{display:inline;margin:0 8px}.nav{display:flex;overflow:auto;margin-top:10px}.nav button{white-space:nowrap}.s8,.s6,.s4{grid-column:span 12}.main{padding:22px 14px}}
</style></head><body><div class="shell"><aside class="side"><div class="brand">PERSONA</div><div class="sub">RESEARCH WORKBENCH</div><nav class="nav" id="nav"><button class="active" data-p="dashboard">Overview</button><button data-p="new">New analysis</button><button data-p="sources">Source verification</button><button data-p="claims">Claim review</button><button data-p="graph">Evidence graph</button><button data-p="timeline">Timeline</button><button data-p="reports">Reports</button><button data-p="privacy">Privacy & settings</button></nav></aside><main class="main"><div class="eyebrow">Evidence workspace · v0.2.0</div><h1 id="title">Research overview</h1><div class="lead" id="lead">Organize documents, examine claims and separate evidence from interpretation.</div><div class="toast" id="toast"></div>
<section class="section active" id="dashboard"><div class="grid"><div class="card s8"><div class="tag">Start here</div><h2>From material to reviewable evidence.</h2><p class="muted">Paste text, submit a public URL or upload a document. Or explore a synthetic case without sharing data.</p><button class="primary" onclick="go('new')">Start analysis</button></div><div class="card s4"><div class="tag">Processing</div><h2>Deterministic mode</h2><p class="small">No external LLM, API key or registration required.</p></div><div class="card s12"><div class="between"><h2>Demonstration cases</h2><span class="pill">SYNTHETIC DATA</span></div><div class="grid" id="cases">Loading…</div></div></div></section>
<section class="section" id="new"><div class="card"><h2>Submit material</h2><div class="row"><button class="primary" id="btext" onclick="mode('text')">Paste text</button><button id="burl" onclick="mode('url')">Public URL</button><button id="bfile" onclick="mode('file')">Upload file</button></div><div id="textmode"><div class="field"><label>Title</label><input id="docTitle" value="Pasted text"></div><div class="field"><label>Text</label><textarea id="txt" placeholder="Paste source text…"></textarea></div></div><div id="urlmode" style="display:none"><div class="field"><label>Public URL</label><input id="url" placeholder="https://example.org/report"></div><p class="small">Private IPs and redirects are blocked. Public HTML/text only.</p></div><div id="filemode" style="display:none"><div class="field"><label>Allowed file</label><input id="file" type="file" accept=".txt,.md,.csv,.json,.html,.htm,.pdf,.docx"></div></div><div class="field"><label><input type="checkbox" id="consent" style="width:auto"> I have the right to submit this material and consent to processing.</label></div><button class="primary" id="submit" onclick="submitData()">Analyze</button><p class="small">Limit 5 MB per upload. User analyses are temporary and may be lost when the free service restarts.</p></div></section>
<section class="section" id="sources"><div class="card"><h2>Source verification</h2><p class="small">Reachability is not proof of credibility or accuracy.</p><div id="sources">Select a demonstration or submit material.</div></div></section><section class="section" id="claims"><div class="card"><h2>Claim review</h2><p class="small">Extracted sentences are candidate claims, not confirmed facts.</p><div id="claims">No analysis selected.</div></div></section><section class="section" id="graph"><div class="card"><h2>Evidence graph</h2><div id="graph">No graph yet.</div></div></section><section class="section" id="timeline"><div class="card"><h2>Timeline</h2><p class="small">Extracted dates are mentions, not independently verified events.</p><div id="timeline">No timeline yet.</div></div></section><section class="section" id="reports"><div class="card"><div class="between"><h2>Reports</h2><button onclick="loadReports()">Refresh</button></div><div id="reportslist">No reports.</div></div></section><section class="section" id="privacy"><div class="grid"><div class="card s6"><h2>Privacy controls</h2><p>Guest access; no account, browsing history or AI key. Original uploads are parsed in memory. Analysis records stay in temporary server memory.</p><button class="primary" onclick="clearSession()">Delete guest session data</button></div><div class="card s6"><h2>Limits</h2><p>Free hosting can restart or sleep, clearing temporary analyses. Heuristic extraction needs human verification. Do not submit highly sensitive or confidential data.</p></div><div class="card s12"><h2>Permitted use</h2><p>Digital-footprint review is limited to your own accounts or explicitly authorized public profiles. No arbitrary-person dossiers, private-address discovery, tracking, face recognition or location identification.</p></div></div></section>
<div class="footer">PERSONA · Synthetic training cases · Evidence organization, not an automated truth engine.</div></main></div><script>
let cur=null, kind='text';const titles={dashboard:['Research overview','Organize documents, examine claims and separate evidence from interpretation.'],new:['New analysis','Submit material with explicit consent.'],sources:['Source verification','Inspect source metadata, provenance and limitations.'],claims:['Claim review','Review candidate claims and their supporting fragments.'],graph:['Evidence graph','Inspect source-to-claim relationships.'],timeline:['Timeline','Review extracted and synthetic dates.'],reports:['Reports','Open or export analyses in this temporary session.'],privacy:['Privacy & settings','Understand retention and remove session data.']};
function esc(v){return String(v==null?'':v).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
function say(s){let e=document.getElementById('toast');e.textContent=s;e.className='toast show';setTimeout(function(){e.className='toast'},5500)}
function go(p){document.querySelectorAll('.section').forEach(function(e){e.classList.toggle('active',e.id===p)});document.querySelectorAll('.nav button').forEach(function(e){e.classList.toggle('active',e.dataset.p===p)});document.getElementById('title').textContent=titles[p][0];document.getElementById('lead').textContent=titles[p][1];if(p==='reports')loadReports();if(p==='sources')renderSources();if(p==='claims')renderClaims();if(p==='graph')renderGraph();if(p==='timeline')renderTimeline()}
document.getElementById('nav').addEventListener('click',function(e){let b=e.target.closest('button[data-p]');if(b)go(b.dataset.p)});
async function api(path,opt){let r=await fetch(path,Object.assign({credentials:'same-origin'},opt||{}));let t=await r.text(),d;try{d=JSON.parse(t)}catch(_){d=t}if(!r.ok)throw Error(d.detail||('HTTP '+r.status));return d}
function mode(k){kind=k;['text','url','file'].forEach(function(x){document.getElementById(x+'mode').style.display=x===k?'block':'none';document.getElementById('b'+x).className=x===k?'primary':''})}
async function init(){try{let a=await api('/api/cases');document.getElementById('cases').innerHTML=a.map(function(c){return '<div class="card s4 demo"><div class="tag">Synthetic case</div><h3>'+esc(c.title)+'</h3><p class="small">'+esc(c.summary)+'</p><button onclick="openDemo(\''+c.id+'\')">Explore case →</button></div>'}).join('')}catch(e){say(e.message)}}
async function openDemo(id){try{cur=await api('/api/cases/'+id);renderAll();go('sources');say('Synthetic demonstration opened.')}catch(e){say(e.message)}}
async function submitData(){if(!document.getElementById('consent').checked){say('Consent is required.');return}let b=document.getElementById('submit');b.disabled=true;try{let d;if(kind==='text'){let text=document.getElementById('txt').value;if(!text.trim())throw Error('Paste text first.');d=await api('/api/analyze/text',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:titleFree(text),title:document.getElementById('docTitle').value,consent:true})})}else if(kind==='url'){let url=document.getElementById('url').value;if(!url.trim())throw Error('Enter a URL.');d=await api('/api/analyze/url',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:url,consent:true})})}else{let f=document.getElementById('file').files[0];if(!f)throw Error('Choose a file.');let fd=new FormData();fd.append('file',f);fd.append('consent','true');d=await api('/api/analyze/upload',{method:'POST',body:fd})}cur=d;renderAll();go('claims');say('Analysis ready. Candidate claims remain unverified.')}catch(e){say(e.message)}finally{b.disabled=false}}
function titleFree(t){return t}
function renderAll(){renderSources();renderClaims();renderGraph();renderTimeline()}
function renderSources(){let e=document.getElementById('sources');if(!cur){e.textContent='No source selected.';return}e.innerHTML=(cur.documents||[]).map(function(d){return '<div class="item"><div class="between"><b>'+esc(d.title)+'</b><span class="pill">'+esc(d.id)+'</span></div><p class="small">'+esc(d.source)+' · '+esc(d.date||d.language||'')+'</p><p>'+esc(d.text||d.excerpt||'')+'</p>'+(d.duplicate_of?'<p style="color:var(--warn)">Exact duplicate of '+esc(d.duplicate_of)+'</p>':'')+(d.sha256?'<p class="small">SHA-256: '+esc(d.sha256)+'</p>':'')+'</div>'}).join('')}
function renderClaims(){let e=document.getElementById('claims');if(!cur){e.textContent='No analysis selected.';return}e.innerHTML=(cur.claims||[]).map(function(c){return '<div class="item"><div class="between"><b>'+esc(c.id)+'</b><span class="pill">'+esc(c.status)+'</span></div><p>'+esc(c.text)+'</p><p class="small">Basis: '+esc(c.basis)+'<br>'+esc(c.note)+'</p></div>'}).join('')||'No candidate claims.'}
function renderGraph(){let e=document.getElementById('graph');if(!cur){e.textContent='No graph.';return}let ns=(cur.documents||[]).map(function(d){return '<span class="node">'+esc(d.id)+' · '+esc(d.title)+'</span>'}).concat((cur.claims||[]).map(function(c){return '<span class="node claim">'+esc(c.id)+' · '+esc(c.status)+'</span>'})).join('');let es=(cur.edges||[]).map(function(x){return '<div class="small">'+esc(x.from)+' → '+esc(x.to)+' ['+esc(x.type)+']</div>'}).join('');e.innerHTML=ns+'<hr>'+es}
function renderTimeline(){let e=document.getElementById('timeline');if(!cur){e.textContent='No timeline.';return}e.innerHTML=(cur.timeline||[]).slice().sort(function(a,b){return a.date.localeCompare(b.date)}).map(function(x){return '<div class="item"><b>'+esc(x.date)+'</b><p>'+esc(x.event)+'</p><span class="small">Source: '+esc(x.source)+'</span></div>'}).join('')||'No date mentions.'}
async function loadReports(){try{let rows=await api('/api/analysis');document.getElementById('reportslist').innerHTML=rows.map(function(r){return '<div class="item"><b>'+esc(r.title)+'</b><p class="small">'+esc(r.created)+'</p><div class="row"><button onclick="openRecord(\''+r.id+'\')">Open</button><button onclick="pdf(\''+r.id+'\')">PDF</button><button onclick="delRecord(\''+r.id+'\')">Delete</button></div></div>'}).join('')||'No reports in this guest session.'}catch(e){say(e.message)}}
async function openRecord(id){try{cur=await api('/api/analysis/'+id);renderAll();go('claims')}catch(e){say(e.message)}}
function pdf(id){location.href='/api/analysis/'+id+'/report.pdf'}
async function delRecord(id){try{await api('/api/analysis/'+id,{method:'DELETE'});loadReports();say('Analysis deleted.')}catch(e){say(e.message)}}
async function clearSession(){if(!confirm('Delete all analysis data in this guest session?'))return;try{await api('/api/session',{method:'DELETE'});cur=null;renderAll();loadReports();say('Guest session deleted.')}catch(e){say(e.message)}}
init();
</script></body></html>"""
