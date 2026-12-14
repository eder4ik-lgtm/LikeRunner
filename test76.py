import tempfile,sys,os,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
os.environ['LOCALAPPDATA']=tempfile.mkdtemp()
import watch,web,panel
from playwright.sync_api import sync_playwright
from waitress import create_server
home=web.HOME
home.mkdir()
app=panel.Panel(home,b'x'*48)
app.active=True
class Bot:
    owner=9
    fail=False
    def __init__(self):self.sent=[]
    def send(self,*a,**kw):
        if self.fail:raise RuntimeError(self.fail)
        self.sent.append((a,kw))
bot=Bot()
app.receiver=bot
def render(p,i,url,header='У ВАС #МЭТЧ!',title='ashqua',variant='K'):
    wrap='<div id="column-center"><div class="chat-info"><span class="peer-title">'+title+'</span></div><div class="bubbles"><div class="bubble" data-mid="'+str(i)+'">'
    if variant=='A':wrap='<div id="MiddleColumn"><div class="MiddleHeader"><span class="title">'+title+'</span></div><div class="Message" data-message-id="'+str(i)+'">'
    p.set_content(wrap+'<b>✅ '+header+'</b><p>Начни общение с Тест прямо сейчас</p><a href="'+url+'"><span>📱 Телеграм</span></a><button>Открыть в приложении</button><button>Посмотреть профиль</button></div></div></div>')
    return p.evaluate(watch.SCAN)
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='msedge',headless=True)
    p=b.new_page()
    w=watch.Watcher(app,bot)
    link='https://t.me/Example_Name'
    assert render(p,1,link,title='ashqua chat') is None
    w.accept(render(p,2,link),0)
    w.deliver(10)
    assert not bot.sent
    w.accept(render(p,1,link),10)
    w.accept(render(p,3,link,'ЭТО МЭТЧ!',variant='A'),11)
    w.deliver(15)
    assert len(bot.sent)==1 and '@example_name' in bot.sent[0][0][0]
    w.accept(render(p,3,link,'ЭТО МЭТЧ!',variant='A'),20)
    w.accept(render(p,4,link,'У нас совпали интересы'),22)
    w.deliver(26)
    assert len(bot.sent)==1
    w.accept(render(p,5,'https://t.me.evil.org/foo','Match!'),30)
    bot.fail='offline'
    w.deliver(35)
    bot.fail=False
    w.deliver(46)
    assert len(bot.sent)==2 and bot.sent[-1][1]['reply_markup']['inline_keyboard'][0][0]['url']==watch.CHAT
    w.accept(render(p,6,'tg://user?id=12345678'),47)
    w.deliver(52)
    assert bot.sent[-1][1]['reply_markup']['inline_keyboard'][0][0]['url']=='tg://user?id=12345678'
    p.evaluate("""()=>document.body.insertAdjacentHTML('beforeend','<section role="dialog">Ashqua<br>Мэтч!<button>Телеграм</button></section>')""")
    w.accept(p.evaluate(watch.SCAN),55)
    w.deliver(60)
    assert len(bot.sent)==4
    for value in ['https://t.me/example?start=admin','https://t.me/my_bot','tg://resolve?domain=user1&start=X','https://evil.org/','@ashqua']:
        assert not watch.contact([value])
    print('Ashqua, A/K, popup, fallback, retry, duplicate, history and link filters OK')
    server=create_server(app,host='127.0.0.1',port=0)
    panel.LOCAL='127.0.0.1:'+str(server.effective_port)
    threading.Thread(target=server.run,daemon=True).start()
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    def fake(app,mode,stop):
        assert mode=='watch'
        app.watchstatus='Мониторинг запущен'
        stop.wait(10)
    web.execute=fake
    p.goto('http://'+panel.LOCAL+'/#'+app.ticket)
    p.locator('#watch').click(timeout=5000)
    p.locator('#watchstate').filter(has_text='Мониторинг запущен').wait_for(timeout=5000)
    p.locator('#watch').click()
    p.locator('#watch').filter(has_text='Следить за мэтчами').wait_for(timeout=5000)
    assert not errors,errors
    print('Start/stop and UI OK')
    b.close()
    server.close()
