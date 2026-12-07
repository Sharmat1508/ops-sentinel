"""Bounded local subprocess client; JSON-RPC messages over stdio."""
import json, subprocess, sys, queue, threading, os, time
from .data import ROOT
from .mcp_server import VERSION
class MCPClient:
    def __enter__(self):
        # No model API credentials are needed by the read-only tool process.
        env={k:v for k,v in os.environ.items() if k in ('PATH','SYSTEMROOT','WINDIR','TEMP','TMP','LANG','LC_ALL','HOME','USERPROFILE')}
        env['PYTHONIOENCODING']='utf-8'
        self.p=subprocess.Popen([sys.executable,'-m','sentinel.mcp_server'],cwd=ROOT,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf-8',bufsize=1)
        self.q=queue.Queue(); self.n=0; self.audit=[]
        def reader():
            for line in self.p.stdout: self.q.put(line)
            self.q.put(None)
        threading.Thread(target=reader,daemon=True).start()
        try:
            info=self.request('initialize',{'protocolVersion':VERSION,'capabilities':{},'clientInfo':{'name':'sentinel-host','version':'1.0.0'}})
            if info['protocolVersion']!=VERSION: raise RuntimeError('Unsupported MCP revision')
            self.send({'jsonrpc':'2.0','method':'notifications/initialized'})
            self.tools=self.request('tools/list',{})['tools']; return self
        except Exception: self.__exit__(); raise
    def send(self,obj): self.p.stdin.write(json.dumps(obj)+'\n'); self.p.stdin.flush()
    def request(self,method,params):
        self.n+=1; self.send({'jsonrpc':'2.0','id':self.n,'method':method,'params':params})
        try: line=self.q.get(timeout=8)
        except queue.Empty: raise RuntimeError('MCP request timed out') from None
        if line is None: raise RuntimeError('MCP server closed')
        msg=json.loads(line)
        if msg.get('id')!=self.n or 'error' in msg: raise RuntimeError('MCP response error')
        return msg['result']
    def call(self,name,args):
        if name not in {t['name'] for t in self.tools}: raise ValueError('Tool not allowed')
        start=time.monotonic(); status='error'
        try:
            result=self.request('tools/call',{'name':name,'arguments':args})
            if result.get('isError'): raise ValueError(result['content'][0]['text'])
            value=json.loads(result['content'][0]['text']); status='ok'; return value
        finally: self.audit.append({'tool':name,'arguments':args,'status':status,'ms':round((time.monotonic()-start)*1000,1)})
    def __exit__(self,*_):
        self.p.stdin.close()
        try: self.p.wait(timeout=2)
        except subprocess.TimeoutExpired: self.p.kill(); self.p.wait()
        self.p.stdout.close()
