from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
html=(root/'templates/dashboard.html').read_text();html=html.replace('<link rel="stylesheet" href="{{ url_for(\'static\', filename=\'dashboard.css\') }}">','<style>'+ (root/'static/dashboard.css').read_text()+'</style>').replace('<script src="{{ url_for(\'static\', filename=\'dashboard.js\') }}"></script>','')
mock=r'''<script>
Object.defineProperty(window,'localStorage',{value:{getItem:k=>k==='jarvisOperatorSession'?JSON.stringify({name:'Alex',role:'owner',token:'demo'}):null,setItem(){},removeItem(){}}});
window.WebSocket=class {static OPEN=1;constructor(){this.readyState=1;}};
window.fetch=async (path,options)=>{let data={};if(path==='/api/auth/session')data={session:{name:'Alex',role:'owner',token:'demo'}};else if(path==='/api/personal/conversations')data={items:[{id:'main',title:'Main conversation'},{id:'abc',title:'Robotics'}]};else if(path.includes('/turns'))data={items:[{question:'Explain recursion',answer:'**Answer**\n```python\ndef factorial(n):\n    return n\n```\n<img src=x onerror=alert(1)>',provider:'nvidia'}]};else if(path==='/api/command')data={result:'[Nemotron 3 Ultra] **Done**\n```python\nprint(123)\n```',route:'brain_question'};else if(path==='/api/chat/stream')return new Response('data: '+JSON.stringify({type:'delta',text:'Live'})+'\n\ndata: '+JSON.stringify({type:'done',text:'[Nemotron 3 Ultra] Live answer'})+'\n\n');return new Response(JSON.stringify({ok:true,...data}),{headers:{'Content-Type':'application/json'}});};
</script>'''
html=html.replace('</body>',mock+'<script>'+ (root/'static/dashboard.js').read_text()+'</script></body>')
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1366,'height':768});errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
    page.set_content(html);page.wait_for_selector('.code-message',timeout=4000)
    assert page.locator('.message-body img').count()==0
    assert '    return n' in page.locator('.code-message pre').inner_text()
    for w,h in [(1600,900),(1366,768),(1024,600),(390,844)]:
        page.set_viewport_size({'width':w,'height':h});page.wait_for_timeout(80)
        stats=page.evaluate('''() => ({w:innerWidth,h:innerHeight,sw:document.documentElement.scrollWidth,sh:document.documentElement.scrollHeight,composer:document.querySelector('#command-form').getBoundingClientRect().bottom, terminal:document.querySelector('#terminal').clientHeight})''')
        print(w,h,stats)
        assert stats['sw']<=w and stats['sh']<=h and stats['composer']<=h and stats['terminal']>40
    page.set_viewport_size({'width':1366,'height':768})
    page.locator('[data-thread="abc"]').click();page.wait_for_selector('.code-message',timeout=4000)
    page.locator('#command-input').fill('Test auto');page.locator('#command-input').press('Enter');page.wait_for_function("document.querySelector('#terminal').innerText.includes('Done')",timeout=4000)
    page.locator('#chat-mode').select_option('chat');page.locator('#command-input').fill('Test streaming');page.locator('#command-input').press('Enter');page.wait_for_function("document.querySelector('#terminal').innerText.includes('Live answer')",timeout=4000)
    page.locator('[data-page="operations"]').click();page.wait_for_selector('#page-operations.active',timeout=4000)
    page.locator('[data-page="dashboard"]').click();page.wait_for_selector('#page-dashboard.active',timeout=4000)
    print('Browser errors:',errors);assert not errors
    browser.close()
