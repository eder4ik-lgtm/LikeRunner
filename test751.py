import sys,threading, tempfile,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
os.environ['LOCALAPPDATA']=tempfile.mkdtemp()
import web,panel
from playwright.sync_api import sync_playwright
from waitress import create_server
web.HOME.mkdir()
app=panel.Panel(web.HOME,b'x'*48)
app.active=True
app.cfg=dict(panel.DEFAULT,leo=False,ashqua=True,delay=2,count=1,chance=100)
web.BASE='about:blank'
def card(buttons,age=20):
 p.set_content(f"""<div id="column-center"><div class="chat"><div class="topbar"><span class="peer-title">Ashqua</span></div>
 <div class="bubbles"><div class="bubble" data-mid="555"><div class="message">Тест, {age} — город</div><img class="media-photo" width="120" height="130"><div class="reply-markup">"""+''.join(f'<button onclick="document.title=this.textContent">{v}</button>' for v in buttons)+'</div></div></div></div></div>')
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='msedge',headless=True)
 p=b.new_page()
 for variant in ['A','K']:
    head='<div id="MiddleColumn"><div class="MiddleHeader"><span class="title">ashqua</span></div><div class="Message" data-message-id="23">' if variant=='A' else '<div id="column-center"><div class="chat-info"><div class="peer-title">ashqua</div></div><div class="bubbles"><div class="bubble" data-mid="33">'
    body='<canvas width="310" height="250"></canvas><div>🟢 Онлайн</div><div>🍒 Тест, 19 Отзывы</div><div>17,9 км от тебя</div><div>66 69 14 96</div><button>Написать</button><button>Телеграм</button><button>Репорт</button>'
    row='<div style="cursor:pointer" onclick="document.title=123"><span>💜 Лайк</span></div><div role="button"><span>🍏 Дизлайк</span></div>'
    p.set_content(head+body+row)
    a=web.inspect(p,'ashqua')
    assert a.get('age')==19,a
    assert web.inspect(p,'ashqua','like',a['key']).get('ok') and p.title()=='123'
    p.set_content(head+body+'<a href="https://example.org">Лайк</a><button>Дизлайк</button>')
    assert 'error' in web.inspect(p,'ashqua')
    p.set_content(head+body)
    assert web.inspect(p,'ashqua')['noButtons']
    print(variant,'OK')


 menu=head+'<div>🔥 Стрик начался! Сделай ещё 20 свайпов</div>'
 first='<div style="cursor:pointer" onclick="document.title=123"><span>🗃️ Листать&nbsp;ленту</span></div>'
 second='<button onclick="document.title=999">👀 Листать в приложении</button>'
 for buttons in [first+second,second+first]:
    p.set_content(menu+buttons)
    a=web.inspect(p,'ashqua')
    assert a.get('next'),a
    assert web.inspect(p,'ashqua','next',a['key']).get('ok') and p.title()=='123'
 for buttons in [second,first+first,'<a href="https://example.org">Листать ленту</a>', '<button disabled>Листать ленту</button>']:
    p.set_content(menu+buttons)
    assert 'error' in web.inspect(p,'ashqua')
 p.set_content(menu+first+second)
 p.evaluate("""html=>{document.querySelector('[onclick]').onclick=()=>{document.title='feed';document.body.innerHTML=html}}""",head+body+row)
 web.feed(p,'ashqua',app.cfg,'preview',app,threading.Event())
 assert p.title()=='feed' and sum(app.stats.values())==0 and 'обе кнопки найдены' in app.logs[-1][1],list(app.logs)
 print('menu to preview OK')
 for bot,title in [('ashqua','ashqua'),('leo','Дайвинчик')]:
    base=head.replace('ashqua',title)
    offer='<b>Попробуй Premium со скидкой</b><button onclick="document.title=999">Купить</button>'
    no='<button onclick="document.title=456">🙅 Нет, спасибо</button>'
    for wrap in [lambda x:x,lambda x:'<section role="dialog">'+x+'</section>']:
        p.set_content(base+wrap(offer+no))
        a=web.inspect(p,bot)
        assert a.get('refusal'),a
        assert web.inspect(p,bot,'next',a['key']).get('ok') and p.title()=='456'
        for bad in [offer+no+no,offer+'<a href="https://example.org"><button>Позже</button></a>',offer+'<button disabled>Нет</button>','Удалить анкету?'+no,'Подтвердите оплату Premium'+no,'Проверка возраста'+no,offer+'<button>Купить позже</button>','Новости<button>Нет</button>']:
            p.set_content(base+wrap(bad))
            assert not web.inspect(p,bot).get('next'),bad
    print(bot,'offer checks OK')
 p.set_content(head+body+row)
 underlying=web.inspect(p,'ashqua')
 p.evaluate("""x=>document.body.insertAdjacentHTML('beforeend','<section role="dialog">'+x+'</section>')""",offer+no)
 assert not web.inspect(p,'ashqua','like',underlying['key']).get('ok')
 a=web.inspect(p,'ashqua')
 p.evaluate("()=>document.querySelector('section button:last-child').textContent='Купить'")
 assert not web.inspect(p,'ashqua','next',a['key']).get('ok')
 p.set_content(head+offer+no)
 try:web.feed(p,'ashqua',app.cfg,'preview',app,threading.Event())
 except ValueError as ex:assert 'отказ' in str(ex)
 else:raise AssertionError()
 assert p.title()!='456'
 p.evaluate("""html=>{document.querySelector('button:last-child').onclick=()=>{document.body.innerHTML=html; document.title='declined'}}""",head.replace('33','789')+body+row)
 web.feed(p,'ashqua',app.cfg,'live',app,threading.Event())
 assert p.title()=='123' and app.stats=={'like':1,'skip':0},list(app.logs)
 print('offer then card OK')


 app.stats=dict(like=0,skip=0)
 p.set_content(head.replace('33','790')+body+row)
 p.evaluate("""x=>document.body.insertAdjacentHTML('beforeend','<section role="dialog">'+x+'</section>')""",offer+no)
 class Manual:
    def is_set(self):return False
    def wait(self,n):
        if n==1:
            assert p.title()!='456'
            p.evaluate("()=>document.querySelector('section').remove()")
        return False
 web.feed(p,'ashqua',dict(app.cfg,autoDecline=False),'live',app,Manual())
 assert app.stats['like']==1 and p.title()=='123' and any('Пауза' in msg for _,msg in app.logs)
 app.stats=dict(like=0,skip=0)
 print('manual resume OK')

 plus='<video width="310" height="250"></video><div>Плюс позволит тебе сразу смотреть входящие лайки и ставить больше лайков самому</div><div>Скидка 30% на первую покупку</div><button onclick="document.title=999">Купить Плюс</button>'
 skip='<button onclick="document.title=456">Пропустить</button>'
 for case in (plus+skip,skip+plus,'<b>Ставка 500</b><button>Сделать ставку</button>'+skip):
    p.set_content(head+case)
    a=web.inspect(p,'ashqua')
    assert a.get('refusal') and a['label']=='пропустить',a
    assert web.inspect(p,'ashqua','next',a['key']).get('ok') and p.title()=='456'
 p.set_content(head+'<div>Главное меню</div><button>Открыть приложение</button><button>Настройки</button><button>🖥 Лента</button><button>Лайки (11)</button><button>Мэтчи</button><button>Стрик</button><button>Магазин</button>')
 a=web.inspect(p,'ashqua')
 assert a.get('next') and not a['refusal'] and a['label']=='лента',a
 for case in (body+'<button>Вернуться к анкете</button>',body+row+skip,plus,plus+skip+skip,skip,'<button>Лента</button>'):
    p.set_content(head+case)
    assert not web.inspect(p,'ashqua').get('next'),case
 p.set_content(head.replace('33','810')+plus+skip)
 p.evaluate("""html=>{document.querySelector('button:last-child').onclick=()=>{document.body.innerHTML=html; document.title='declined'}}""",head.replace('33','811')+body+row)
 web.feed(p,'ashqua',app.cfg,'live',app,Manual())
 assert p.title()=='123' and app.stats=={'like':1,'skip':0} and any('пропустить' in msg for _,msg in app.logs)
 app.stats=dict(like=0,skip=0)
 print('Ashqua menu, Plus and skip OK')
 for pair in [['Like','Dislike'],['❤️ LIKE','👎 Dislike'],['Лайк','Дизлайк'],['❤','👎']]:
    card(['Написать','Telegram','Report']+pair)
    a=web.inspect(p,'ashqua')
    assert a.get('age')==20,a
    for act,label in zip(['like','skip'],pair):
        assert web.inspect(p,'ashqua',act,a['key']).get('ok')
        assert p.title()==label
 card(['Like','Like','Dislike'])
 assert 'error' in web.inspect(p,'ashqua')
 card(['Like','Dislike'],17)
 assert web.inspect(p,'ashqua').get('halt')
 card(['Написать','Telegram','Report','Like','Dislike'])
 web.feed(p,'ashqua',app.cfg,'preview',app,threading.Event())
 assert not p.title() and app.stats['like']==0
 web.feed(p,'ashqua',app.cfg,'live',app,threading.Event())
 assert p.title()=='Like' and app.stats['like']==1
 print('fixture OK')
 server=create_server(app,host='127.0.0.1',port=0)
 panel.LOCAL='127.0.0.1:'+str(server.effective_port)
 threading.Thread(target=server.run,daemon=True).start()
 def simulate(app,mode,stop):app.log('Остановлено · тест')
 web.execute=simulate
 p.on('pageerror',lambda e: print(e))
 p.goto('http://'+panel.LOCAL+'/#'+app.ticket)
 p.locator('#run').wait_for(timeout=4000)
 p.on('dialog',lambda d:d.accept())
 p.locator('#run').click(timeout=3000)
 p.locator('#progress').filter(has_text='Остановлено · тест').wait_for(timeout=4500)
 print('panel OK')
 b.close()
 server.close()




