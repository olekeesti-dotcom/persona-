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

@app.post("/api/analyze/uploads")
async def analyze_uploads(request:Request,response:Response,consent:bool=Form(False),files:list[UploadFile]=File(...)):
 if not consent: raise HTTPException(400,"Explicit consent is required.")
 if not files or len(files)>20: raise HTTPException(400,"Choose between 1 and 20 documents.")
 sid=sid_for(request); rate_guard(sid); results=[]
 for file in files:
  name=(file.filename or "upload").strip(); ext=name.rsplit(".",1)[-1].lower() if "." in name else ""
  if ext not in {"txt","md","csv","json","html","htm","pdf","docx"}: raise HTTPException(415,"Allowed: TXT, MD, CSV, JSON, HTML, PDF, DOCX.")
  raw=await file.read(MAX_UPLOAD+1)
  if len(raw)>MAX_UPLOAD: raise HTTPException(413,"Each file must be 5 MB or smaller.")
  try:
   if ext in {"txt","md","csv","json"}: text=raw.decode("utf-8-sig")
   elif ext in {"html","htm"}: text=BeautifulSoup(raw.decode("utf-8","replace"),"html.parser").get_text(" ",strip=True)
   elif ext=="pdf": text="\\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(raw)).pages[:100])
   else: text="\\n".join(p.text for p in DocxDocument(io.BytesIO(raw)).paragraphs)
  except Exception: raise HTTPException(400,"Could not read one of the selected documents.")
  if not text.strip(): raise HTTPException(400,"One of the selected files contains no extractable text.")
  results.append(add_record(text,name,"User upload",sid))
 comparisons=[]
 for i,left in enumerate(results):
  for right in results[i+1:]:
   ld=left["documents"][0]; rd=right["documents"][0]
   if ld["sha256"]==rd["sha256"]:
    comparisons.append({"type":"exact_duplicate","documents":[left["title"],right["title"]],"message":"These files contain identical extracted text; count them as one text record, not independent confirmation."})
   ldates=set(ld.get("dates",[])); rdates=set(rd.get("dates",[]))
   if ldates and rdates and ldates!=rdates:
    comparisons.append({"type":"date_difference","documents":[left["title"],right["title"]],"message":"The documents mention different dates. Check whether they refer to publication, reporting or event dates."})
   for lc in left["claims"]:
    for rc in right["claims"]:
     if difflib.SequenceMatcher(None,lc["text"].lower(),rc["text"].lower()).ratio()>=.88:
      comparisons.append({"type":"similar_claim","documents":[left["title"],right["title"]],"message":"The documents contain very similar wording. This is a review lead, not proof of independent corroboration."})
 response.set_cookie(COOKIE,sid,httponly=True,secure=request.url.scheme=="https",samesite="strict",max_age=7*86400)
 return {"count":len(results),"analyses":results,"comparisons":comparisons,"message":"Documents processed and compared for identical text, similar wording and differing date mentions. Semantic contradictions still require human review."}

@app.get("/api/search")
async def public_search(q:str):
 q=q.strip()
 if len(q)<3 or len(q)>240: raise HTTPException(400,"Enter a search phrase between 3 and 240 characters.")
 # Public-web discovery only. This endpoint does not identify, locate or track private individuals.
 try:
  async with httpx.AsyncClient(timeout=12,follow_redirects=True,headers={"User-Agent":"Mozilla/5.0 PERSONA public research"}) as client:
   response=await client.get("https://www.google.com/search",params={"q":q,"num":10})
  if response.status_code>=400: raise RuntimeError("Search provider unavailable")
  soup=BeautifulSoup(response.text,"html.parser")
  results=[]
  for node in soup.select("div.MjjYud"):
   a=node.select_one("a[href^='http']")
   h=node.select_one("h3")
   if not a or not h: continue
   url=a.get("href","")
   parsed=urlparse(url)
   if parsed.scheme not in ("http","https") or not parsed.hostname: continue
   snippet=node.select_one(".VwiC3b")
   results.append({"title":h.get_text(" ",strip=True),"url":url,"snippet":snippet.get_text(" ",strip=True) if snippet else "Open the public source to review its content."})
   if len(results)>=10: break
  if not results: raise RuntimeError("No readable search results were returned.")
  return {"query":q,"provider":"Google web results","count":len(results),"results":results,
   "notice":"Search snippets are leads, not verified facts. Open and assess original sources; results may be incomplete or personalized."}
 except Exception:
  raise HTTPException(502,"Public web search is temporarily unavailable. Try again later.")
\n@app.get("/api/analysis")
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

HTML=r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PERSONA — Проверка материалов</title>
<style>
:root{--bg:#101923;--panel:#192735;--panel2:#213444;--line:#33495b;--text:#edf3f7;--muted:#a9bac7;--accent:#8bd3c7;--warn:#f0c779;--good:#93d6a8;--bad:#ee9b9b}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:16px/1.55 system-ui,-apple-system,Segoe UI,sans-serif}
.wrap{width:min(900px,100% - 28px);margin:0 auto;padding:32px 0 60px}
header{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:38px}
.brand{font-size:24px;font-weight:850;letter-spacing:.17em}
.tag{border:1px solid var(--line);border-radius:99px;padding:5px 11px;color:var(--muted);font-size:12px}
h1{font-size:clamp(30px,5vw,46px);line-height:1.08;margin:0 0 12px}
h2{font-size:22px;margin:0 0 10px}
p{margin:8px 0}
.muted{color:var(--muted)}
.lead{font-size:17px;color:var(--muted);max-width:700px;margin-bottom:26px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:22px;margin:18px 0}
textarea{width:100%;min-height:180px;resize:vertical;border:1px solid var(--line);border-radius:12px;padding:15px;background:#0c151e;color:var(--text);font:inherit;outline:none}
textarea:focus{border-color:var(--accent);box-shadow:0 0 0 2px #8bd3c722}
textarea::placeholder{color:#718696}
.controls{display:flex;flex-wrap:wrap;align-items:center;gap:12px;margin-top:14px}
button,.filelabel{font:inherit;border:1px solid var(--line);border-radius:11px;padding:12px 16px;background:var(--panel2);color:var(--text);cursor:pointer}
button.primary{background:var(--accent);border-color:var(--accent);color:#10242a;font-weight:800;min-width:190px}
button:disabled{opacity:.55;cursor:wait}
.filelabel{display:inline-flex;align-items:center;gap:8px}
input[type=file]{display:none}
.consent{display:flex;align-items:flex-start;gap:10px;color:var(--muted);font-size:13px;margin-top:16px}
.consent input{margin-top:4px;accent-color:#8bd3c7}
.notice{border-left:3px solid var(--warn);padding:10px 13px;background:#f0c77910;color:var(--muted);font-size:13px;border-radius:0 8px 8px 0;margin-top:16px}
.error{display:none;background:#512c2c;color:#ffd8d8;padding:12px 14px;border-radius:10px;margin-top:12px}
.error.show{display:block}
#result{display:none}
.summary{font-size:18px;margin:8px 0 18px}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:15px 0}
.stat{background:#101c27;border:1px solid var(--line);border-radius:12px;padding:13px}
.stat strong{display:block;font-size:25px}
.stat span{color:var(--muted);font-size:12px}
.item{background:#101c27;border:1px solid var(--line);border-radius:12px;padding:14px;margin:10px 0}
.item p{overflow-wrap:anywhere}
.pill{display:inline-block;font-size:11px;color:var(--muted);border:1px solid var(--line);border-radius:99px;padding:3px 8px}
.claimid{font-weight:800;color:var(--accent)}
.good{color:var(--good)}.warn{color:var(--warn)}
.actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:18px}
.demo{margin-top:26px}
.demo button{font-size:13px;padding:9px 11px}
hr{border:0;border-top:1px solid var(--line);margin:20px 0}
footer{font-size:12px;color:var(--muted);margin-top:32px}
.hidden{display:none!important}
@media(max-width:620px){.wrap{padding-top:20px}.panel{padding:16px}.stats{grid-template-columns:1fr 1fr}button.primary{width:100%}.controls{align-items:stretch}.filelabel{justify-content:center}}
</style>
</head>
<body>
<main class="wrap">
<header><div class="brand">PERSONA</div><div class="tag">ПРОСТОЙ РЕЖИМ</div></header>

<section>
<h1>Что нужно проверить?</h1>
<p class="lead">Напиши, что нужно найти. PERSONA выполнит поиск по открытым веб-страницам или проверит загруженные документы. Можно использовать оба способа.</p>
<div class="panel">
  <label for="material"><strong>Что нужно найти или проверить?</strong></label>
  <textarea id="material" placeholder="Например: найди все публичные упоминания организации X, сравни даты и цифры с моими документами..."></textarea>
  <div class="controls" role="group" aria-label="Режим поиска">
    <label><input type="radio" name="mode" value="web" checked> Искать в интернете</label>
    <label><input type="radio" name="mode" value="docs"> Проверить документы</label>
    <label><input type="radio" name="mode" value="all"> Интернет + документы</label>
  </div>
  <div class="controls">
    <button class="primary" id="checkBtn" type="button">НАЙТИ И ПРОВЕРИТЬ</button>
    <label class="filelabel" for="fileInput">📎 Прикрепить документы</label>
    <input id="fileInput" type="file" multiple accept=".txt,.md,.csv,.json,.html,.htm,.pdf,.docx">
    <span class="muted" id="fileName">Документы не выбраны</span>
  </div>
  <div id="webResults"></div>
  <label class="consent"><input id="consent" type="checkbox"><span>У меня есть право передать этот материал, и я согласен на его обработку.</span></label>
  <div class="notice"><strong>Важно:</strong> веб-поиск показывает публичные результаты и ссылки, но не гарантирует полноту. Не загружай секретные, оперативные или персональные данные.</div>
  <div class="error" id="error"></div>
</div>
</section>

<section id="result" class="panel">
  <div class="tag">РЕЗУЛЬТАТ ПРОВЕРКИ</div>
  <h2 id="resultTitle">Материал обработан</h2>
  <p class="summary" id="resultSummary"></p>
  <div class="stats">
    <div class="stat"><strong id="claimCount">0</strong><span>утверждений выделено</span></div>
    <div class="stat"><strong id="dateCount">0</strong><span>дат найдено</span></div>
    <div class="stat"><strong id="dupCount">0</strong><span>совпадений и повторов</span></div>
  </div>
  <h2>Что нашла система</h2>
  <div id="claimsList"></div>
  <hr>
  <h2>Даты в материале</h2>
  <div id="datesList"></div>
  <hr>
  <h2>Совпадения</h2>
  <div id="duplicatesList"></div>
  <div class="notice">Автоматически выделенный текст — это подсказки для проверки, а не доказанные факты. Сверь каждое важное утверждение с исходным документом.</div>
  <div class="actions">
    <button class="primary" id="pdfBtn" type="button">СКАЧАТЬ ОТЧЁТ PDF</button>
    <button id="againBtn" type="button">ПРОВЕРИТЬ ДРУГОЙ МАТЕРИАЛ</button>
  </div>
</section>

<section class="demo">
  <p class="muted"><strong>Хочешь сначала попробовать?</strong> Открой учебный пример — реальные документы не нужны.</p>
  <div class="controls">
    <button type="button" data-demo="harbor">Пример: документы и противоречия</button>
    <button type="button" data-demo="climate">Пример: цифры и отчётность</button>
    <button type="button" data-demo="research">Пример: первоисточник и копии</button>
  </div>
</section>
<footer>PERSONA · Учебный и исследовательский инструмент. Бесплатный сервер может перезапускаться; временные пользовательские анализы могут исчезнуть.</footer>
</main>

<script>
let current = null;
const $ = id => document.getElementById(id);
function esc(value) {
  return String(value == null ? "" : value).replace(/[&<>"']/g, ch => ({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"
  }[ch]));
}
function showError(message) {
  $("error").textContent = message;
  $("error").classList.add("show");
}
function clearError() {
  $("error").textContent = "";
  $("error").classList.remove("show");
}
async function api(path, options) {
  const response = await fetch(path, Object.assign({credentials:"same-origin"}, options || {}));
  const bodyText = await response.text();
  let data;
  try { data = JSON.parse(bodyText); } catch (_) { data = bodyText; }
  if (!response.ok) throw new Error(data && data.detail ? data.detail : "Ошибка сервера (" + response.status + ").");
  return data;
}
$("fileInput").addEventListener("change", () => {
  const files = Array.from($("fileInput").files || []);
  $("fileName").textContent = files.length ? files.length + " файл(ов): " + files.map(f=>f.name).join(", ") : "Документы не выбраны";
});
$("material").addEventListener("input", () => {
  if ($("material").value.trim()) {
    $("fileInput").value = "";
    $("fileName").textContent = "Файл не выбран";
  }
});
function render(record) {
  current = record;
  const docs = record.documents || [];
  const claims = record.claims || [];
  const dates = record.timeline || [];
  let duplicates = [];
  for (const d of docs) {
    if (d.duplicate_of) duplicates.push({title:d.title, kind:"Точное совпадение", target:d.duplicate_of});
    for (const target of (d.similar_to || [])) duplicates.push({title:d.title, kind:"Похожий текст", target});
    for (const edge of (record.edges || [])) {
      if (edge.from === d.id && edge.to && (edge.type === "duplicate" || edge.type === "similar")) {
        duplicates.push({title:d.title, kind:edge.type === "duplicate" ? "Точное совпадение" : "Похожий текст", target:edge.to});
      }
    }
  }
  $("claimCount").textContent = claims.length;
  $("dateCount").textContent = dates.length;
  $("dupCount").textContent = duplicates.length;
  $("resultTitle").textContent = record.title || "Материал обработан";
  $("resultSummary").textContent = record.report && record.report.summary
    ? record.report.summary
    : "Материал обработан. Ниже показаны утверждения и связи из учебного примера.";
  $("claimsList").innerHTML = claims.length ? claims.map(c =>
    '<div class="item"><span class="claimid">' + esc(c.id) + '</span> <span class="pill">ТРЕБУЕТ ПРОВЕРКИ</span><p>' + esc(c.text) + '</p><p class="muted">' + esc(c.note || "Проверь исходный фрагмент.") + '</p></div>'
  ).join("") : '<p class="muted">Утверждения не выделены.</p>';
  $("datesList").innerHTML = dates.length ? dates.map(d =>
    '<div class="item"><strong>' + esc(d.date) + '</strong><p>' + esc(d.event) + '</p><span class="muted">Источник: ' + esc(d.source) + '</span></div>'
  ).join("") : '<p class="muted">Даты не обнаружены.</p>';
  $("duplicatesList").innerHTML = duplicates.length ? duplicates.map(d =>
    '<div class="item"><strong>' + esc(d.kind) + '</strong><p>' + esc(d.title) + ' — связано с ' + esc(d.target) + '</p></div>'
  ).join("") : '<p class="muted">Совпадений не найдено в доступных материалах.</p>';
  $("pdfBtn").classList.toggle("hidden", !record.id);
  $("result").style.display = "block";
  $("result").scrollIntoView({behavior:"smooth",block:"start"});
}
async function analyze() {
  clearError();
  if (!$("consent").checked) {
    showError("Сначала отметь согласие на обработку материала.");
    return;
  }
  const files = Array.from($("fileInput").files || []);
  const text = $("material").value.trim();
  const mode = document.querySelector('input[name="mode"]:checked').value;
  if (!text && !files.length) { showError("Напиши поисковый запрос или прикрепи документы."); return; }
  if (mode === "docs" && !files.length) { showError("Для этого режима прикрепи документы."); return; }
  if (mode === "web" && !text) { showError("Напиши, что нужно найти в интернете."); return; }
  const button = $("checkBtn");
  button.disabled = true;
  button.textContent = "ПРОВЕРЯЮ…";
  try {
    let result;
    $("webResults").innerHTML = "";
    if (mode === "web" || mode === "all") {
      const web = await api("/api/search?q=" + encodeURIComponent(text));
      $("webResults").innerHTML = '<h2>Найдено в открытом интернете: ' + web.count + '</h2>' +
        web.results.map((item,i)=>'<div class="item"><strong>'+ (i+1) + '. ' + esc(item.title) + '</strong><p>'+esc(item.snippet)+'</p><p><a href="'+esc(item.url)+'" target="_blank" rel="noopener noreferrer">Открыть источник ↗</a></p></div>').join("") +
        '<p class="notice">'+esc(web.notice)+'</p>';
    }
    if (files.length) {
      if (files.some(file => file.size > 5 * 1024 * 1024)) throw new Error("Каждый файл должен быть не больше 5 МБ.");
      const data = new FormData();
      files.forEach(file => data.append("files", file));
      data.append("consent", "true");
      const batch = await api("/api/analyze/uploads", {method:"POST",body:data});
      $("webResults").innerHTML += '<h2>Обработано документов: '+batch.count+'</h2>' +
        batch.analyses.map((a,i)=>'<div class="item"><strong>'+esc(a.title)+'</strong><p>'+esc(a.report.summary)+'</p><p>'+a.claims.length+' утверждений; '+a.timeline.length+' дат.</p></div>').join("") +
        '<h2>Сравнение документов</h2>' +
        (batch.comparisons.length ? batch.comparisons.map(c=>'<div class="item"><strong>'+esc(c.documents.join(" ↔ "))+'</strong><p>'+esc(c.message)+'</p></div>').join("") : '<p class="muted">Автоматических совпадений или различий дат не найдено. Это не доказывает, что документы согласуются.</p>');
    } else if (mode === "docs") {
      throw new Error("Прикрепи хотя бы один документ.");
    }
    if (mode === "all" && !files.length) throw new Error("Для совместной проверки прикрепи документы.");
    if (mode === "docs" && files.length) $("webResults").innerHTML = '<p class="notice">Документы обработаны по отдельности. Сравнение между файлами и сводные выводы пока требуют следующего этапа разработки.</p>' + $("webResults").innerHTML;
    $("result").style.display = "block";
    $("result").scrollIntoView({behavior:"smooth",block:"start"});
  } catch (error) {
    showError(error.message || "Не удалось обработать материал. Попробуй ещё раз.");
  } finally {
    button.disabled = false;
    button.textContent = "НАЙТИ И ПРОВЕРИТЬ";
  }
}
$("checkBtn").addEventListener("click", analyze);
$("pdfBtn").addEventListener("click", () => {
  if (current && current.id) window.location.href = "/api/analysis/" + encodeURIComponent(current.id) + "/report.pdf";
});
$("againBtn").addEventListener("click", () => {
  current = null;
  $("result").style.display = "none";
  $("material").value = "";
  $("fileInput").value = "";
  $("fileName").textContent = "Файл не выбран";
  $("consent").checked = false;
  clearError();
  window.scrollTo({top:0,behavior:"smooth"});
});
document.querySelectorAll("[data-demo]").forEach(button => {
  button.addEventListener("click", async () => {
    clearError();
    button.disabled = true;
    try {
      const example = await api("/api/cases/" + button.dataset.demo);
      render(example);
    } catch (error) {
      showError(error.message || "Не удалось открыть пример.");
    } finally {
      button.disabled = false;
    }
  });
});
</script>
</body>
</html>"""
