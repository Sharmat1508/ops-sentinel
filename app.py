"""Local-only HTTP host. Run: python app.py"""
import json, os, threading, secrets, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit
from pathlib import Path
from sentinel.agent import analyze
ROOT=Path(__file__).resolve().parent
RUNS={}; LOCK=threading.Lock(); TOKEN=secrets.token_urlsafe(24)
class Handler(BaseHTTPRequestHandler):
    def reply(self,status,body,mime='application/json; charset=utf-8'):
        if isinstance(body,dict): body=json.dumps(body).encode()
        self.send_response(status); self.send_header('Content-Type',mime); self.send_header('Content-Length',str(len(body))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=='/api/config': return self.reply(200,{'token':TOKEN,'claude':bool(os.environ.get('ANTHROPIC_API_KEY') and os.environ.get('CLAUDE_MODEL')),'bedrock':bool(os.environ.get('BEDROCK_MODEL_ID'))})
        files={'/':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css'),'/app.js':('app.js','text/javascript'),'/sample.js':('sample.js','text/javascript')}
        if path not in files: return self.reply(404,{'error':'Not found'})
        file,mime=files[path]; self.reply(200,(ROOT/'web'/file).read_bytes(),mime)
    def do_POST(self):
        # Local demo: origin token and JSON only, no CORS. Not an authentication system.
        if self.headers.get('X-Sentinel-Token')!=TOKEN or self.headers.get('Content-Type','').split(';')[0]!='application/json': return self.reply(403,{'error':'Invalid local request'})
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=4096: raise ValueError('Invalid request size')
            body=json.loads(self.rfile.read(n)); path=urlsplit(self.path).path
            if not isinstance(body,dict): raise ValueError('Expected JSON object')
            if path=='/api/analyze':
                region=body.get('region','All'); mode=body.get('mode','offline')
                if mode!='offline' and body.get('consent') is not True: raise ValueError('Confirm external model use')
                result=analyze(region,mode)
                with LOCK:
                    if len(RUNS)>=100: RUNS.pop(next(iter(RUNS)))
                    RUNS[result['id']]=result
                return self.reply(200,result)
            if path=='/api/review':
                decision=body.get('decision'); rid=body.get('id')
                if decision not in ('approved','rejected') or not isinstance(rid,str): raise ValueError('Invalid review')
                with LOCK:
                    result=RUNS.get(rid)
                    if not result: return self.reply(404,{'error':'Run not found; run analysis again'})
                    if result['status']!='pending_review': return self.reply(409,{'error':'Already reviewed'})
                    result['status']=decision; result['reviewed_at']=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())
                    result['reviewer']='local demo operator (not authenticated)'
                    return self.reply(200,result)
            return self.reply(404,{'error':'Not found'})
        except (ValueError,TypeError) as e: self.reply(400,{'error':str(e)})
        except Exception as e: self.reply(502,{'error':f'Analysis failed ({type(e).__name__}). Check local configuration; no fallback was used.'})
if __name__=='__main__':
    port=int(os.environ.get('PORT','8765')); print(f'OpsSentinel → http://127.0.0.1:{port}',flush=True); ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
