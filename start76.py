import sys,os,subprocess,ctypes
from pathlib import Path
testing='--self-test' in sys.argv
if testing:os.environ['LOCALAPPDATA']=str(Path.cwd().parent)
try:
    try:import waitress,PIL,numpy
    except ImportError:
        if testing:raise
        subprocess.run([sys.executable,'-m','pip','install','waitress>=3.0.2,<4','numpy>=1.26,<3','Pillow>=11,<14'],check=True)
    import panel,web,watch
    if testing:
        assert 'dislike' in web.INSPECT and '7.6' in Path('index.html').read_text('utf8')
        assert panel.validate(panel.DEFAULT)
    else:panel.main()
except Exception as e:
    if testing:raise
    ctypes.windll.user32.MessageBoxW(None,'Ошибка запуска · '+type(e).__name__+'. Закрой предыдущую версию и проверь доступность порта 8765.','LikeRunner 7.6',0x10)
