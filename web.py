import os,time,threading,hashlib,random,subprocess,sys,shutil
from pathlib import Path
BASE='https://web.telegram.org/k/'
ASH_A='https://web.telegram.org/a/#7005712272'
BOTS={'leo':'leomatchbot','ashqua':'ashqua'}
HOME=Path(os.environ['LOCALAPPDATA'])/'LikeRunner'
# Read only the active conversation and actual bot keyboard, never message links.
INSPECT=r"""({bot,action,key})=>{
const vis=e=>e&&e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden';
const all=(e,s)=>[...e.querySelectorAll(s)].filter(vis);
const txt=e=>{let t=e.cloneNode(true);t.querySelectorAll('.time,.reply-markup,.reactions,.reply,.views').forEach(n=>n.remove());t.querySelectorAll('img[alt],custom-emoji-element[alt]').forEach(n=>n.replaceWith(n.getAttribute('alt')));t.querySelectorAll('br').forEach(n=>n.replaceWith('\n'));return t.textContent.replace(/\uFE0F/g,'').trim()};
const A=!!document.querySelector('#MiddleColumn')&&!document.querySelector('#column-center');
let chat=A?document.querySelector('#MiddleColumn'):all(document,'#column-center .chat').at(-1)||document.querySelector('#column-center');
if(!chat)return {error:'Нужен вход в Telegram'};
const title=chat.querySelector('.MiddleHeader .title,.MiddleHeader .fullName,.ChatInfo .title,.chat-info .peer-title,.topbar .peer-title,.chat-title .peer-title,.chat-info .title');
if(!title||!(bot==='leo'?/дайвинчик|^leo\b/i:/^ashqua(?:\s|$)/i).test(title.innerText.trim()))return {error:'Не подтверждён заголовок бота'};
let last=all(chat,A?'.Message[data-message-id],.Message[id^="message-"]':'.bubbles .bubble[data-mid]').filter(x=>!x.matches('.is-date,.is-service,.is-sponsored,.is-ad,.is-service-message,.is-sponsored-message,.is-scheduled')).at(-1);
if(!last||last.matches('.is-out,.own,.is-own'))return {error:'Нет новой анкеты'};
const area=chat.querySelector('.bubbles .scrollable-y,.bubbles .scrollable');
if(area&&area.scrollHeight-area.scrollTop-area.clientHeight>120)return {error:'Прокрути чат к последней анкете'};
const body=last.querySelector('.message,.text-content')||last;
const text=txt(body);
const visibleText=(last.innerText||'').replace(/[\u200B-\u200F\uFEFF\uFE0F]/g,'').trim();
const inline=all(last,'.reply-markup-button,.reply-markup button,.reply-markup .btn,.reply-markup-row > a,.reply-markup-row > div,.reply-markup [role="button"],.inline-keyboard button');
const keyboard=all(chat,'.reply-keyboard-button,.reply-keyboard button,.reply-keyboard .btn,.reply-keyboard-row > div,.reply-keyboard .keyboard-button,.reply-keyboard [role="button"]');
const known='button,[role="button"],.Button,.reply-markup-button,.inline-button,.keyboard-button,.bot-keyboard-button,[class*="rich-button"],[class*="RichButton"],[class*="markup-button"],[class*="MarkupButton"]';
const pair=/^(?:лайк|дизлайк|дислайк|like|dislike|листать ленту)$/iu;
const words=v=>v.replace(/[^\p{L}\p{N}]+/gu,' ').trim();
const blocked='[disabled],[aria-disabled="true"],a[href]:not([href=""]):not([href="#"]),.reply,.reactions,.quoted-message,.ReplyMessage';
// Only consider the foreground dialog or the latest incoming bot message.
const normalize=v=>v.normalize('NFKC').replace(/[\u200B-\u200F\uFEFF\uFE0F]/g,'').toLowerCase().replace(/ё/g,'е').replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu,'').replace(/[,!\s]+/g,' ').trim();
const dialogs=all(document,'[role="dialog"],[role="alertdialog"],dialog[open],[aria-modal="true"],.popup-container,.popup.active,.Modal.open,.modal-dialog,.popup:not(.hide)').filter(e=>!e.contains(chat)&&!e.closest('[aria-hidden=true]')&&e.getBoundingClientRect().width>0);
const foreground=dialogs.filter(e=>!dialogs.some(x=>x!==e&&e.contains(x)));
const pause=reason=>({manual:true,error:reason});
if(foreground.length>1)return pause('Несколько окон. Закрой их вручную.');
const modal=foreground[0];
const target=modal||last;
const context=normalize(target.innerText||'');
const reject=new Set(['нет спасибо','спасибо нет','нет не хочу','не хочу','не сейчас','не интересно','неинтересно','мне неинтересно','возможно позже','может позже','в другой раз','позже','отказаться','продолжить бесплатно','продолжить без подписки','без подписки','нет','закрыть','отмена','no thanks','no thank you','not now','maybe later','decline','dismiss','close']);
const back=new Set(['листать ленту','вернуться в ленту','продолжить просмотр анкет','продолжить листать','продолжить листать ленту','смотреть анкеты','листать дальше','вернуться к просмотру анкет','продолжить смотреть анкеты']);
const offer=/подписк|подпиш|предлагаю тебе сделку|предложени|премиум|premium|скидк|акци[яию]|купить|пробный период|пробную версию|продвинуть анкету|буст анкет|реклам|уведомлени|суперлайк|дополнительные лайки|бонус|подарок|попробуй|subscribe|special offer|free trial/iu.test(context);
const sensitive=/капч|captcha|провер.{0,8}(возраст|личност|человек)|не робот|верифик|подтвер[дт]|парол|код входа|удалить|удаление|заблокир|пожаловаться|правила сервиса|условия использован|персональн|геолокац|разрешить доступ|отменить подписку|отписаться|отписки|оплатить|платеж|confirm|delete|password|verification/iu.test(context);
const elements=all(target,known+',a,.popup-button,[onclick],[tabindex],.reply-markup-row > div,.btn,.ButtonBase,[style*="cursor"]');
if(!modal&&bot==='leo')elements.push(...keyboard);
if(bot==='ashqua'){
 for(const el of all(target,'div,span,b,strong')){
  if(getComputedStyle(el).cursor!=='pointer'||el.closest(known))continue;
  const caption=normalize(el.innerText||'');
  if(['лента','пропустить','листать ленту'].includes(caption))elements.push(el);
 }
}
const controls=[...new Set(elements)].filter(e=>!e.closest('.reply,.reactions,.quoted-message,.ReplyMessage,[aria-hidden=true],.is-sponsored,.is-ad'));
const list=controls.map(e=>({e,v:normalize(e.innerText||e.getAttribute('aria-label')||e.title||'')})).filter(o=>o.v&&!controls.some(c=>c!==o.e&&o.e.contains(c)&&normalize(c.innerText||c.title||'')===o.v));
const hasCard=!modal&&(list.some(x=>/^(лайк|дизлайк|дислайк|like|dislike)$/iu.test(x.v))||/[,|•]\s*\d\d(?=\s|$|,)/u.test(visibleText)&&all(last,'img,canvas,video').some(x=>x.getBoundingClientRect().width>90));
const ashMenu=bot==='ashqua'&&!modal&&/главное меню|выбирай куда пойдём|выбирай куда пойдем/u.test(context);
const sale=bot==='ashqua'&&!hasCard&&(/плюс позволит|купить плюс|скидка \d+% на первую покупку|ставка \d+|сделай ставку|награда улучшена|стрик начался/u.test(context)||offer);
if(ashMenu)back.add('лента');
if(sale)reject.add('пропустить');
const negatives=list.filter(x=>reject.has(x.v));
const returns=list.filter(x=>back.has(x.v));
if(modal||(!hasCard&&(returns.length||negatives.length||offer||sale||ashMenu))){
 if(sensitive||target.querySelector('input,textarea,iframe,[contenteditable=true]'))return pause('Окно требует ручной проверки.');
 const specific=negatives.filter(x=>!['нет','закрыть','отмена','close','dismiss'].includes(x.v));
 const directFeed=returns.filter(x=>x.v==='листать ленту');
 const choices=directFeed.length?directFeed:specific.length?specific:returns.length?returns:negatives;
 if(choices.length!==1)return pause('Нет однозначной кнопки отказа или возврата.');
 const {e,v}=choices[0];
 const refusal=reject.has(v);
 if(refusal&&!offer&&!sale)return pause('Неизвестный запрос. Проверь его вручную.');
 if(e.closest(blocked+',form,[inert],[aria-disabled=true]')||e.querySelector('a[href]')||e.matches('[formaction],[data-url],[target]')||getComputedStyle(e).pointerEvents==='none')return pause('Кнопка отключена или ведёт по ссылке.');
 const r=e.getBoundingClientRect(),at=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
 if(!at||!e.contains(at))return pause('Кнопка перекрыта или вне экрана.');
 const id=last.dataset.mid||last.dataset.messageId||last.id;
 if(!id)return pause('Нет номера сообщения.');
 const fingerprint=JSON.stringify(['menu',bot,id,!!modal,context,list.map(x=>x.v),v]);
 if(action){
  if(action!=='next'||fingerprint!==key)return {error:'Окно изменилось',changed:true};
  e.click();return {ok:true};
 }
 return {id,key:fingerprint,next:true,refusal,label:v};
}
if(action==='next')return {error:'Предложение уже изменилось',changed:true};


const hits=new Set();
let seen=0,unsafe=0;
if(bot==='ashqua'){
 for(const node of all(last,'button,a,span,div,b,strong,[role="button"],[tabindex]')){
   const raw=(node.innerText||node.getAttribute('aria-label')||node.title||'').trim();
   if(raw.length>48||!pair.test(words(raw)))continue;
   seen++;
   if(node.closest(blocked)){unsafe++;continue}
   let control=node.closest(known);
   if(!control||!last.contains(control)||!pair.test(words(control.innerText||control.getAttribute('aria-label')||control.title||''))){
     control=node;
     while(control&&control!==last&&getComputedStyle(control).cursor!=='pointer'&&!control.hasAttribute('onclick'))control=control.parentElement;
   }
   if(!control||control===last||!last.contains(control))continue;
   if(!pair.test(words(control.innerText||control.getAttribute('aria-label')||control.title||'')))continue;
   hits.add(control);
 }
}
const els=hits.size?[...hits]:inline.length?inline:bot==='leo'?keyboard:[];

const buttons=els.filter(x=>!els.some(y=>y!==x&&x.contains(y)));
function label(x){
 if(bot==='ashqua'){
   const v=words(x.innerText||x.getAttribute('aria-label')||x.title||'');
   if(pair.test(v))return v;
 }
 let t=txt(x)||x.getAttribute('aria-label')||x.title||x.querySelector('[data-sticker-emoji]')?.getAttribute('data-sticker-emoji')||'';
 return t.replace(/[\u200B-\u200F\uFE0F\uFEFF]/g,'').replace(/\s+/g,' ').trim()
}
const labels=buttons.map(label);
const photos=all(last,'img:not(.emoji),canvas,video,img.media-photo,img.photo,.attachment img:not(.emoji),.album-item img:not(.emoji),.media-container img:not(.emoji),.media-photo canvas').filter(x=>x.getBoundingClientRect().width>90&&x.getBoundingClientRect().height>85);
let opts={like:/^(?:❤|♥|👍|[^\p{L}\p{N}]*\s*(?:лайк|like)\s*[^\p{L}\p{N}]*)$/iu,skip:/^(?:👎|💔|❌|[^\p{L}\p{N}]*\s*(?:дизлайк|дислайк|dislike|пропустить)\s*[^\p{L}\p{N}]*)$/iu};
let ix={};
for(const [k,re] of Object.entries(opts)){
const found=labels.map((v,i)=>re.test(v)?i:-1).filter(i=>i>=0);
if(found.length!==1){
 const safe=labels.slice(0,8).map(v=>/^[^\p{L}\d]*((like|dislike|telegram|report|написать|дизлайк|дислайк|лайк|лента|листать ленту|пропустить|меню|назад|начать|смотреть анкеты)[^\p{L}\d]*)?$/iu.test(v)&&v.length<28?v||'значок':'другая').join(' · ');
 return {error:buttons.length?'Не удалось однозначно определить '+({like:'лайк',skip:'пропуск',next:'вход в ленту'}[k])+'. Кнопки ('+buttons.length+') — '+safe:'Нет кнопок · Web '+(A?'A':'K')+' · фото '+photos.length+' · подписи '+seen+' · ссылки '+unsafe+' · текст пары '+(/дизлайк|dislike/iu.test(visibleText)?'есть':'нет'),noButtons:bot==='ashqua'&&!unsafe}
}
ix[k]=found[0]}
let m=text.replace(/^[^\p{L}]*онлайн\s*/iu,'').trim().match(/^[^,\n|•]{1,80}[,|•]\s*(\d{2})(?=[,\s|•–—-]|Отзывы|$)/iu);
let age=m?Number(m[1]):0;
if(bot==='ashqua'){
 const header=visibleText.split(/\n/).map(x=>x.trim()).filter(x=>x&&!/^[^\p{L}]*онлайн$/iu.test(x)).slice(0,2);
 const ages=header.map(x=>x.match(/^[^,\n|•]{1,80}[,|•]\s*(\d{2})(?=[,\s|•–—-]|Отзывы|$)/iu)).filter(Boolean);
 if(ages.length>1||ages.length&&age&&age!==Number(ages[0][1]))return {error:'Возраст неоднозначен',halt:true};
 if(ages.length)age=Number(ages[0][1]);
}
if(!opts.next&&(!photos.length||!age))return {error:'Не распознано фото или возраст'};
if(!opts.next&&age<18)return {error:'Возраст меньше 18 лет',halt:true};
const id=last.dataset.mid||last.dataset.messageId||last.id;
if(!id)return {error:'Нет номера сообщения'};
if(opts.next&&bot==='ashqua'){
 const feed=buttons[ix.next];
 if(feed.closest(blocked)||feed.querySelector('a[href]')||feed.closest('[aria-hidden="true"]'))return {error:'Переход по ссылке запрещён',halt:true};
}
if(!opts.next){
 for(const k of ['like','skip']){
   const b=buttons[ix[k]];
   if(b.closest(blocked))return {error:'Кнопка является ссылкой или отключена',halt:true};
   b.dataset.lrMark=k;
 }
}
const now=JSON.stringify([id,text,labels,title.innerText,photos.map(x=>x.currentSrc||x.src||'canvas')]);
if(action){
 if(now!==key||!Object.hasOwn(ix,action))return {error:'Карточка изменилась'};
 const b=buttons[ix[action]];
 if(b.closest('[disabled],[aria-disabled="true"],a[href]:not([href=""]):not([href="#"])'))return {error:'Внешняя ссылка заблокирована'};
 const box=b.getBoundingClientRect();
 const hit=document.elementFromPoint(box.left+box.width/2,box.top+box.height/2);
 if(!hit||!b.contains(hit))return pause('Кнопка анкеты перекрыта.');
 b.click();return {ok:true};
}
chat.querySelectorAll('[data-lr-photo]').forEach(x=>x.removeAttribute('data-lr-photo'));
photos.slice(0,2).forEach((el,i)=>el.setAttribute('data-lr-photo',i));
return {key:now,id,text,age,next:!!opts.next,photos:Math.min(photos.length,2)}
}"""

def browser(pw,hidden):
    for channel in ['msedge','chrome']:
        try:
            return pw.chromium.launch_persistent_context(str(HOME/'web7'),channel=channel,headless=hidden,
                viewport={'width':1250,'height':940},accept_downloads=False,timeout=20000)
        except Exception:continue
    raise ValueError('Закрой прежнее окно Telegram LikeRunner. Нужен Edge или Chrome.')

def inspect(p,bot,action=None,key=None):
    if not (p.url.startswith(BASE) or (bot=='ashqua' and p.url==ASH_A)):raise ValueError('Чат Telegram не подтверждён.')
    return p.evaluate(INSPECT,dict(bot=bot,action=action,key=key))

def feed(p,bot,cfg,mode,app,stop):
    name='Дайвинчик' if bot=='leo' else 'Ashqua'
    prev=old=None
    menus=0
    opened=set()
    done=0
    while done<cfg['count'] and not stop.is_set():
        for step in range(25):
            if stop.wait(.7):return
            a=inspect(p,bot)
            if a.get('manual') and step<3:continue
            if a.get('manual') or (a.get('refusal') and (mode!='live' or not cfg['autoDecline'])):
                reason=a.get('error') or 'Найден отказ «'+a['label']+'». Автоотказ не активен.'
                if mode!='live':raise ValueError(reason)
                app.log(name+' · '+reason+' Пауза до 90 с. Закрой окно на ПК, затем продолжу.')
                for _ in range(90):
                    if stop.wait(1):return
                    a=inspect(p,bot)
                    if not a.get('manual') and not (a.get('refusal') and not cfg['autoDecline']) and 'key' in a:break
                    if a.get('halt'):raise ValueError(a['error'])
                else:raise ValueError('Окно не закрыто за 90 с.')
                app.log(name+' · продолжаю проверку ленты')
                old=None
            if step==8 and a.get('noButtons') and not done and not menus and p.url.startswith(BASE):
                app.log('Ashqua · пробую Telegram Web A…')
                p.goto(ASH_A,wait_until='domcontentloaded',timeout=40000)
                for _ in range(90):
                    if stop.is_set():return
                    if p.url==ASH_A and p.locator('#MiddleColumn .Message').count():break
                    if _==9:app.log('Web A · если видишь QR-код, подтверди вход на телефоне.')
                    p.wait_for_timeout(700)
                else:raise ValueError('Web A не открыл анкету. Проверь вход в Telegram Web A.')
                old=None
                continue
            if step==6 and a.get('error'):app.log(name+' · '+a['error']+' Повторяю проверку…')
            if a.get('halt'):raise ValueError(a['error'])
            if 'key' in a and a['key']!=prev and a['key']==old:break
            old=a.get('key')
        else:raise ValueError(a.get('error','Следующая анкета не появилась'))
        if a['next']:
            marker=(a['id'],a['label'])
            if marker in opened or menus>=5:raise ValueError('Переход повторяется. Проверь ленту.')
            if mode!='live' and (bot!='ashqua' or a['label'] not in ('листать ленту','лента')):raise ValueError('Найдена кнопка «'+a['label']+'». Проверка без нажатия.')
            opened.add(marker)
            menus+=1
            act='next'
        else:
            menus=0
            opened.clear()
            age=a['age']
            info=''
            if not cfg['low']<=age<=cfg['high']:like=False
            elif cfg['personal'] or cfg['ai']:
                photos=[p.locator('[data-lr-photo="%s"]'%j).screenshot(type='jpeg',quality=90,timeout=5000) for j in range(a['photos'])]
                if not photos:raise ValueError('Нет снимка')
                if cfg['personal']:
                    import personal
                    score=personal.assess(photos)
                else:
                    import vision
                    r=vision.assess(photos,cfg['prefs'],a['text'][:600])
                    score=r['score']
                    app.log('Черновик · '+r['draft'][:180])
                info=f' · {score}/10'
                like=score>=cfg['threshold']
            else:like=random.random()*100<cfg['chance']
            act='like' if like else 'skip'
            app.log(('Проверка без отправки · ' if mode!='live' else 'План · ')+name+f' · {age} лет'+info+(' · лайк' if like else ' · пропуск'))
            if mode!='live':
                p.add_style_tag(content='[data-lr-mark=like]{outline:3px solid #00bf82!important}[data-lr-mark=skip]{outline:3px solid #ff5656!important}')
                app.log(name+' · обе кнопки найдены · '+str(age)+' лет · без лайков и пропусков')
                for _ in range(12):
                    if stop.is_set():return
                    p.wait_for_timeout(300)
                return
            if stop.wait(cfg['delay']):return
        if stop.is_set():return
        if act!='next':
            fresh=inspect(p,bot)
            if fresh.get('key')!=a['key']:
                old=None
                continue
            key=hashlib.sha256((bot+':'+a['id']+':'+a['text']).encode()).hexdigest()
            folder=HOME/'attempts7'
            folder.mkdir(exist_ok=True)
            try:(folder/key).touch(exist_ok=False)
            except FileExistsError:raise ValueError('Попытка уже была. Проверь текущую анкету.')
        result=inspect(p,bot,act,a['key'])
        if not result.get('ok'):
            if act!='next' and ('error' in result or result.get('changed')):
                (folder/key).unlink(missing_ok=True)
            if result.get('manual') or result.get('changed'):
                old=None
                continue
            raise ValueError(result.get('error','Окно изменилось'))
        if act=='next':
            app.log(name+(' · предложение отклонено' if a['refusal'] else ' · возврат в ленту')+' · «'+a['label']+'»')
        if act!='next':
            app.stats[act]+=1
            done+=1
            app.log(name+f' · {done}/{cfg["count"]} · нажата кнопка '+('лайка' if act=='like' else 'пропуска'))
        prev=a['key']
        if stop.wait(1.5):return

def execute(app,mode,stop):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        app.log('Открываю окно Telegram на ПК…')
        c=browser(pw,False)
        try:
            if mode=='watch':
                import watch
                watch.run(c.pages[0] if c.pages else c.new_page(),app,stop)
                return
            if mode=='login':
                was_ready=app.ready()
                p=c.pages[0] if c.pages else c.new_page()
                p.goto(BASE,wait_until='domcontentloaded',timeout=50000)
                app.log('В Telegram на телефоне выбери Настройки → Устройства → Подключить устройство.')
                for _ in range(240):
                    if stop.is_set() or p.is_closed():return
                    if p.url.startswith(BASE) and p.locator('#column-left .chatlist:visible,#column-left .input-search:visible,#column-left .chatlist-container:visible,#column-left .chatlist-chat:visible').count():
                        p.wait_for_timeout(1700)
                        app.active=True
                        (HOME/'web-ready').touch()
                        app.log('Telegram подключён')
                        if was_ready:
                            app.log('Закрой окно Telegram, чтобы вернуться к управлению.')
                            while not stop.is_set() and not p.is_closed():p.wait_for_timeout(500)
                        return
                    p.wait_for_timeout(1000)
                raise ValueError('Время входа истекло.')
            pages=[]
            for bot,username in BOTS.items():
                if not app.cfg[bot] or stop.is_set():continue
                name='Дайвинчик' if bot=='leo' else 'Ashqua'
                app.log(name+' · загружаю чат…')
                p=c.pages[0] if not pages and c.pages else c.new_page()
                pages.append(p)
                p.goto(BASE+'#@'+username,wait_until='domcontentloaded',timeout=50000)
                if mode=='open':
                    if bot=='ashqua':
                        for _ in range(16):
                            if stop.wait(.45):return
                            card=inspect(p,bot)
                            if card.get('halt') or card.get('age') and not card.get('next'):break
                            if card.get('next') and card.get('label') in ('листать ленту','лента'):
                                if stop.wait(.4):return
                                result=inspect(p,bot,'next',card['key'])
                                if result.get('ok'):app.log('Ashqua · переход в ленту')
                                else:app.log(result['error'])
                                break
                    continue
                app.log(name+' · ищу анкету и кнопки…')
                try:feed(p,bot,app.cfg,mode,app,stop)
                except ValueError as e:
                    app.log('Остановлено · '+name+' · '+str(e))
                    return
            if mode=='open':
                app.log('Открой анкету в каждой вкладке и закрой окно Telegram. Затем нажми «Проверить».')
                while not stop.is_set():
                    active=next((x for x in pages if not x.is_closed()),None)
                    if active is None:break
                    active.wait_for_timeout(400)
                app.log('Лента закрыта. Нажми «Проверить».')
            elif mode=='live' and not stop.is_set():app.log('Готово · нажатий за запуск — '+str(sum(app.stats.values())))
        except Exception as e:
            if 'TargetClosed' in type(e).__name__ or 'has been closed' in str(e):
                app.log('Окно Telegram закрыто. Можно нажать «Проверить».')
            else:raise
        finally:
            if c.pages:c.close()
