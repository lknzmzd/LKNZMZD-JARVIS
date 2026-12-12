"""Mocked browser contract and layout test; no credentials or provider requests."""
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
html=(root/'templates/dashboard.html').read_text().replace('<link rel="stylesheet" href="{{ url_for(\'static\', filename=\'dashboard.css\') }}">','<style>'+ (root/'static/dashboard.css').read_text()+'</style>').replace('<script src="{{ url_for(\'static\', filename=\'dashboard.js\') }}"></script>','')
mock=r'''<script>
Object.defineProperty(window,'localStorage',{value:{getItem:k=>k==='jarvisOperatorSession'?JSON.stringify({name:'Alex',role:'owner',token:'demo'}):null,setItem(){},removeItem(){}}});
window.WebSocket=class {static OPEN=1;constructor(){this.readyState=1;}};
let threads=[{id:'main',title:'Main conversation'},{id:'abc',title:'Robotics'}],facts=[{id:2,kind:'location',text:'screwdriver → last reported location → drawer <img src=x onerror=alert(1)>',updated:1700000000}];
window.fetch=async(path,opts={})=>{let data={};let method=opts.method||'GET';if(path==='/api/auth/session')data={session:{name:'Alex',role:'owner',token:'demo'}};else if(path==='/api/personal/conversations')data={items:threads};else if(path==='/api/personal/conversations/abc'&&method==='PATCH'){threads[1].title=JSON.parse(opts.body).title;data={conversation:threads[1]};}else if(path==='/api/personal/conversations/abc'&&method==='DELETE'){threads=threads.slice(0,1);data={conversation:{id:'abc',deleted:true}};}else if(path.endsWith('/turns'))data={items:[]};else if(path.startsWith('/api/personal/facts?'))data={items:facts};else if(path==='/api/personal/facts/2'&&method==='GET')data={fact:{current:facts[0].text,revisions:[{value:'on the table',valid_from:1699990000,valid_to:1700000000}]}};else if(path==='/api/personal/facts/2'&&method==='DELETE'){facts=[];data={deleted:true};}return new Response(JSON.stringify({ok:true,...data}),{headers:{'Content-Type':'application/json'}});};
</script>'''
html=html.replace('</body>',mock+'<script>'+ (root/'static/dashboard.js').read_text()+'</script></body>')
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1366,'height':768});errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content(html);page.wait_for_selector('[data-thread="abc"]')
    page.locator('[data-thread="abc"]').click();page.wait_for_function("!document.querySelector('#rename-thread').disabled")
    page.once('dialog',lambda d:d.accept('New title'));page.locator('#rename-thread').click();page.wait_for_function("document.querySelector('[data-thread=abc]').textContent==='New title'")
    page.once('dialog',lambda d:d.accept());page.locator('#delete-thread').click();page.wait_for_function("!document.querySelector('[data-thread=abc]')")
    page.locator('[data-page="memory"]').click();page.wait_for_selector('#personal-facts-list .memory-item')
    assert page.locator('#personal-facts-list img').count()==0
    page.locator('#personal-facts-list').get_by_role('button',name='History').click();page.wait_for_function("document.querySelector('#personal-fact-detail').textContent.includes('on the table')")
    page.once('dialog',lambda d:d.accept());page.locator('#personal-facts-list').get_by_role('button',name='Forget').click();page.wait_for_function("document.querySelector('#personal-facts-list').textContent.includes('No matching personal facts')")
    assert page.locator('#personal-fact-detail').inner_text()==''
    assert not errors,errors
    print('Cognitive dashboard: rename, delete, history, forget, safe rendering passed; no browser errors.')
    browser.close()
