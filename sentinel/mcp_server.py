"""Minimal MCP stdio tool server, protocol revision 2025-06-18; no SDK dependency."""
import json, sys
from .data import REGIONS, metrics, incidents, search
VERSION='2025-06-18'
def schema(props,required): return {'type':'object','properties':props,'required':required,'additionalProperties':False}
REG={'region':{'type':'string','enum':list(REGIONS)}}
TOOLS=[{'name':'get_performance_metrics','description':'Read weighted on-time KPI and daily trend for the selected region.','inputSchema':schema(REG,['region'])},{'name':'get_incident_breakdown','description':'Read incident category counts and delay minutes for both periods.','inputSchema':schema(REG,['region'])},{'name':'search_operating_policies','description':'Retrieve synthetic policy excerpts by BM25 relevance.','inputSchema':schema({'query':{'type':'string','minLength':1,'maxLength':400},'top_k':{'type':'integer','minimum':1,'maximum':5}},['query'])}]
for t in TOOLS: t['annotations']={'readOnlyHint':True,'destructiveHint':False,'openWorldHint':False}

def dispatch(name,args):
    if not isinstance(args,dict): raise ValueError('Arguments must be an object')
    if name in ('get_performance_metrics','get_incident_breakdown'):
        if set(args)!= {'region'}: raise ValueError('Only region is accepted')
        return (metrics if name=='get_performance_metrics' else incidents)(args['region'])
    if name=='search_operating_policies':
        if 'query' not in args or set(args)-{'query','top_k'}: raise ValueError('Invalid search arguments')
        return search(args['query'],args.get('top_k',3))
    raise ValueError('Unknown tool')

def serve():
    initialized=False
    for line in sys.stdin:
        rid=None
        try:
            req=json.loads(line); rid=req.get('id'); method=req.get('method'); p=req.get('params',{})
            if method=='notifications/initialized': initialized=True; continue
            if rid is None: continue
            if method=='initialize': result={'protocolVersion':VERSION,'capabilities':{'tools':{'listChanged':False}},'serverInfo':{'name':'ops-sentinel','version':'1.0.0'}}
            elif method=='ping': result={}
            elif not initialized: raise ValueError('Initialize first')
            elif method=='tools/list': result={'tools':TOOLS}
            elif method=='tools/call':
                try: result={'content':[{'type':'text','text':json.dumps(dispatch(p.get('name'),p.get('arguments',{})))}],'isError':False}
                except (ValueError,TypeError) as e: result={'content':[{'type':'text','text':str(e)}],'isError':True}
            else:
                print(json.dumps({'jsonrpc':'2.0','id':rid,'error':{'code':-32601,'message':'Method not found'}}),flush=True); continue
            response={'jsonrpc':'2.0','id':rid,'result':result}
        except (ValueError,TypeError,AttributeError) as e: response={'jsonrpc':'2.0','id':rid,'error':{'code':-32602,'message':str(e)}}
        print(json.dumps(response),flush=True)
if __name__=='__main__': serve()
