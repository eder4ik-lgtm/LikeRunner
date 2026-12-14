"""Read-only Ashqua watcher. No navigation through profile buttons."""
import re
import time
from urllib.parse import urlsplit, parse_qs

CHAT='https://t.me/ashqua'
SCAN=r"""()=>{
 const visible=e=>e&&e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'&&!e.closest('[aria-hidden=true]');
 const all=(e,s)=>[...e.querySelectorAll(s)].filter(visible);
 const chat=all(document,'#column-center .chat').at(-1)||document.querySelector('#column-center')||document.querySelector('#MiddleColumn');
 if(!chat)return null;
 const title=chat.querySelector('.chat-info .peer-title,.topbar .peer-title,.chat-title .peer-title,.chat-info .title,.MiddleHeader .title,.MiddleHeader .fullName,.ChatInfo .title');
 if(!title||!/^ashqua(?:\s+[^\p{L}\d]+)?$/iu.test(title.innerText.trim()))return null;
 const messages=all(chat,'.bubbles .bubble[data-mid],.Message[data-message-id],.Message[id^="message-"]').filter(e=>!e.matches('.is-date,.is-service,.is-ad,.is-sponsored,.is-sponsored-message,.is-service-message')).slice(-80);
 const rows=[];
 const popups=all(document,'[role=dialog],.popup-container,.Modal.open').filter(x=>!x.contains(chat)&&!chat.contains(x)&&/ashqua/i.test(x.innerText));
 if(messages.length)messages.push(...popups);
 const clean=s=>(s||'').normalize('NFKC').replace(/[\u200B-\u200F\uFE0F\uFEFF]/g,'').trim();
 for(const m of messages){
   const popup=popups.includes(m);
   const id=(popup?'1':m.dataset.mid||m.dataset.messageId||m.id||'').replace(/^message-/,'');
   if(!/^[1-9]\d*$/.test(id))continue;
   const text=clean(m.innerText).replace(/^ashqua\s+/iu,'').replace(/^[^\p{L}\d]+/u,'');
   const header=/^(?:(?:у вас|это)\s+)?#?м[эе]тч(?=[!\s.,:❤️]|$)|^(?:(?:it['’]s|you have)\s+(?:a\s+)?)?#?match(?=[!\s.,:]|$)/iu;
   const buttons=all(m,'a,button,[role=button],.reply-markup-button,.Button,[data-url],.reply-markup-row > div,[class*="rich-button"],[class*="RichButton"],span').filter(b=>!b.closest('.reply,.ReplyMessage,.reactions,.quoted-message'));
   const labels=b=>clean(b.innerText||b.getAttribute('aria-label')||b.title).replace(/^[^\p{L}\d]+|[^\p{L}\d]+$/gu,'');
   const tg=buttons.filter(b=>/^(телеграм|telegram)$/iu.test(labels(b)));
   const match=!m.matches('.own,.is-own,.is-out')&&header.test(text)&&(/начни общение|start chatting|посмотреть профиль|view profile/iu.test(text)||tg.length>0)&&!buttons.some(b=>/^(лайк|дизлайк|like|dislike)$/iu.test(labels(b)));
   const refs=new Set();
   if(match)for(const b of tg){
      const host=b.closest('a,button,[role=button],.reply-markup-button,.Button,[data-url]')||b;
      for(const el of [b,host,...host.querySelectorAll('a[href],[data-url]')]){
        if(!m.contains(el))continue;
        const uid=el.getAttribute('data-user-id');
        if(uid&&/^[1-9][0-9]{4,15}$/.test(uid))refs.add('tg://user?id='+uid);
        for(const attr of ['href','data-url','data-href','title','aria-label']){
           const val=el.getAttribute(attr);
           if(val&&val.length<160&&/^(https:\/\/|tg:\/\/|@)/i.test(val))refs.add(val);
        }
      }
   }
   if(popup){
      if(!match)continue;
      let h=0;
      for(const c of text)h=(Math.imul(h,31)+c.codePointAt(0))|0;
      rows.push({id:String(-1-(h>>>0)),match,refs:[...refs]});
   }else rows.push({id,match,refs:[...refs]});
 }
 return rows.length?rows:null;
}"""

def contact(refs):
    names=set()
    profiles=set()
    for ref in refs:
        try:
            u=urlsplit(ref)
            if re.fullmatch(r'tg://user\?id=[1-9][0-9]{4,15}',ref):
                if ref!='tg://user?id=7005712272':profiles.add(ref)
                continue
            if ref.startswith('@'):name=ref[1:]
            elif u.scheme=='https' and u.netloc.lower() in ('t.me','telegram.me','www.t.me') and not u.query and not u.fragment:
                name=u.path.removeprefix('/').removesuffix('/')
            elif u.scheme=='tg' and u.netloc=='resolve' and not u.path and not u.fragment and re.fullmatch(r'domain=[a-zA-Z0-9_]+',u.query):
                name=parse_qs(u.query)['domain'][0]
            else:continue
            if re.fullmatch('[A-Za-z][A-Za-z0-9_]{3,31}',name) and name.lower() not in ('ashqua','telegram','share','login','proxy','socks','joinchat','addstickers','settings','contact','confirmphone','invoice','boost','giftcode') and not name.lower().endswith('bot'):
                names.add(name.lower())
        except (ValueError,TypeError):continue
    if len(names)==1:return next(iter(names))
    if not names and len(profiles)==1:return next(iter(profiles))
    return ''

class Watcher:
    def __init__(self,app,trainer):
        self.app=app
        self.trainer=trainer
        self.owner=trainer.owner
        self.high=None
        self.seen=set()
        self.pending={}
        self.last={}
        self.sent=0
        self.status('Загружаю сообщения Ashqua…')
    def status(self,text):
        self.app.watchstatus=text
        self.app.log(text)
    def accept(self,rows,now):
        fresh={int(r['id']):r for r in rows}
        if self.high is None:
            self.high=max(fresh)
            self.last=fresh
            self.seen.update(i for i,r in fresh.items() if r['match'])
            self.status('Слежу за новыми мэтчами · старые пропущены')
            return
        for i,r in fresh.items():
            if not r['match'] or i in self.seen:continue
            if i<0 or i>self.high or (i in self.last and not self.last[i]['match'] and i>=self.high):
                self.seen.add(i)
                self.pending[i]=[now+3,0,'']
        for i,item in self.pending.items():
            if i in fresh and fresh[i]['match']:
                item[2]=contact(fresh[i]['refs']) or item[2]
        self.high=max(self.high,max(fresh))
        self.last=fresh
    def deliver(self,now):
        for i,item in list(self.pending.items()):
            if now<item[0]:continue
            if self.app.receiver is not self.trainer or self.trainer.owner!=self.owner or not self.owner:
                raise ValueError('Привязка бота изменилась. Перезапусти наблюдение.')
            name=item[2]
            text='💞 Новый мэтч в Ashqua'
            numeric=name.startswith('tg://user?')
            if numeric:
                button={'text':'Открыть профиль','url':name}
            elif name:
                text+='\n@'+name
                button={'text':'Открыть Telegram','url':'https://t.me/'+name}
            else:
                text+='\nСсылка на профиль недоступна. Открой «Телеграм» под уведомлением о мэтче.'
                button={'text':'Открыть Ashqua','url':CHAT}
            try:
                buttons=[[button]]
                if numeric:buttons.append([{'text':'Открыть Ashqua','url':CHAT}])
                try:
                    self.trainer.send(text,reply_markup={'inline_keyboard':buttons},disable_web_page_preview=True)
                except RuntimeError as err:
                    if not numeric or '400' not in str(err):raise
                    name=''
                    self.trainer.send(text+'\nОткрой «Телеграм» под уведомлением о мэтче.',reply_markup={'inline_keyboard':[buttons[1]]})
            except Exception:
                item[1]+=1
                item[0]=now+min(300,10*2**min(5,item[1]-1))
                if item[1]==1:self.status('Бот не доставил уведомление · повторю автоматически')
                return
            del self.pending[i]
            self.sent+=1
            self.app.matchcount=self.sent
            self.status('Уведомление отправлено · '+('с профилем' if name else 'со ссылкой на Ashqua'))
            return

def run(p,app,stop):
    url='https://web.telegram.org/k/#@ashqua'
    w=Watcher(app,app.receiver)
    failures=0
    ready=0
    while not stop.is_set() and not p.is_closed():
        try:
            if failures==0 and ready==0:
                p.goto(url,wait_until='domcontentloaded',timeout=30000)
            if stop.is_set():return
            if re.fullmatch(r'https://web\.telegram\.org/(?:k|a)/#(?:@ashqua|7005712272)',p.url,re.I):
                rows=p.evaluate(SCAN)
            else:rows=None
        except Exception:
            if p.is_closed():return
            rows=None
        if rows:
            if failures>=10 and w.high is not None:w.status('Связь с Ashqua восстановлена')
            failures=0
            ready+=1
            if ready>=3 or w.high is not None:w.accept(rows,time.monotonic())
        else:
            failures+=1
            if failures==10:w.status('Не вижу Ashqua. Проверь вход в Telegram и подключение к сети.')
            if failures>=60:
                failures=ready=0
        if stop.is_set():return
        w.deliver(time.monotonic())
        if stop.wait(2):return
    if not stop.is_set():w.status('Окно Telegram закрыто · наблюдение завершено')

