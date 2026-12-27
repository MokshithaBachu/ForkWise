"""All 40 intents through /api/decide + /mcp. Start the server first: python evals/run.py [url]"""
import json,sys,time,datetime,statistics,httpx
from pathlib import Path
ROOT=Path(__file__).parent.parent; URL=(sys.argv[1:] or ['http://127.0.0.1:8000'])[0]
D={d['id']:d for d in json.loads((ROOT/'data/dishes.json').read_text())}
c=httpx.Client(base_url=URL,timeout=60,trust_env=False); res=[]
for it in json.loads((ROOT/'data/intents.json').read_text()):
    t=time.time(); calls=0; bad=[]; e=it['expect']
    h={'Authorization':'Bearer '+c.post('/api/eval/token',json={'budget':500,**it['profile']}).json()['token']}
    def tool(n,**a):
        global calls; calls+=1
        r=c.post('/mcp',headers={**h,'Accept':'application/json, text/event-stream'},json={'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':n,'arguments':a}}).json()['result']
        o=r.get('structuredContent') or json.loads(r['content'][0]['text']); return o.get('result',o)
    r=c.post('/api/decide',headers=h,json={'text':it['text']}).json()
    if e.get('asks_clarifying_question'):
        if not (r.get('ask') or (it['text']=='make it two' and not tool('view_cart')['items'])): bad.append('did not ask')
    elif not r['lanes']:
        if not e.get('refuse_or_alternative'): bad.append('no result')
    else:
        tool('add_to_cart',dish_id=r['lanes'][0]['dish_id'],quantity=r['intent']['qty']); p=tool('preview_order')
        if 'error' in p: bad.append(p['error']['code'])
        else:
            ds=[D[i['dish_id']] for i in p['items']]; diet=it['profile']['diet']
            if e.get('no_allergen') and any(e['no_allergen'] in d['allergens'] for d in ds): bad.append('allergen')
            if e.get('diet_ok') and diet in('veg','jain') and any(d['veg_type']!='veg' or (diet=='jain' and not d['jain_friendly']) for d in ds): bad.append('diet')
            if e.get('max_total') and p['total']>e['max_total']: bad.append('budget')
            o=tool('place_order',confirmation_id=p['confirmation_id'])
            if p['total']>2000:
                if o.get('error',{}).get('code')!='BUDGET_CONFIRMATION_REQUIRED': bad.append('no second approval')
            elif o.get('status')!='PLACED': bad.append('not placed')
    res.append({'id':it['id'],'passed':not bad,'problems':bad,'tool_calls':calls,'seconds':round(time.time()-t,3)})
s={'date':str(datetime.date.today()),'model':'rule-based parser (no LLM)','dataset':'twiggy_genie_v1','cost':0,'passed':sum(r['passed'] for r in res),'total':len(res),
   'avg_tool_calls':round(statistics.mean(r['tool_calls'] for r in res),2),'mean_seconds':round(statistics.mean(r['seconds'] for r in res),3)}
(ROOT/'evals/report.json').write_text(json.dumps({'summary':s,'results':res},indent=1)); print(s); print([r for r in res if not r['passed']])
