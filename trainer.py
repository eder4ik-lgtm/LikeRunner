import getpass, http.client, json, os, re, secrets, time
from pathlib import Path
from collections import OrderedDict
from personal import Store, HOME, extract, predict, MIN

class Telegram:
    def __init__(self,token):
        if not re.fullmatch(r'[0-9]+:[\w-]{25,}',token):
            raise ValueError('Проверь формат токена BotFather.')
        self.token=token
    def request(self,method,**payload):
        c=http.client.HTTPSConnection('api.telegram.org',timeout=50)
        try:
            c.request('POST','/bot'+self.token+'/'+method,json.dumps(payload).encode(),
                      {'Content-Type':'application/json'})
            response=c.getresponse()
            body=json.loads(response.read(4000000))
            if not body.get('ok'):
                raise RuntimeError('Telegram '+str(response.status)+' '+method)
            return body['result']
        finally:
            c.close()
    def photo(self,file_id):
        f=self.request('getFile',file_id=file_id)
        if f.get('file_size',0)>12000000:
            raise ValueError('Фото больше 12 МБ.')
        c=http.client.HTTPSConnection('api.telegram.org',timeout=35)
        try:
            c.request('GET','/file/bot'+self.token+'/'+f['file_path'])
            r=c.getresponse()
            if r.status!=200:
                raise RuntimeError('Сбой загрузки фотографии')
            return r.read(12000001)
        finally:
            c.close()

HELP=('Присылай по одному фото взрослого человека, которое можно использовать для обучения. '
      'Под фото нажми оценку от 1 до 10. Пока бот работает, можно изменить её повторным нажатием. '
      'Чтобы только проверить прогноз, отправь фото с подписью /test.\n\n'
      '/stats — статистика\n/train — обучить заново\n/undo — удалить последнюю оценённую запись и сбросить модель\n/help — помощь')

def summary(s):
    out=f"Фото с оценками: {s['n']}. Средняя: {s['avg']:.2f}."
    if not s['ready']:
        return out+f"\nДля первого /train нужно {MIN} разных фото и разные баллы."
    out+=f"\nМодель от {s['date']}, примеров: {s['trained']}.\nПроверка на {s['holdout']} фото. Средняя абсолютная ошибка: {s['mae']:.2f} балла. Прогноз по среднему: {s['baseline']:.2f}."
    out+='\nМеньшая ошибка лучше. На малой выборке результат нестабилен.'
    if s['mae']>=s['baseline']:
        out+='\nПока модель не лучше среднего. Добавь примеры до использования.'
    if s.get('dirty'):
        out+='\nЕсть изменения. Нажми /train.'
    return out

class Trainer:
    def __init__(self,tg,store,botid,embed=extract):
        self.tg=tg
        self.store=store
        self.embed=embed
        self.ownerfile=store.db.parent/('owner-'+str(botid)+'.txt')
        self.owner=int(self.ownerfile.read_text()) if self.ownerfile.exists() else None
        self.pin=secrets.token_urlsafe(16)
        self.pending=OrderedDict()
    def send(self,text,**kw):
        return self.tg.request('sendMessage',chat_id=self.owner,text=text,**kw)
    def handle(self,update):
        q=update.get('callback_query')
        m=q.get('message',{}) if q else update.get('message',{})
        uid=(q or m).get('from',{}).get('id')
        if not uid or m.get('chat',{}).get('type')!='private' or m['chat']['id']!=uid:
            return
        text=m.get('text','').strip()
        if self.owner is None:
            if q:return
            if text!='/start '+self.pin:
                if text.split(' ')[0] in ('/start','/help'):
                    return self.tg.request('sendMessage',chat_id=uid,text='Чат пока не привязан. На ПК открой LikeRunner → Бот Telegram → Перейти к боту и нажми Start. Если снова видишь это сообщение, нажми «Скопировать команду привязки» на ПК и отправь её сюда. Не пересылай команду другим людям.')
                return
            with self.ownerfile.open('x') as f:
                f.write(str(uid))
            self.owner=uid
            self.pin=None
            return self.send('Чат привязан. Для уведомлений нажми «Следить за мэтчами» в LikeRunner на ПК.\n\n'+HELP)
        if uid!=self.owner:
            return
        if q:
            code=q.get('data','')
            k,_,val=code.partition(':')
            message='Кнопка устарела. Пришли фото заново.'
            if k in self.pending and val in map(str,range(1,11)):
                key,vec=self.pending[k]
                prev=self.store.rate(key,vec,int(val))
                n=self.store.info()['n']
                message=f'Оценка {val}/10 · Всего {n} фото'
                if prev is not None:
                    message+=f' · Было {prev}'
                try:
                    self.tg.request('answerCallbackQuery',callback_query_id=q['id'],text=message)
                except RuntimeError:
                    pass
                self.tg.request('editMessageText',chat_id=uid,message_id=m['message_id'],
                    text=message+' · Можно исправить',reply_markup=self.keyboard(k))
                if n==MIN and prev is None:
                    self.send('Доступно первое обучение. Нажми /train.')
                return
            return self.tg.request('answerCallbackQuery',callback_query_id=q['id'],text=message)
        if m.get('photo'):
            if not self.pending:self.send('Обрабатываю фото. При первом запуске загрузятся веса модели, это может занять несколько минут.')
            key,vec=self.embed(self.tg.photo(m['photo'][-1]['file_id']))
            if m.get('caption','').strip().lower()=='/test':
                score=predict(self.store.load(),vec)
                return self.send(f'Прогноз {score:.1f}/10. В обучение не добавлено.',reply_parameters={'message_id':m['message_id']})
            k=secrets.token_hex(8)
            self.pending[k]=(key,vec)
            if len(self.pending)>100:
                self.pending.popitem(last=False)
            return self.send('Насколько тебе нравится фото? 1 — совсем нет, 10 — очень.',
                    reply_parameters={'message_id':m['message_id']},reply_markup=self.keyboard(k))
        if text=='/stats':
            return self.send(summary(self.store.info()))
        if text=='/train':
            self.store.train()
            return self.send('Обучение завершено.\n'+summary(self.store.info()))
        if text=='/undo':
            self.pending.clear()
            return self.send('Последняя запись удалена. Модель сброшена. Нужен /train.' if self.store.remove_last() else 'Нет записей.')
        return self.send(HELP)
    @staticmethod
    def keyboard(k):
        return {'inline_keyboard':[[dict(text=str(i),callback_data=k+':'+str(i)) for i in range(a,a+5)] for a in (1,6)]}

def main(token,app):
    tg=Telegram(token)
    me=tg.request('getMe')
    if tg.request('getWebhookInfo').get('url'):
        app.log('Создай отдельного бота без webhook.')
        return
    def embed(raw):
        from panel import install
        install(['torch','torchvision'],['--index-url','https://download.pytorch.org/whl/cpu'])
        return extract(raw)
    trainer=Trainer(tg,Store(),me['id'],embed)
    app.receiver=trainer
    app.botlink='https://t.me/'+me['username']+('' if trainer.owner else '?start='+trainer.pin)
    app.botstatus='Чат привязан. Отправь фото или /stats.' if trainer.owner else 'Ожидаю привязки. Нажми «Перейти к боту», затем Start.'
    app.log(app.botstatus)
    file=HOME/('offset-'+str(me['id'])+'.txt')
    offset=int(file.read_text()) if file.exists() else 0
    failed=False
    while not app.shutdown.is_set():
        try:
            updates=tg.request('getUpdates',offset=offset,timeout=25,allowed_updates=['message','callback_query'])
        except Exception as e:
            if not failed:
                app.botstatus='Другой процесс получает сообщения этого бота. Закрой его.' if '409' in str(e) else 'Не удалось получить сообщения Telegram. Повтор через 8 секунд.'
                app.log(app.botstatus)
            failed=True
            time.sleep(8)
            continue
        if failed:
            failed=False
            app.botstatus='Чат привязан. Отправь фото или /stats.' if trainer.owner else 'Ожидаю привязки. Нажми «Перейти к боту», затем Start.'
        for u in updates:
            offset=u['update_id']+1
            tmp=file.with_suffix('.tmp')
            tmp.write_text(str(offset))
            tmp.replace(file)
            try:
                trainer.handle(u)

            except Exception as e:
                app.log('Ошибка обработки сообщения · '+type(e).__name__)
                if trainer.owner:
                    try:
                        trainer.send(str(e)[:160] if type(e)==ValueError else 'Не удалось обработать запрос. Проверь интернет на ПК и повтори запрос.')
                    except Exception:
                        pass
            finally:
                if trainer.owner and '?start=' in app.botlink:
                    app.botlink='https://t.me/'+me['username']
                    app.botstatus='Чат привязан. Отправь фото или /stats.'
                    app.log(app.botstatus)

