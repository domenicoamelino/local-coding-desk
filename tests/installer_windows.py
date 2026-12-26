"""Run with the packaging venv. No registry, real device, or network access."""
from pathlib import Path
import tempfile,sys,json
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'apps/server'),str(ROOT/'scripts')]
import desk_setup as setup

with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp)
    exe=home/'DeskCompanion.exe'
    origin='https://test.ts.net:8447'
    with patch.object(setup.simpledialog,'askstring',return_value=origin+' code'),patch.object(setup.messagebox,'askyesno',return_value=True),patch.object(setup.messagebox,'showinfo'),patch.object(setup,'startup') as startup,patch.object(setup.subprocess,'Popen') as launch,patch.object(setup.companion.Client,'send',return_value={'paired':True}) as send:
        setup.install(home,exe)
        send.assert_called_once_with('pair',code='code')
        startup.assert_called_once_with(exe)
        launch.assert_called_once_with([str(exe),'--run'],cwd=home)
        assert exe.read_bytes()==Path(sys.executable).read_bytes()
        assert json.loads((home/'https.json').read_text())['origin']==origin
    events=[]
    class Icon:
        def __init__(self,*args):pass
        def run(self,fn):fn(self)
        def stop(self):events.append('stop')
    def tick():
        events.append('tick')
        if len(events)==1:raise ConnectionError()
        (home/'https.json').unlink()
    with patch.object(setup.companion.Client,'tick',side_effect=tick),patch.object(setup.pystray,'Icon',Icon),patch.object(setup.threading.Event,'wait',return_value=False):
        setup.worker(home,exe)
    assert events==['tick','tick','stop']
    assert json.loads((home/'companion-status.json').read_text())['state']=='Connected'
    print('Disposable install, launch arguments and retry after lost connection passed')
