"""Explicit loopback-only Ollama chat. No cloud fallback or tools."""
import os
import re
from time import monotonic
import httpx
from personal_intelligence import record_usage


def local_chat(prompt):
    model = os.getenv('JARVIS_OLLAMA_MODEL','').strip()
    if not model or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:/-]{0,100}',model) or 'cloud' in model.lower():
        return 'Local chat is not configured. Install local Ollama, download a local model and set JARVIS_OLLAMA_MODEL in .env. Cloud models are not accepted.'
    if not prompt or len(prompt)>8000:
        return 'Use local chat: followed by a question (up to 8000 characters).'
    started=monotonic(); outcome='failed'; ti=to=None
    try:
        with httpx.Client(base_url='http://127.0.0.1:11434',timeout=httpx.Timeout(90,connect=3),trust_env=False,follow_redirects=False) as client:
            tags=client.get('/api/tags'); tags.raise_for_status()
            installed=[m for m in tags.json().get('models',[]) if (m.get('name')==model or m.get('model')==model or (':' not in model and m.get('name')==model+':latest')) and not m.get('remote_model') and not m.get('remote_host')]
            if not installed:
                return 'Configured local model is not listed as installed. No cloud request was attempted.'
            res=client.post('/api/chat',json={'model':model,'stream':False,'messages':[{'role':'system','content':'Answer concisely. No tools or actions are available.'},{'role':'user','content':prompt}],'options':{'num_predict':768,'num_ctx':4096}})
            res.raise_for_status(); result=res.json()
            answer=result.get('message',{}).get('content','')
            if not result.get('done') or not isinstance(answer,str) or not answer.strip() or result.get('done_reason')=='length':
                raise ValueError('Incomplete response')
            ti=result.get('prompt_eval_count'); to=result.get('eval_count'); outcome='success'
            return f'[Local Ollama: {model}] {answer.strip()}'
    except (httpx.HTTPError,ValueError,TypeError,AttributeError) as exc:
        outcome=type(exc).__name__
        return f'Local chat unavailable ({outcome}). No cloud fallback was attempted.'
    finally:
        record_usage('ollama',model,'local_text',outcome,monotonic()-started,ti,to)
