import collections, getpass, hashlib, hmac, json, os, re, secrets, subprocess, sys
import threading, time, shutil, webbrowser
from pathlib import Path
from http.cookies import SimpleCookie
from http import HTTPStatus

ROOT=Path(__file__).resolve().parent
HOME=Path(os.environ['LOCALAPPDATA'])/'LikeRunner'
LOCAL='127.0.0.1:8765'
DEFAULT=dict(autoDecline=True,leo=True,ashqua=False,personal=False,ai=False,low=18,high=25,count=1,delay=5,chance=70,threshold=7,prefs='')
RANGES=dict(low=(18,99),high=(18,99),count=(1,100),delay=(2,600),chance=(0,100),threshold=(1,10))

def validate(d):
    if not isinstance(d,dict) or set(d)!=set(DEFAULT) or any(type(d[k])!=type(v) for k,v in DEFAULT.items()):
        raise ValueError('Неверные настройки')
    if any(not a<=d[k]<=b for k,(a,b) in RANGES.items()) or d['low']>d['high']:
        raise ValueError('Проверьте диапазоны')
    if d['ai'] and d['personal']:
        raise ValueError('Выберите одну модель')
    if not (d['leo'] or d['ashqua']):
        raise ValueError('Выберите сервис')
    if len(d['prefs'])>600 or (d['ai'] and not d['prefs'].strip()):
        raise ValueError('Укажите предпочтения для модели')
    return d

def derive(password,salt):
    return hashlib.pbkdf2_hmac('sha256',password.encode(),salt,600000)

import base64,importlib.util
import web
from urllib.parse import urlparse
def install(names,extra=()):
    if all(importlib.util.find_spec(n) for n in names):return
    cmd=[sys.executable,'-m','pip','install','--disable-pip-version-check',*names,*extra]
    if subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=1500).returncode:
        raise ValueError('Не удалось установить '+', '.join(names)+'. Проверь интернет и повтори запуск.')
    importlib.invalidate_caches()

def teach(mode,data):
    if mode=='rate' or mode=='predict':
        install(['torch','torchvision'],['--index-url','https://download.pytorch.org/whl/cpu'])
    import personal
    db=personal.Store()
    if mode=='fit':
        m=db.train()
        return f"Обучено на {m['trained']} фото · Ошибка {m['mae']:.2f} · По среднему {m['baseline']:.2f}"
    if mode=='undo':
        return 'Запись удалена, модель сброшена' if db.remove_last() else 'Нет записей'
    raw=base64.b64decode(data['image'],validate=True)
    key,x=personal.extract(raw)
    if mode=='predict':
        return f'Прогноз {personal.predict(db.load(),x):.1f}/10. В обучение не добавлено.'
    old=db.rate(key,x,data['score'])
    return ('Обновлено' if old else 'Сохранено')+f" · {data['score']}/10 · Всего фото: {db.info()['n']}"

class Panel:
    def __init__(self,home,key):
        self.home=home
        self.key=key
        self.public=''
        self.ticket=secrets.token_urlsafe(32)
        self.active=(home/'web-ready').exists()
        self.tunnel=None
        self.trainer=None
        self.receiver=None
        self.watchstatus=''
        self.matchcount=0
        self.shutdown=threading.Event()
        self.lastseen=time.monotonic()
        self.lock=threading.RLock()
        self.tokens={}
        self.fails=collections.deque()
        self.logs=collections.deque(maxlen=50)
        self.job=None
        self.mode=''
        self.file=home/'panel.json'
        self.cfg=validate(dict(DEFAULT,**json.loads(self.file.read_text('utf8')))) if self.file.exists() else DEFAULT.copy()
        self.stats=dict(like=0,skip=0)
        self.log('Панель запущена')
    def log(self,s):
        with self.lock:self.logs.append([time.strftime('%H:%M:%S'),s[:300]])
    def ready(self):
        return self.active
    def training(self):
        if not (self.home/'personal'/'samples.sqlite').exists():
            return dict(n=0,ready=False)
        try:
            from personal import Store
            return Store(self.home/'personal').info()
        except Exception:
            return dict(n=0,ready=False,error=True)
    def state(self):
        return dict(running=self.job is not None,mode=self.mode,stats=self.stats,logs=list(self.logs),
                    cfg=self.cfg,ready=self.ready(),training=self.training())
    def start(self,mode):
        if mode=='watch':
            if not self.receiver or not self.receiver.owner:raise ValueError('Привяжи личный чат через «Перейти к боту» → Start.')
            if self.job:raise ValueError('Сначала останови текущую задачу')
            self.watchstatus='Открываю Ashqua…'
            self.matchcount=0
        if self.cfg['personal'] and mode in ('preview','live'):
            meta=self.training()
            if not meta['ready']:
                raise ValueError('Оцени 20 снимков и нажми «Обучить»')
            if meta.get('dirty'):
                raise ValueError('Оценки изменились. Нажми «Обучить» перед запуском.')
        if not self.ready() and mode!='login':
            raise ValueError('Сначала войди в Telegram на ПК')
        self.background(mode)
    def background(self,mode,data=None):
        if self.job:raise ValueError('Дождись завершения текущей задачи')
        stop=threading.Event()
        self.job=stop
        self.mode=mode
        if mode in ('live','preview','login','open'):self.log('Запускаю Telegram…')
        if mode in ('preview','live'):self.stats=dict(like=0,skip=0)
        def run():
            try:
                if mode in ('rate','predict','undo','fit'):
                    self.log(teach(mode,data))
                elif mode=='share':
                    if not shutil.which('cloudflared') and not any((Path(os.getenv(k,''))/'cloudflared/cloudflared.exe').is_file() for k in ('ProgramFiles','ProgramFiles(x86)')):
                        self.log('Устанавливаю Cloudflare через WinGet…')
                        subprocess.run(['winget','install','--id','Cloudflare.cloudflared','--exact','--source','winget','--silent','--disable-interactivity'],timeout=300)
                    if not stop.is_set():
                        self.tunnel=tunnel(self)
                        if not self.tunnel:raise ValueError('Установи cloudflared и повтори запуск.')
                else:
                    if not importlib.util.find_spec('playwright'):self.log('Устанавливаю Playwright…')
                    install(['playwright'])
                    if not stop.is_set():web.execute(self,mode,stop)
            except ValueError as ex:self.log(str(ex)[:180])
            except Exception as ex:self.log('Задача прервана · '+type(ex).__name__+' · Проверь сеть, доступность Chrome или Edge и вход в Telegram.')
            finally:
                with self.lock:
                    if stop.is_set():self.log('Остановлено')
                    self.job=None
                    self.mode=''
        threading.Thread(target=run,daemon=True).start()
    def stop(self):
        if self.job:self.job.set()
    def unshare(self):
        if self.tunnel:
            self.tunnel.terminate()
            self.tunnel=None
        self.public=''
        self.tokens={k:v for k,v in self.tokens.items() if v[1]==LOCAL}
    def api(self,e,data,headers,host):
        now=time.monotonic()
        local=host==LOCAL
        name='lr' if local else '__Host-lr'
        path=e['PATH_INFO']
        if e.get('HTTP_ORIGIN')!=('http://' if local else 'https://')+host:
            return 403,{}
        if not isinstance(data,dict):
            return 400,{}
        self.tokens={k:v for k,v in self.tokens.items() if v[0]>now}
        cookies=SimpleCookie(e.get('HTTP_COOKIE',''))
        token=cookies[name].value if name in cookies else ''
        flags='; HttpOnly; SameSite=Strict; Path=/'+('' if local else '; Secure')
        if path=='/login':
            while self.fails and self.fails[0]<now-60:
                self.fails.popleft()
            if len(self.fails)>=5:
                return 429,{'error':'Повторите вход через минуту'}
            password=data.get('password')
            if local and self.ticket and data.get('ticket')==self.ticket:
                self.ticket=None
            elif type(password)!=str or len(password)>128 or not hmac.compare_digest(derive(password,self.key[:16]),self.key[16:]):
                self.fails.append(now)
                return 401,{'error':'Неверный пароль'}
            self.tokens.pop(token,None)
            token=secrets.token_urlsafe(32)
            self.tokens[token]=(now+28800,host)
            headers.append(('Set-Cookie',name+'='+token+flags))
            return 200,self.state()
        if self.tokens.get(token,(0,''))[1]!=host:
            return 401,{}
        self.lastseen=now
        if path in ('/connect','/open','/share','/unshare','/quit','/watch') and not local:return 403,{}
        if path=='/trainer':
            if not local:return 403,{}
            if self.trainer and self.trainer.is_alive():raise ValueError('Бот уже запущен')
            key=data.get('key','').strip()
            if not re.fullmatch(r'[0-9]+:[\w-]{25,}',key):raise ValueError('Проверь токен BotFather')
            self.botlink=''
            self.botstatus='Подключаю бота Telegram…'
            def runtrainer():
                try:
                    import trainer
                    trainer.main(key,self)
                    self.botstatus='Бот отключён. Проверь журнал.'
                except Exception as ex:
                    self.botstatus='Проверь токен BotFather.' if '401' in str(ex) or '404' in str(ex) else 'Ошибка подключения · '+type(ex).__name__+'. Проверь интернет и установку PyTorch.'
                    self.log(self.botstatus)
                finally:
                    self.receiver=None
                    self.botlink=''
            self.trainer=threading.Thread(target=runtrainer,daemon=True)
            self.trainer.start()
        if path=='/logout':
            del self.tokens[token]
            headers.append(('Set-Cookie',name+'=; Max-Age=0'+flags))
            return 200,{}
        if path=='/quit':
            self.shutdown.set()
        elif path=='/watch':
            self.start('watch')
        elif path=='/connect':
            self.start('login')
        elif path=='/open':
            if self.job:raise ValueError('Уже запущено')
            self.cfg=validate(data.get('cfg'))
            self.start('open')
        elif path=='/share':
            if self.job or self.tunnel:raise ValueError('Сначала останови текущую задачу')
            password=data.get('password','')
            if type(password)!=str or not 12<=len(password)<=128:raise ValueError('Нужен пароль от 12 до 128 символов')
            salt=secrets.token_bytes(16)
            self.key=salt+derive(password,salt)
            self.background('share')
        elif path=='/unshare':
            self.unshare()
        elif path in ('/rate','/fit','/predict','/undo'):
            self.background(path[1:],data)
        elif path=='/stop':
            self.stop()
        elif path in ('/save','/preview','/live'):
            if self.job:
                return 409,{'error':'Уже идёт обработка'}
            if path=='/live' and data.get('confirm') is not True:
                return 400,{}
            cfg=validate(data.get('cfg'))
            tmp=self.file.with_suffix('.tmp')
            tmp.write_text(json.dumps(cfg),'utf8')
            tmp.replace(self.file)
            self.cfg=cfg
            if path!='/save':
                self.start(path[1:])
        elif path not in ('/state','/trainer'):
            return 404,{}
        return 200,self.state()
    def __call__(self,e,respond):
        headers=[('Cache-Control','no-store'),('Referrer-Policy','no-referrer'),
            ('X-Content-Type-Options','nosniff'),('X-Frame-Options','DENY'),
            ('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self'")]
        host=e.get('HTTP_HOST','')
        code,body,kind=403,{},'application/json'
        files={'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}
        try:
            if host and host in (LOCAL,self.public):
                if e['REQUEST_METHOD']=='GET' and e['PATH_INFO'] in files:
                    f,kind=files[e['PATH_INFO']]
                    code,body=200,(ROOT/f).read_bytes()
                elif e['REQUEST_METHOD']=='POST' and e.get('CONTENT_TYPE')=='application/json':
                    n=int(e.get('CONTENT_LENGTH') or 0)
                    if 0<n<=(3000000 if e["PATH_INFO"] in ("/rate","/predict") else 8192):
                        data=json.loads(e['wsgi.input'].read(n))
                        with self.lock:
                            code,body=self.api(e,data,headers,host)
                            if code==200 and host==LOCAL and 'cfg' in body:
                                body.update(local=True,link=('https://'+self.public if self.public else ''),sharing=self.tunnel is not None,botlink=getattr(self,'botlink',''),botstatus=getattr(self,'botstatus',''),paired=bool(self.receiver and self.receiver.owner),watchstatus=self.watchstatus,matchcount=self.matchcount)
        except (ValueError,TypeError) as ex:
            code,body=400,{'error':str(ex)[:100]}
        except Exception:
            code,body=500,{'error':'Ошибка приложения на ПК'}
        if not isinstance(body,bytes):
            body=json.dumps(body).encode()
        respond(str(code)+' '+HTTPStatus(code).phrase,headers+[('Content-Type',kind+'; charset=utf-8'),('Content-Length',str(len(body)))])
        return [body]

def tunnel(app):
    exe=shutil.which('cloudflared') or next((str(p) for p in
        [Path(os.environ.get(k,''))/'cloudflared/cloudflared.exe' for k in ('ProgramFiles','ProgramFiles(x86)')] if p.is_file()),None)
    if not exe:
        print('Не найден cloudflared. Откройте public.cmd')
        return
    proc=subprocess.Popen([exe,'tunnel','--url','http://'+LOCAL],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                        text=True,encoding='utf8',errors='replace')
    def watch():
        for line in proc.stdout:
            m=re.search(r'https://([a-z0-9-]+\.trycloudflare\.com)\b',line)
            if m:
                if app.tunnel is proc or proc.poll() is None:app.public=m[1]
                print('Адрес для телефона: https://'+app.public,flush=True)
        if app.tunnel is proc:app.public='';app.tunnel=None
        print('Туннель закрыт. Локальная панель остаётся доступна.')
    threading.Thread(target=watch,daemon=True).start()
    return proc


def main():
    from waitress import create_server
    HOME.mkdir(parents=True,exist_ok=True)
    app=Panel(HOME,secrets.token_bytes(48))
    server=create_server(app,host='127.0.0.1',port=8765,max_request_body_size=3100000,channel_timeout=60)
    threading.Thread(target=server.run,daemon=True).start()
    def launch():
        address='http://'+LOCAL+'/#'+app.ticket
        for base,rel in [('ProgramFiles(x86)','Microsoft/Edge/Application/msedge.exe'),('ProgramFiles','Google/Chrome/Application/chrome.exe'),('LOCALAPPDATA','Google/Chrome/Application/chrome.exe')]:
            exe=Path(os.environ.get(base,''))/rel
            if exe.is_file():
                subprocess.Popen([str(exe),'--app='+address,'--window-size=1180,890'])
                break
        else:webbrowser.open(address)
    reopen=HOME/'show7'
    reopen.unlink(missing_ok=True)
    launch()
    while not app.shutdown.wait(1):
        if reopen.exists():
            reopen.unlink(missing_ok=True)
            with app.lock:
                app.ticket=secrets.token_urlsafe(32)
                app.lastseen=time.monotonic()
                launch()
        if not app.job and not app.tunnel and not (app.trainer and app.trainer.is_alive()) and time.monotonic()-app.lastseen>150:break
    app.stop()
    app.unshare()
    time.sleep(.8)
    server.close()
