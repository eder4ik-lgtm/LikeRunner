"""Personal photo preference model. Frozen PyTorch encoder and ridge regression."""
import hashlib, io, os, sqlite3, json
from pathlib import Path
from functools import lru_cache
from contextlib import closing
from datetime import datetime
import numpy as np
from PIL import Image, ImageOps

HOME=Path(os.environ['LOCALAPPDATA'])/'LikeRunner'/'personal'
VERSION='mobilenet_v3_small_imagenet1k_v1_avgpool_576'
MIN=20

@lru_cache(maxsize=1)
def encoder():
    import torch
    from torchvision.models import mobilenet_v3_small, MobileNet_V3_Small_Weights
    torch.set_num_threads(min(4,os.cpu_count() or 1))
    w=MobileNet_V3_Small_Weights.IMAGENET1K_V1
    model=mobilenet_v3_small(weights=w)
    model.classifier=torch.nn.Identity()
    return model.eval(),w.transforms()

def extract(raw):
    import torch
    if not raw or len(raw)>12_000_000:
        raise ValueError('Фото отсутствует или больше 12 МБ.')
    model,preprocess=encoder()
    with Image.open(io.BytesIO(raw)) as im:
        if im.width*im.height>24000000:
            raise ValueError('Слишком большое разрешение.')
        rgb=ImageOps.exif_transpose(im).convert('RGB')
        fingerprint=hashlib.sha256(rgb.resize((128,128)).tobytes()).hexdigest()
        with torch.inference_mode():
            vec=model(preprocess(rgb).unsqueeze(0))[0].numpy().astype('float32')
    if vec.shape!=(576,) or not np.isfinite(vec).all():
        raise ValueError('Не удалось получить признаки.')
    return fingerprint,vec/max(float(np.linalg.norm(vec)),1e-8)

def fit(x,y):
    # L2 regularization; solve in the smaller of the two spaces.
    x=x.astype(np.float64)
    center=x.mean(0)
    z=x-center
    mean=float(y.mean())
    n,d=z.shape
    if n<d:
        w=z.T@np.linalg.solve(z@z.T+0.15*np.eye(n),y-mean)
    else:
        w=np.linalg.solve(z.T@z+0.15*np.eye(d),z.T@(y-mean))
    return w,mean-float(center@w)

class Store:
    def __init__(self,home=HOME):
        home.mkdir(parents=True,exist_ok=True)
        self.db=home/'samples.sqlite'
        self.path=home/'model.npz'
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute('CREATE TABLE IF NOT EXISTS samples (id TEXT PRIMARY KEY, vec BLOB, score INTEGER, stamp INTEGER)')
    def rate(self,key,vec,score):
        if type(score)!=int or not 1<=score<=10 or vec.shape!=(576,) or not np.isfinite(vec).all():
            raise ValueError('Оценка должна быть от 1 до 10.')
        with closing(sqlite3.connect(self.db)) as c,c:
            prev=c.execute('SELECT score FROM samples WHERE id=?',(key,)).fetchone()
            c.execute('INSERT OR REPLACE INTO samples VALUES(?,?,?,(SELECT COALESCE(MAX(stamp),0)+1 FROM samples))',
                      (key,vec.astype('<f4').tobytes(),score))
        return prev[0] if prev else None
    def remove_last(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            removed=c.execute('DELETE FROM samples WHERE stamp=(SELECT MAX(stamp) FROM samples)').rowcount
        if removed:
            self.path.unlink(missing_ok=True)
        return bool(removed)
    def info(self):
        with closing(sqlite3.connect(self.db)) as c:
            n,avg,stamp=c.execute('SELECT COUNT(*),AVG(score),MAX(stamp) FROM samples').fetchone()
        meta=dict(n=n,avg=round(avg or 0,2),ready=False,minimum=MIN)
        if self.path.exists():
            meta.update(self.load()[2])
            meta['dirty']=stamp!=meta['stamp']
        return meta
    def train(self):
        with closing(sqlite3.connect(self.db)) as c:
            rows=c.execute('SELECT vec,score,stamp FROM samples ORDER BY id').fetchall()
        n=len(rows)
        if n<MIN:
            raise ValueError(f'Пока {n}/{MIN}. Добавь ещё {MIN-n} разных фото.')
        x=np.stack([np.frombuffer(r[0],dtype='<f4') for r in rows])
        y=np.array([r[1] for r in rows],dtype=float)
        if len(set(y))<2:
            raise ValueError('Нужны разные оценки.')
        idx=np.random.default_rng(42).permutation(n)
        k=max(4,n//5)
        test,train=idx[:k],idx[k:]
        w,b=fit(x[train],y[train])
        pred=np.clip(x[test]@w+b,1,10)
        mae=float(np.abs(pred-y[test]).mean())
        baseline=float(np.abs(y[train].mean()-y[test]).mean())
        w,b=fit(x,y)
        meta=dict(version=VERSION,ready=True,trained=n,stamp=max(r[2] for r in rows),holdout=k,
                  mae=round(mae,3),baseline=round(baseline,3),date=datetime.now().strftime('%d.%m.%Y %H:%M'))
        tmp=self.path.with_suffix('.tmp')
        with tmp.open('wb') as f:
            np.savez(f,w=w,b=b,meta=json.dumps(meta))
        tmp.replace(self.path)
        return meta
    def load(self):
        if not self.path.exists():
            raise ValueError('Сначала нажми «Обучить».')
        with np.load(self.path,allow_pickle=False) as f:
            w,b,meta=f['w'],float(f['b']),json.loads(str(f['meta']))
        if meta['version']!=VERSION or w.shape!=(576,) or not np.isfinite(w).all() or not np.isfinite(b):
            raise ValueError('Переобучи модель.')
        return w,b,meta

def predict(model,vec):
    w,b,_=model
    return float(np.clip(vec@w+b,1,10))

def assess(images):
    model=Store().load()
    scores=[predict(model,extract(raw)[1]) for raw in images[:2]]
    if not scores:
        raise ValueError('Нет доступных фото.')
    return round(sum(scores)/len(scores),2)

if __name__=='__main__':
    img=Image.new('RGB',(256,256),'green')
    b=io.BytesIO()
    img.save(b,'PNG')
    print('MobileNet OK:',extract(b.getvalue())[1].shape)

