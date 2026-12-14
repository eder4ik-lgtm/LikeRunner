"use strict";
const $=id=>document.getElementById(id);
let timer,loading=false,local=false,waiting=false;
function note(msg){clearTimeout(timer);$('notice').hidden=false;$('notice').textContent=msg;timer=setTimeout(()=>$('notice').hidden=true,5000)}
async function call(action,data={}){
 const r=await fetch('/'+action,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
 const s=await r.json();
 if(r.status===401){$('login').hidden=false;$('exit').hidden=$('dash').hidden=true;if(action==='state')return}
 if(!r.ok)throw Error(s.error||'Запрос отклонён');
 return s
}
function sync(){let on=$('ai').checked,model=$('personal').checked;$('vision').hidden=!on;$('random').hidden=on||model;$('score').hidden=!(on||model);$('prefs').required=on}
function show(s,fill=false){
 if(!s)return;
 $('login').hidden=true;$('exit').hidden=$('dash').hidden=false;
 if(fill){for(const [k,v] of Object.entries(s.cfg)){const el=$(k);if(typeof v==='boolean')el.checked=v;else el.value=v}sync()}
 $('status').textContent=s.running?(s.mode==='live'?'● Работает':'● Проверка'):'○ Остановлен';
 const m=s.training;
 $('modelState').textContent=m.error?'Проверь файлы модели и установку компонентов':m.ready?
 (m.dirty?'Обнови модель. ':'Готова. ')+'Оценено: '+m.n+' · Обучение: '+m.trained+' · '+m.date+' · Ошибка: '+m.mae+' · По среднему: '+m.baseline+(m.mae>=m.baseline?' · Пока нет преимущества перед средним.':''):
 'Оценено: '+m.n+' / минимум 20. Модель ещё не обучена.';
 local=!!s.local;
 $('botlink').hidden=!s.botlink;
 const watching=s.mode==='watch'&&s.running;
 $('watch').disabled=s.running&&!watching;
 $('watch').textContent=watching?'Остановить наблюдение':!s.ready?'Войти в Telegram':!s.paired?'Настроить бота':'Следить за мэтчами';
 $('watch').dataset.action=watching?'stop':!s.ready?'connect':!s.paired?'setup':'watch';
 $('matchcount').textContent=s.matchcount||0;
 $('watchstate').textContent=watching?s.watchstatus:!s.ready?'Сначала войди в Telegram по QR-коду.':!s.paired?'Привяжи личный чат с ботом.':'Уведомления придут в привязанный чат. Если @username скрыт, получишь ссылку на Ashqua.';
 $('botstatus').textContent=s.botstatus||'';
 $('paircmd').hidden=$('pairhelp').hidden=!s.local||!s.botlink?.includes('?start=');
 if(s.botlink)$('botlink').href=s.botlink;else $('botlink').removeAttribute('href');
 $('local').hidden=$('open').hidden=!local;$('exit').textContent=local?'Закрыть приложение':'Выйти';
 $('open').disabled=!s.ready;
 $('tg').textContent=s.ready?'Telegram · вход сохранён':'Подключи Telegram';
 $('connect').textContent=s.ready?'Открыть Telegram':'Войти по QR-коду';
 $('connect').disabled=s.running;
 $('create').hidden=!!s.sharing;$('shared').hidden=!s.sharing;
 $('link').value=s.link||'Подключение…';
 $('status').textContent=s.running?({watch:'Наблюдение за мэтчами',login:'Вход в Telegram',live:'Реакции включены',preview:'Проверка',open:'Закрой окно Telegram после выбора ленты',share:'Подключение сайта',rate:'Обработка фото',predict:'Прогноз',fit:'Обучение'}[s.mode]||'Обработка'):'Готово';
 const last=s.logs.at(-1)?.[1]||'';
 $('progress').textContent=(s.running?$('status').textContent+' · ':'')+last;
 $('progress').style.borderColor=last.startsWith('Остановлено')?'#ee8153':'#87869a66';
 if(last.startsWith('Остановлено')&&!s.running)$('status').textContent='Остановлено';
 $('run').disabled=!s.ready;document.querySelector('[value=preview]').disabled=!s.ready;
 if(waiting&&!s.running){waiting=false;const msg=s.logs.at(-1)?.[1]||'';$('result').textContent=msg;if(/^(Сохранено|Обновлено)/.test(msg)&&queue.length)nextPic()}
 for(const b of document.querySelectorAll('aside button'))b.disabled=s.running;
 $('fields').disabled=s.running;$('stop').hidden=!s.running;
 for(let k of ['like','skip'])$(k).textContent=s.stats[k];
 $('log').replaceChildren(...s.logs.reverse().map(([t,msg])=>{let e=document.createElement('div'),c=document.createElement('time');c.textContent=t;e.append(c,msg);return e}))
}
async function task(fn){if(loading)return;loading=true;try{await fn()}catch(e){note(e.message)}finally{loading=false}}
$('login').onsubmit=e=>{e.preventDefault();task(async()=>{let password=$('pass').value;$('pass').value='';show(await call('login',{password}),true)})};
$('exit').onclick=()=>task(async()=>{if(local){if(!confirm('Остановить обработку, закрыть сайт и завершить приложение?'))return;await call('quit');$('dash').hidden=true;document.body.textContent='Работа завершена. Закрой это окно.';window.close()}else{await call('logout');location.reload()}});
for(let id of ['ai','personal'])$(id).onchange=()=>{if($(id).checked)$(id==='ai'?'personal':'ai').checked=false;sync()};
$('settings').onsubmit=e=>{e.preventDefault();let action=e.submitter?.value||'save',cfg={};
 for(const el of $('fields').querySelectorAll('input,textarea'))cfg[el.id]=el.type==='checkbox'?el.checked:el.type==='number'?el.valueAsNumber:el.value;
 if(action==='live'&&!confirm('Отправить реальные лайки и пропуски? До '+cfg.count+' анкет на каждый выбранный сервис.'+(cfg.autoDecline?' Знакомые предложения будут отклонены.':'')))return;
 task(async()=>{$('progress').textContent='Запрос отправлен…';show(await call(action,{cfg,confirm:action==='live'}));if(action==='save')note('Настройки сохранены')})};
$('stop').onclick=()=>task(async()=>show(await call('stop')));
const ticket=location.hash.slice(1);history.replaceState(null,'','/');
task(async()=>show(await call(ticket?'login':'state',{ticket}),true));
setInterval(()=>{if(!$('dash').hidden&&!loading)call('state').then(s=>{if(!loading)show(s)}).catch(()=>$('status').textContent='Нет связи')},1200);

let img='',queue=[];
async function nextPic(){
 img='';$('canvas').hidden=true;
 const file=queue.shift();if(!file)return;
 try{
 const b=await createImageBitmap(file),t=document.createElement('canvas'),s=Math.min(1,900/Math.max(b.width,b.height));
 t.width=Math.max(1,b.width*s);t.height=Math.max(1,b.height*s);t.getContext('2d').drawImage(b,0,0,t.width,t.height);
 const c=$('canvas'),r=Math.min(c.width/b.width,c.height/b.height),ctx=c.getContext('2d');
 ctx.clearRect(0,0,c.width,c.height);ctx.drawImage(b,(c.width-b.width*r)/2,0,b.width*r,b.height*r);b.close();
 c.hidden=false;img=t.toDataURL('image/jpeg',.9).split(',')[1]
 }catch{note('Выбери другое фото')}
}
$('photo').onchange=()=>{queue=Array.from($('photo').files);nextPic()};
function teach(action,score){
 if(['rate','predict'].includes(action)&&!img)return note('Выбери фотографию');
 task(async()=>{const r=await call(action,{image:score||action==='predict'?img:'',score});waiting=true;$('result').textContent='Обработка…';show(r)})
}
for(let i=1;i<=10;i++){let b=document.createElement('button');b.textContent=i;b.onclick=()=>teach('rate',i);$('marks').append(b)}
$('fit').onclick=()=>teach('fit');$('predict').onclick=()=>teach('predict');
$('undo').onclick=()=>{if(confirm('Удалить последнюю запись и сбросить обученные веса?'))teach('undo')};
$('watch').onclick=()=>task(async()=>{
 const a=$('watch').dataset.action;
 if(a==='setup'){$('botsetup').open=true;$( $('botlink').hidden?'token':'botlink').focus();return}
 show(await call(a))
});
$('connect').onclick=()=>task(async()=>show(await call('connect')));
$('open').onclick=()=>task(async()=>{let cfg=(await call('state')).cfg;cfg.leo=$('leo').checked;cfg.ashqua=$('ashqua').checked;cfg.autoDecline=$('autoDecline').checked;show(await call('open',{cfg}))});
$('share').onclick=()=>task(async()=>{show(await call('share',{password:$('pw').value}));$('pw').value=''});
$('unshare').onclick=()=>task(async()=>show(await call('unshare')));
$('copy').onclick=()=>task(async()=>{await navigator.clipboard.writeText($('link').value);note('Ссылка скопирована')});

$('trainer').onclick=()=>task(async()=>{let key=$('token').value;$('token').value='';show(await call('trainer',{key}));note('Подключаю бота…')});
$('paircmd').onclick=()=>task(async()=>{
 const s=await call('state');
 if(!s.local||!s.botlink)return;
 const code=new URL(s.botlink).searchParams.get('start');
 if(!code)return note('Привязка уже выполнена');
 await navigator.clipboard.writeText('/start '+code);
 note('Вставь команду в личный чат бота и отправь')
});
